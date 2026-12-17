# Arquitetura

Como a API está organizada, por onde passa uma requisição e como funciona a cobrança, para quem
não leu o código. Uso da API e comandos: [README](../README.md).

## Visão geral

A API é um projeto Django 5.2 com Django REST Framework (DRF), em Python 3.13, com banco
PostgreSQL 17. Em produção, roda no Render (imagem do `Dockerfile`, servida pelo gunicorn) com o
banco no Neon. Toda resposta é JSON, e todo erro sai no mesmo envelope. A cobrança fala com a
Asaas (serviço de pagamentos) através de uma **porta**: uma interface com duas implementações, um
mock sem rede (o padrão) e o sandbox da Asaas (ambiente de testes, com dinheiro fictício).

## Apps e responsabilidades

As apps ficam em `apps/`. Cada app de domínio (`profissionais`, `consultas`, `pagamentos`) tem
`models.py`, `serializers.py` (validação de toda entrada), `views.py` (só recebe o pedido e chama
o serviço) e `services.py` (as regras de negócio). A `core` não tem modelos nem serviços: cada
peça de infraestrutura fica num arquivo próprio (`health.py`, `autenticacao.py`,
`exceptions.py`, `middleware.py` e outros).

| App | Responsabilidade |
| --- | --- |
| `core` | Infraestrutura comum: health, envelope de erro e exceções (`exceptions.py`), middlewares de `X-Request-ID` e log de acesso, autenticação JWT (rotas de token), sanitização de texto (`SanitizedCharField`), paginação, parâmetros das listas, logs em JSON, schema OpenAPI e os comandos `wait_for_db` e `conferir_banco` |
| `profissionais` | Cadastro de pessoas profissionais de saúde: unicidade de registro e e-mail, filtros da lista e exclusão lógica, recusada com 409 se houver consulta agendada que ainda não terminou |
| `consultas` | Agenda: janela de horário, sobreposição, remarcação, cancelamento lógico e a busca por profissional |
| `pagamentos` | Contas de recebimento e cobranças: divisão do valor, vencimento, uma cobrança ativa por consulta, a porta da Asaas (`gateway/`) e o webhook |

Dependências entre apps (imports fora dos testes e das migrations):

- `consultas` lê o modelo de `profissionais` (pessoa profissional da consulta e trava na linha
  dela).
- `profissionais` chama `consultas` para saber se uma exclusão deve ser recusada
  (`tem_consulta_que_impede_exclusao`) e usa a mensagem dessa recusa na view.
- `pagamentos` lê os modelos de `consultas` e `profissionais`, e o serviço e o serializer usam
  uma mensagem de erro de `consultas`.
- `core` não depende de app de domínio em tempo de requisição; só o comando `conferir_banco`
  lê o modelo de `profissionais` para conferir a collation da lista por nome.

## Caminho de uma requisição

Exemplo: `POST /api/v1/consultas/` com um token válido.

```text
Cliente
  │  Authorization: Bearer <token>
  ▼
RequestIdMiddleware      aceita o X-Request-ID recebido, se seguro, ou gera um UUID4
AccessLogMiddleware      mede a duração e, na volta, registra método, caminho, status e duração
SecurityMiddleware       HTTPS e cabeçalhos de segurança (em produção)
CorsMiddleware           só as origens de CORS_ALLOWED_ORIGINS; responde o preflight aqui
CommonMiddleware
CsrfViewMiddleware       as views do DRF são isentas
XFrameOptionsMiddleware  X-Frame-Options: DENY
  ▼
URL (config/urls.py)     rota sob /api/v1/; rota inexistente → 404 no envelope
  ▼
View do DRF
  1. autenticação        JWTAuthentication; token inválido ou vencido → 401
  2. permissão           IsAuthenticated (padrão de todas as rotas); sem token → 401
  3. limite              anônimo por IP, autenticado por conta; excedido → 429
  4. serializer          valida e sanitiza a entrada; inválida → 400
  5. services.py         regras de negócio, com trava no banco quando há corrida; conflito → 409
  6. ORM do Django       PostgreSQL (nunca SQL cru)
  ▼
Resposta JSON, com o cabeçalho X-Request-ID
```

Qualquer exceção levantada nos passos 1 a 6 vai para o `api_exception_handler`
(`apps/core/exceptions.py`), que monta o envelope:

```json
{"error": {"code": "conflict", "message": "...", "details": {...}, "request_id": "<uuid>"}}
```

A mensagem vem de uma tabela fixa do projeto, nunca do texto da exceção. Erros que acontecem fora
do DRF (rota inexistente, host inválido, erro em middleware) saem no mesmo envelope pelas views
`handler400`, `handler403`, `handler404` e `handler500` de `config/urls.py`. Uma exceção
inesperada vira 500 `internal_error`, registrada no log sem a mensagem.

