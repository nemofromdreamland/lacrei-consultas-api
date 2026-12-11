# Implementation Plan: Cobrança de consultas com divisão de valores (mock e sandbox da Asaas)

**Branch**: `006-asaas-mock` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/006-asaas-mock/spec.md`

## Summary

Criar a cobrança de uma consulta, com divisão de valores entre a pessoa profissional e a Lacrei
Saúde, numa app nova `apps/pagamentos/`, com a Asaas atrás de uma porta (mock padrão, sandbox
opcional) e um webhook protegido por token próprio.

- **Porta de pagamentos**: classe abstrata com 4 operações (criar cliente, buscar cobrança pela
  referência, criar cobrança, cancelar cobrança); `GatewayMock` sem estado e sem rede (padrão em
  todos os ambientes e fixo nos testes) e `GatewayAsaasSandbox` com `urllib`, endereço do sandbox
  fixo no código, **10 s no total** por pedido ([R2, R3](research.md#r2-app-porta-e-implementações-adr)).
- **Cobrança**: `POST /api/v1/cobrancas/` com consulta, valor (R$ 10,00 a R$ 5.000,00),
  forma (`pix` padrão ou `boleto`) e CPF/CNPJ da pessoa pagadora (validado, enviado à Asaas,
  nunca guardado). Vencimento em 3 dias, limitado à data da consulta. Lista com filtros, busca e
  cancelamento lógico por `DELETE` (como a 004).
- **Divisão**: percentual único por configuração (padrão **80%**), parte da pessoa profissional
  arredondada para baixo ao centavo e enviada à Asaas como **valor fixo** (a Asaas aplica
  percentual sobre o valor líquido, [R5](research.md#r5-divisão-por-valor-fixo-calculado-pela-api-adr)).
- **Uma cobrança ativa por consulta**: trava na linha da consulta durante a criação (como a 004)
  mais restrição parcial única no banco e referência determinística (`<consulta>.<n>`) para não
  duplicar a cobrança na Asaas depois de um tempo esgotado ([R7](research.md#r7-uma-cobrança-ativa-por-consulta-corrida-e-tempo-esgotado-adr)).
- **Webhook**: `POST /api/v1/webhooks/asaas/`, token no cabeçalho `asaas-access-token`
  comparado em tempo constante, fora dos limites de requisição, idempotente pela máquina de
  estados ([R9](research.md#r9-webhook-token-idempotência-e-eventos-adr)).
- **Conta de recebimento**: carteira (`walletId`) da pessoa profissional no app de pagamentos,
  rotas próprias, sem exclusão. A 003 e a 004 não mudam.

**Nenhuma dependência nova.** O CPF/CNPJ é exigido pela Asaas (`required: ["name", "cpfCnpj"]`,
[R1.2](research.md#r12-cliente-pessoa-pagadora)), então o FR-032 segue sem voltar para a pessoa
responsável.

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 5.2 LTS, DRF 3.18, psycopg 3, simplejwt 5.5,
django-cors-headers 4.9, drf-spectacular 0.30 (specs 001 a 005). Cliente HTTP: `urllib.request`
da biblioteca padrão. Nenhuma nova.

**Storage**: PostgreSQL 17. Duas tabelas novas (`pagamentos_contarecebimento`,
`pagamentos_cobranca`), 1 restrição parcial única, 3 de checagem, 1 índice composto
([data-model.md](data-model.md)). Nenhuma extensão. Nenhuma migration em `profissionais` ou
`consultas`.

**Testing**: `APITestCase` contra PostgreSQL, `coverage` com `fail_under = 70` (meta 85%);
`APITransactionTestCase` com 2 threads para a corrida; nenhum teste chama a rede: gateway mock
fixo nas settings de teste, `urlopen` substituído nos testes do sandbox, guarda de socket no ciclo
completo ([R14](research.md#r14-testes-sem-rede)).

**Target Platform**: contêiner Linux (`python:3.13-slim`) com gunicorn (`--timeout 30`), Render
Free + Neon Free (spec 005).

**Project Type**: web service (API REST)

**Performance Goals**: criação de cobrança limitada a 10 s pela Asaas (SC-006: 502 em até 11 s);
com o mock, sem meta nova. Lista paginada (até 100) com índice `(situacao, criado_em)`.

**Constraints**: nenhum teste com rede; só o endereço do sandbox; mock padrão em todos os
ambientes; nenhuma variável nova obrigatória em produção; CPF/CNPJ, chave, token e link de
pagamento fora de log e de mensagem; nenhuma rota, regra ou resposta das specs 001 a 004 muda
(exceções autorizadas no FR-031); sem SQL próprio; regras no serviço com `agora` injetável.

**Scale/Scope**: 1 app, 2 modelos, 1 migration, 3 recursos (9 operações HTTP em 5 rotas), 1
código de erro novo (`payment_gateway_error`, 502), 4 variáveis de ambiente novas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Ruff sem exceção nova; type hints em `services.py`, `gateway/*` e `fields.py` do app; sem código morto (o mock é usado em todos os ambientes, não é só de teste). |
| **P2 Testes** | ✅ | `APITestCase` para cada operação: caminho feliz, 400, 404, 401 e 409 (cobrança ativa, consulta cancelada ou iniciada, sem conta, cancelar paga, conta repetida); 502 com falha, recusa e tempo esgotado simulados no gateway; corrida com 2 threads; PostgreSQL; datas relativas a `timezone.now()`. Cobertura alvo 85% (SC-002). |
| **P3 Segurança** | ✅ | **Webhook**: a única rota nova sem JWT, coberta pela exceção "webhook da Asaas" da P3; exige o token próprio no cabeçalho `asaas-access-token`, comparado com `hmac.compare_digest`, com 32 a 255 caracteres; sem token configurado recusa tudo (401). **FR-019**: fica fora do limite anônimo da 002 (`throttle_classes = []`), porque reenvios da Asaas acima de 60/hora pausariam a fila depois de 15 falhas ([R1.5](research.md#r15-webhook)); a proteção contra abuso é o token, e o corpo acima de 2,5 MB é recusado com 400 pela conferência do `Content-Length` na própria view (o limite do Django não vale para JSON lido pelo DRF, achado H1 do analyze). Todas as outras rotas novas exigem JWT (padrão global). Corpo do pedido, da conta e do webhook passa por serializer; textos com `SanitizedCharField`; CPF/CNPJ por campo próprio que só aceita dígitos e pontuação. Só ORM (travas com `select_for_update`). Chave e token só por variável de ambiente, documentados no `.env.example` sem valor real. Logs sem CPF/CNPJ, nome, link, chave, token, corpo ou URL da Asaas ([R13](research.md#r13-logs)). |
| **P4 JSON padronizado** | ✅ | 502 no envelope com código novo `payment_gateway_error` (status semântico da lista da P4), sem nada da Asaas; 400, 401, 404, 405, 409, 415, 429 pelos códigos existentes ([contracts/erros.md](contracts/erros.md)). O 401 do webhook mantém o status (classe de autenticação com `authenticate_header`, senão o DRF daria 403). O 200 do webhook é JSON (`{"recebido": true}`). |
| **P5 Linguagem inclusiva e dados mínimos** | ✅ | Da pessoa pagadora, só o CPF/CNPJ, porque a Asaas exige ([R1.2](research.md#r12-cliente-pessoa-pagadora)), em trânsito: não guardado, não devolvido, não registrado (SC-010). Nome enviado = nome social da pessoa atendida. Guardado: só o id do cliente na Asaas. Sem tabela de eventos ([R9](research.md#r9-webhook-token-idempotência-e-eventos-adr)). Mensagens neutras ("pessoa profissional", "pessoa pagadora"). |
| **P6 Commits** | ✅ | Branch `006-asaas-mock`; um commit por tarefa; arquivos compartilhados em commits separados, citados no handoff. |
| **P7 Documentação viva** | ✅ | `docs/ASAAS.md` (porta, mock, sandbox, variáveis, webhook, simulação), README (rotas, variáveis), ADRs 0033 a 0039, `DECISOES_E_ERROS.md`, `ROADMAP.md`. Schema OpenAPI (vigente desde a 005): rotas novas com erros no envelope e o webhook sem JWT, com o cabeçalho do token documentado (FR-029); a descrição geral do schema passa a citar o webhook entre as rotas sem token. |
| **P8 Simplicidade** | ✅ | Nenhuma dependência: `urllib` em vez de `requests`/`httpx` ([R3](research.md#r3-cliente-http-com-a-biblioteca-padrão-e-limite-de-tempo-adr)); mock sem estado; sem fila assíncrona, sem tabela de eventos, sem reconciliação periódica, sem estorno pela API. A M-030 fica fora (decisão da pessoa responsável). |
| **Restrições de Produção** | ✅ | Nenhuma variável nova obrigatória; `production.py` não muda; o `check --deploy --fail-level WARNING` da CI continua sem alertas, sem env nova no job `lint`. |
| **Fluxo de Desenvolvimento** | ✅ | specify → clarify (5 perguntas) → plan concluídos; seguem tasks → analyze → implement. |

**Resultado do gate**: aprovado para a Fase 0 e a Fase 1, sem violações a justificar.

### Reavaliação após a Fase 1

Depois de [data-model.md](data-model.md), [contracts/](contracts/) e [quickstart.md](quickstart.md),
nenhum conflito com a constituição. Achados da pesquisa que entraram no desenho:

- a Asaas calcula percentual sobre o valor líquido e não documenta o arredondamento: a divisão
  vai como **valor fixo** calculado pela API, e a taxa sai da parte da Lacrei Saúde
  ([R5](research.md#r5-divisão-por-valor-fixo-calculado-pela-api-adr));
- só HTTP 200 conta como entrega e 15 falhas seguidas interrompem a fila: o webhook responde
  200 para evento ignorado ou desconhecido e fica fora do limite anônimo
  ([R9](research.md#r9-webhook-token-idempotência-e-eventos-adr));
- o painel da Asaas exige token de 32 a 255 caracteres sem espaço: a validação na inicialização
  usa a mesma regra ([R4](research.md#r4-configuração-e-variáveis-novas-adr));
- a Asaas aceita clientes duplicados e filtrar por CPF poria o documento na URL: um cliente novo
  por cobrança ([R7](research.md#r7-uma-cobrança-ativa-por-consulta-corrida-e-tempo-esgotado-adr));
- chaves da Asaas começam com `$`, que o compose interpreta: `config/env.py` passa a tirar um par
  de aspas simples, como o compose ([R4](research.md#r4-configuração-e-variáveis-novas-adr));
- DRF troca 401 por 403 sem `authenticate_header`: o webhook usa classe de autenticação própria.

**Pontos abertos para o analyze** (decididos em 2026-12-11):

1. FR-016 passou a incluir `vencida → cancelada` pelo webhook, com aprovação da pessoa
   responsável (R9).
2. Valor mínimo e máximo da Asaas não confirmados na documentação: R$ 10,00 a R$ 5.000,00 seguem
   como decisão; não bloqueiam (constante única, recusa vira 502 sem gravar) e são conferidos no
   sandbox (R8).
3. Achado H1: o limite de corpo do Django não vale para JSON lido pelo DRF; o webhook confere o
   `Content-Length` (R9); as outras rotas ficam como estão (M-035).

## Dependências

Nenhuma nova. Fora da lista, de propósito: `requests` e `httpx` (R3), SDKs não oficiais da Asaas,
`django-filter` (como na 003 e 004), `validate-docbr` (dígitos de CPF/CNPJ são 20 linhas, R10).
Toda dependência nova exige confirmação da pessoa responsável.

## Arquivos compartilhados que esta spec cria ou edita

Só estes ficam autorizados sem confirmação (AGENTS.md). Cada um vai em commit separado e é citado
no handoff.

| Arquivo | Ação | Conteúdo |
| --- | --- | --- |
| `config/settings/base.py` | editar | `"apps.pagamentos"` em `INSTALLED_APPS`; leitura e validação de `ASAAS_AMBIENTE`, `ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN`, `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` (R4); descrição do `SPECTACULAR_SETTINGS` citando o webhook entre as rotas sem token. |
| `config/settings/test.py` | editar | `ASAAS_AMBIENTE = "mock"` fixo e `ASAAS_WEBHOOK_TOKEN` de teste (48 caracteres fixos, sem valor real). |
| `config/env.py` | editar | `load_env_file` tira um par de aspas simples em volta do valor (R4); helper para inteiro em faixa, se o `env_positive_int` não bastar. |
| `config/urls.py` | editar | `path("api/v1/", include("apps.pagamentos.urls"))`. |
| `.env.example` | editar | As 4 variáveis novas, comentadas, com explicação e sem valor real (token: comando para gerar). |

Não previsto: `pyproject.toml`, `poetry.lock` (nenhuma dependência), `config/settings/{development,production}.py`,
`Dockerfile`, `docker-compose.yml`, `docker/entrypoint.sh` (o `migrate` já aplica a migration
nova) e `.github/workflows/**` (o mock é o padrão; a CI não precisa de variável nova).

**Mudança já autorizada fora do app novo** (FR-031, E-021): `apps/core/tests/test_autenticacao.py`,
`ROTAS_PUBLICAS` ganha `"webhook_asaas"`. Precisa ser tarefa explícita no `tasks.md`, no mesmo
commit da rota, para a suíte não ficar vermelha como na 005.

**Segunda mudança da mesma natureza** (FR-031, "o schema OpenAPI ganha as rotas novas"; achado do
`/speckit-analyze`): em `apps/core/tests/test_schema.py`, o número fixo de operações protegidas de
`test_toda_operacao_protegida_declara_401_no_envelope` (hoje `12`) cresce no mesmo commit de cada
rota nova (9 operações com JWT: 12 → 21). Nenhuma outra asserção existente muda.

Outros arquivos (não compartilhados): `apps/pagamentos/**`; `apps/core/exceptions.py` (código
`payment_gateway_error` e `GatewayError`, R15); testes de schema em `apps/core/tests/` se
conferirem a lista de rotas; `README.md`; `AGENTS.md` (stack e estrutura); `docs/ASAAS.md` (novo);
ADRs em `docs/adr/`; `docs/DECISOES_E_ERROS.md`; `docs/ROADMAP.md`. Nada muda em
`apps/profissionais/` nem em `apps/consultas/`.

## Project Structure

### Documentation (this feature)

```text
specs/006-asaas-mock/
├── spec.md
├── plan.md                    # este arquivo
├── research.md                # Fase 0: fatos da Asaas com fontes e decisões R1–R15
├── data-model.md              # Fase 1: ContaRecebimento, Cobranca, ciclo de vida, serviços
├── quickstart.md              # Fase 1: ciclo completo com o mock por curl; sandbox opcional
├── contracts/
│   ├── cobrancas.md           # /api/v1/cobrancas/
│   ├── contas-recebimento.md  # /api/v1/contas-recebimento/
│   ├── webhook-asaas.md       # /api/v1/webhooks/asaas/
│   └── erros.md               # 502 novo, motivos do 409, 401 do webhook
├── checklists/
│   └── requirements.md
├── handoff.md
└── tasks.md                   # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

Só o que esta spec cria (+) ou altera (~):

```text
config/
├── env.py                         ~ aspas simples no .env
├── settings/base.py               ~ INSTALLED_APPS, variáveis ASAAS_*, descrição do schema
├── settings/test.py               ~ mock fixo, token de teste
└── urls.py                        ~ include de apps.pagamentos.urls
.env.example                       ~ 4 variáveis novas
apps/core/
├── exceptions.py                  ~ payment_gateway_error, GatewayError (502)
└── tests/test_autenticacao.py     ~ ROTAS_PUBLICAS + webhook_asaas (autorizado, FR-031)
apps/pagamentos/
├── __init__.py, apps.py           +
├── models.py                      + ContaRecebimento, Cobranca, SituacaoCobranca, FormaPagamento
├── migrations/0001_initial.py     + gerada por makemigrations
├── constants.py                   + faixa de valor, prazo, dias até o vencimento, URL do sandbox
├── fields.py                      + CpfCnpjField (dígitos verificadores, mensagem sem valor)
├── gateway/
│   ├── __init__.py                + obter_gateway()
│   ├── porta.py                   + GatewayPagamentos, PedidoCobranca, CobrancaRemota, erros
│   ├── mock.py                    + GatewayMock (sem estado, sem rede)
│   └── asaas.py                   + GatewayAsaasSandbox (urllib, prazo total de 10 s)
├── services.py                    + calcular_divisao, calcular_vencimento, criar_cobranca, cancelar_cobranca, aplicar_evento, cadastrar_conta, alterar_conta
├── autenticacao.py                + TokenWebhookAsaas (hmac.compare_digest, authenticate_header)
├── serializers.py                 + CobrancaSerializer, PedidoCobrancaSerializer, ContaRecebimentoSerializer, EventoWebhookSerializer
├── filtros.py                     + filtros das listas (consulta, situacao, profissional)
├── views.py                       + CobrancaViewSet, ContaRecebimentoViewSet, WebhookAsaasView
├── urls.py                        + SimpleRouter + rota do webhook
└── tests/
    ├── __init__.py, utils.py      + consulta, conta, cliente autenticado, CPF/CNPJ válidos, evento
    ├── test_modelo.py             + restrições (parcial única, soma, percentual), PROTECT
    ├── test_fields.py             + CPF/CNPJ válidos, inválidos, pontuação, mensagem sem valor
    ├── test_configuracao.py       + variáveis: padrão, faixa, sandbox sem chave, token curto, aspas no .env
    ├── test_services.py           + divisão (arredondamento), vencimento, transições, agora fixo
    ├── test_gateway_mock.py       + respostas do mock
    ├── test_gateway_asaas.py      + urlopen substituído: cabeçalhos, corpo, split, prazo, erros → exceções
    ├── test_contas.py             + 201, 400, 401, 404, 405, 409, alteração, lista
    ├── test_criar_cobranca.py     + 201, 400, 401, 409 (4 motivos), 502 (falha, recusa, tempo), órfã removida
    ├── test_buscar_listar.py      + 200, 404, 401, filtros, paginação
    ├── test_cancelar_cobranca.py  + 204, 404 da Asaas, 409, 502, consulta da 004 intocada
    ├── test_webhook.py            + 200 aplicado/ignorado/desconhecido, 400, 401 (5 casos), idempotência ×5, fora de ordem, sem 429
    ├── test_concorrencia.py       + 2 threads: um 201 e um 409, uma chamada ao gateway
    └── test_transversal.py        + sem rede no ciclo completo, CPF em nenhuma saída (SC-010), logs sem segredos, schema
docs/
├── ASAAS.md                       + porta, mock, sandbox, variáveis, webhook, simulação, fila interrompida
└── adr/0033…0039                  + ADRs da spec
```

**Structure Decision**: app própria, como o AGENTS.md prevê (`apps/pagamentos/`: gateway com porta,
mock e real; webhook; testes). O gateway fica num subpacote para separar a tradução da Asaas das
regras do serviço (FR-026).

## Ordem sugerida de implementação

Para o `/speckit-tasks` (cada etapa termina com lint, testes e commit):

1. `apps/core/exceptions.py`: `payment_gateway_error` e `GatewayError` + teste do envelope.
2. Configuração: `config/env.py` (aspas), `base.py` e `test.py` (variáveis), `.env.example`
   (compartilhados, commits separados) + `test_configuracao.py`.
3. App `pagamentos` com modelos e migration; `INSTALLED_APPS` (compartilhado, commit separado);
   `test_modelo.py`.
4. `CpfCnpjField` + testes.
5. Porta, mock e `obter_gateway()` + testes; `GatewayAsaasSandbox` + testes com `urlopen`
   substituído.
6. Serviços (divisão, vencimento, criar, cancelar, aplicar evento, contas) + testes sem HTTP.
7. US5 contas de recebimento: serializer, viewset, rotas; `config/urls.py` (compartilhado,
   commit separado).
8. US1 criar e buscar cobrança (com 409 e 502).
9. US2 webhook + `ROTAS_PUBLICAS` com `webhook_asaas` **no mesmo commit** (E-021).
10. US3 lista, filtros e cancelamento.
11. Concorrência real.
12. Transversal: sem rede, SC-010, logs, schema OpenAPI e descrição do schema (`base.py`).
13. US4: `docs/ASAAS.md` com o sandbox; README, AGENTS.md, ADRs, `DECISOES_E_ERROS.md`,
    `ROADMAP.md` e validação pelo [quickstart.md](quickstart.md) (passos 1 a 6; o 7 depende da
    pessoa responsável).

## ADRs que a spec vai gerar

Escritos no fim da spec, em `docs/adr/`, com linha no índice de `docs/DECISOES_E_ERROS.md`. Cada
um com "Do que abrimos mão" preenchido; o previsto está abaixo.

| Nº | Título | Base | Do que abrimos mão |
| --- | --- | --- | --- |
| 0033 | Porta de pagamentos com mock padrão e sandbox fixo, cliente `urllib` e prazo de 10 s | R2, R3, R4, R14 | Conveniências de `requests`/`httpx` (sessão, reenvio automático); produção da Asaas só com mudança de código; o mock não reproduz regras internas da Asaas (taxas, recusas de divisão), que só aparecem no sandbox. |
| 0034 | Divisão por valor fixo calculado pela API, percentual único por configuração | R5, R8 | Percentual por pessoa profissional; a taxa da Asaas sai só da parte da Lacrei Saúde, e `valor_lacrei` mostrado é bruto; percentual alto com valor baixo pode ser recusado pela Asaas (502). |
| 0035 | Uma cobrança ativa por consulta: trava na consulta, restrição parcial única e referência determinística | R7 | Durante a criação (até 10 s), remarcar ou cancelar a mesma consulta espera; uma cobrança órfã de tempo esgotado é removida, não aproveitada; um cliente Asaas novo por cobrança. |
| 0036 | Webhook com token próprio em tempo constante, fora dos limites, idempotente pela máquina de estados | R9 | Proteção por limite de requisições no webhook (só o token protege); registro auditável dos eventos recebidos (só o log); processamento assíncrono (a Asaas espera o processamento). |
| 0037 | CPF/CNPJ da pessoa pagadora só em trânsito | R10, R7 | Reaproveitar o cliente da Asaas entre cobranças; a pessoa cliente da API precisa informar o documento a cada cobrança. |
| 0038 | Conta de recebimento no app de pagamentos, sem exclusão | R11 | A carteira não é conferida na Asaas no cadastro (erro só aparece como 502 na cobrança); conta de pessoa profissional inativa continua no banco. |
| 0039 | Cobrança e consulta canceladas por rotas separadas | R6, spec (clarify 3) | **Risco aceito**: a pessoa pode pagar a cobrança de uma consulta já cancelada se ninguém cancelar a cobrança; o pagamento é registrado (`paga`) e o estorno é manual, no painel da Asaas. Sem estorno pela API. |

Erros a partir de **E-029** e melhorias a partir de **M-031** a registrar no fim:

- M-031: tabela de eventos do webhook com retenção curta, se a auditoria pedir mais que o log;
- M-032: reconciliação periódica de cobranças `pendente` com a Asaas (webhook perdido depois de
  14 dias de fila interrompida);
- M-033: conferir a carteira na Asaas no cadastro da conta de recebimento;
- M-034: cancelar a cobrança junto com a consulta (hoje são rotas separadas, ADR 0039);
- M-035: limite de tamanho do corpo JSON nas rotas das specs 001 a 004 (o
  `DATA_UPLOAD_MAX_MEMORY_SIZE` não vale para o DRF; só o webhook confere o `Content-Length`);
- M-036: reaproveitar clientes da Asaas sem guardar o documento.

## Complexity Tracking

Nenhuma violação a justificar.