Seis rotas não exigem token: obtenção e renovação do token, health, documentação (schema e
Swagger UI) e o webhook da Asaas, que tem um token próprio.

## Fluxo da cobrança

Pedido de cobrança (`POST /api/v1/cobrancas/`):

```mermaid
sequenceDiagram
    participant C as Cliente
    participant V as View e serializer
    participant S as services.py
    participant B as PostgreSQL
    participant P as Porta (mock ou sandbox)
    C->>V: POST /api/v1/cobrancas/ (consulta, valor, forma, CPF/CNPJ)
    V->>S: dados validados (CPF/CNPJ só em memória)
    S->>B: trava a linha da consulta (select_for_update)
    S->>S: confere: consulta agendada, não iniciada, com conta de recebimento e sem cobrança ativa (senão 409)
    S->>P: criar cliente, buscar órfã pela referência, remover a órfã (se houver), criar cobrança (prazo de 10 s, conferido a cada chamada)
    alt falha, recusa ou prazo esgotado
        P-->>S: erro
        S-->>C: 502 payment_gateway_error, nada gravado
    else sucesso
        P-->>S: id e link de pagamento
        S->>B: grava a cobrança (sem o CPF/CNPJ)
        S-->>C: 201 com a cobrança
    end
```

O prazo de 10 s começa depois da trava, para que a espera por outro pedido não consuma o tempo da
Asaas. Ele é conferido antes de cada chamada, e cada chamada recebe o que resta (no mínimo 1 s);
um DNS lento ou uma resposta enviada aos poucos ainda podem passar dele (melhoria M-039 em
[docs/DECISOES_E_ERROS.md](DECISOES_E_ERROS.md#melhorias-propostas)). A órfã é uma cobrança que a
Asaas criou num pedido anterior cuja resposta não chegou; ela é removida antes da nova. Uma
restrição no banco garante uma cobrança ativa por consulta mesmo sem a trava (409).

Aviso da Asaas (`POST /api/v1/webhooks/asaas/`):

```mermaid
sequenceDiagram
    participant A as Asaas
    participant W as Webhook
    participant S as services.py
    participant B as PostgreSQL
    A->>W: evento com o cabeçalho asaas-access-token
    W->>W: compara o token em tempo constante (errado ou ausente → 401)
    W->>S: evento validado (corpo inválido → 400)
    S->>B: trava a cobrança pelo id da Asaas (ou pela referência)
    S->>S: aplica a transição permitida, se houver
    W-->>A: 200 {"recebido": true}
```

Transições aplicadas pelo webhook (qualquer outra é ignorada, o que torna repetir o mesmo evento
inofensivo):

| Evento | De | Para |
| --- | --- | --- |
| `PAYMENT_RECEIVED`, `PAYMENT_CONFIRMED` | `pendente`, `vencida` | `paga` |
| `PAYMENT_OVERDUE` | `pendente` | `vencida` |
| `PAYMENT_DELETED` | `pendente`, `vencida` | `cancelada` |
| `PAYMENT_REFUNDED` | `paga` | `estornada` |

Exceção: uma cobrança `vencida` paga quando a consulta já tem outra cobrança ativa não muda; o
webhook responde 200 e registra um aviso no log, porque o dinheiro recebido precisa de estorno
manual ([E-030](DECISOES_E_ERROS.md#e-030--pagamento-de-cobrança-vencida-já-substituída-derrubava-o-webhook-com-500),
melhoria M-040).

Detalhes, configuração do sandbox e testes à mão: [docs/ASAAS.md](ASAAS.md).

## Onde ler mais

- Decisões: [ADR 0004](adr/0004-envelope-de-erro-unico.md) (envelope de erro),
  [ADR 0005](adr/0005-identificador-da-requisicao-uuid4.md) (`X-Request-ID`),
  [ADR 0010](adr/0010-autenticacao-jwt-sem-rotacao-nem-revogacao.md) (JWT),
  [ADR 0021](adr/0021-sobreposicao-e-exclusao-serializadas-por-trava-na-pessoa-profissional.md)
  (trava contra sobreposição), [ADR 0033](adr/0033-porta-de-pagamentos-com-mock-padrao-sandbox-fixo-urllib-e-prazo-de-10-s.md)
  (porta da Asaas), [ADR 0036](adr/0036-webhook-com-token-proprio-fora-dos-limites-e-idempotente-pela-maquina-de-estados.md)
  (webhook) e o índice completo em [DECISOES_E_ERROS.md](DECISOES_E_ERROS.md).
- Rollback de código, migration e banco: [ROLLBACK.md](ROLLBACK.md).
- Cobrança com a Asaas: [ASAAS.md](ASAAS.md).
