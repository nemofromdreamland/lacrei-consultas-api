# Contrato: rotas de consultas

Base: `/api/v1/consultas/`. Todas as rotas exigem `Authorization: Bearer <token de acesso>`
(spec 002). Corpo e respostas em JSON (`Content-Type: application/json`). Erros no envelope da
spec 001 (ver [erros.md](erros.md)). Limite de requisições de conta autenticada da 002
(`THROTTLE_RATE_USER`, padrão 1000/hora).

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/consultas/` | 200 lista paginada | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/consultas/` | 201 consulta | 400, 401, 409, 429 |
| `GET` | `/api/v1/consultas/<id>/` | 200 consulta | 401, 404, 429 |
| `PUT` | `/api/v1/consultas/<id>/` | 200 consulta | 400, 401, 404, 409, 429 |
| `PATCH` | `/api/v1/consultas/<id>/` | 200 consulta | 400, 401, 404, 409, 429 |
| `DELETE` | `/api/v1/consultas/<id>/` | 204 sem corpo (cancela) | 401, 404, 409, 429 |

Outros métodos respondem 405 (`method_not_allowed`). Rota sem barra final responde 404. `<id>` que
não é UUID ou de consulta inexistente responde 404 (`not_found`). Consulta cancelada **não** é 404:
a busca responde 200 com `situacao: "cancelada"`.

## Representação da consulta

```json
{
  "id": "9b2e4c1a-7f3d-4e8b-a1c2-5d6e7f8a9b0c",
  "profissional": "6f1c0e0a-2b7d-4c55-9a51-0d3b8f6c2e11",
  "profissional_nome_social": "Ana Souza",
  "inicio": "2026-12-11T10:00:00-03:00",
  "duracao_minutos": 50,
  "fim": "2026-12-11T10:50:00-03:00",
  "nome_social_pessoa_atendida": "Bruno Lima",
  "situacao": "agendada",
  "criado_em": "2026-12-10T15:20:00.123456-03:00",
  "atualizado_em": "2026-12-10T15:20:00.123456-03:00"
}
```

- `id`, `profissional_nome_social`, `fim`, `situacao`, `criado_em` e `atualizado_em` são só de
  leitura: enviados no corpo, são ignorados.
- Datas no fuso `America/Sao_Paulo`, formato ISO 8601 do DRF.
- `profissional_nome_social` é o nome social atual do cadastro, mesmo que ele esteja inativo.
- Não há nome civil, documento, contato nem observações; enviados, são ignorados e não gravados.

## Corpo de agendamento e atualização

| Campo | `POST` / `PUT` | `PATCH` | Validação |
| --- | --- | --- | --- |
| `profissional` | obrigatório | opcional | UUID de um cadastro de profissional ativo |
| `inicio` | obrigatório | opcional | ISO 8601 (`AAAA-MM-DDThh:mm[:ss][fuso]`); sem fuso = horário de Brasília; de `agora + 1 min` a `agora + 365 dias` |
| `duracao_minutos` | opcional (padrão 50 no `POST`) | opcional | inteiro de 15 a 240 |
| `nome_social_pessoa_atendida` | obrigatório | opcional | texto, 1–120 |

"Texto" = regra de texto da 002. Em `PUT`, `duracao_minutos` omitida mantém a duração atual.
Na atualização, a janela de `inicio` só é conferida quando o início ou a pessoa profissional
muda: um `PUT` que reenvia o horário e a pessoa profissional atuais não confere a janela
(ADR 0024).

### Mensagens de validação próprias desta spec (400, `validation_error`)

| Campo | Situação | Mensagem |
| --- | --- | --- |
| `profissional` | fora do formato, inexistente ou inativo | `Pessoa profissional não encontrada ou inativa.` |
| `inicio` | antes de `agora + 1 min` | `O início da consulta precisa estar no futuro.` |
| `inicio` | depois de `agora + 365 dias` | `O início da consulta pode ser no máximo 365 dias à frente.` |
| `duracao_minutos` | fora de 15–240 | mensagens padrão do DRF 3.18, com a grafia da tradução pt-BR dele (`Certifque-se de que este valor seja maior ou igual a 15.` / `menor ou igual a 240.`) |

Formato de data inválido e data impossível usam a mensagem do DRF (`Formato inválido para data e
hora. Use um dos formatos a seguir: ...`).

### 409 (exemplo: horário ocupado)

```json
{
  "error": {
    "code": "conflict",
    "message": "Os dados informados conflitam com um cadastro existente.",
    "details": {
      "inicio": ["Esta pessoa profissional já tem consulta agendada neste horário."]
    },
    "request_id": "0b7c..."
  }
}
```

Todos os motivos de 409 estão em [erros.md](erros.md).

### Regras de agenda

- Duas consultas `agendada` da mesma pessoa profissional não podem ter intervalos
  `[inicio, fim)` que se cruzem. Encostadas (uma termina às 10h50, a outra começa às 10h50) são
  aceitas. Canceladas não contam. Na remarcação, a própria consulta não conta.
- Só consulta `agendada` com `inicio` ainda no futuro pode ser alterada (`PUT`, `PATCH`) ou
  cancelada (`DELETE`).

## Lista

`GET /api/v1/consultas/?<parâmetros>`

| Parâmetro | Valor | Efeito | Inválido |
| --- | --- | --- | --- |
| `page` | inteiro ≥ 1 ou `last` | página | 404 `not_found` |
| `page_size` | 1–100 | itens por página (padrão 20) | acima de 100 vira 100; não inteiro positivo vira 20 |
| `profissional` | UUID | consultas desse cadastro, ativo ou inativo | 400, `details.profissional` |
| `inicio_de` | data `AAAA-MM-DD` | `inicio` a partir das 00:00 do dia (Brasília) | 400, `details.inicio_de` |
| `inicio_ate` | data `AAAA-MM-DD` | `inicio` antes das 00:00 do dia seguinte (Brasília) | 400, `details.inicio_ate` |
| `situacao` | `agendada` ou `cancelada` | igualdade | 400, `details.situacao` |
| `ordering` | lista separada por vírgula de `inicio`, `criado_em`, `atualizado_em`, cada um com `-` opcional | ordem | 400, `details.ordering` |

- `inicio_de` depois de `inicio_ate`: 400, `details.inicio_ate` (`A data final precisa ser igual
  ou posterior à data inicial.`).
- `profissional` que não existe: 200 com lista vazia (não revela quais cadastros existem).
- Parâmetro vazio ou só com espaços (`?situacao=`, `?situacao=%20`) é ignorado. Parâmetros
  desconhecidos são ignorados. Filtro ou `ordering` repetido (`?situacao=agendada&situacao=cancelada`)
  responde 400 com `{"situacao": ["Informe este parâmetro uma única vez."]}` em `details`
  (ADR 0025).
- O nome da pessoa atendida não é filtro (dado de saúde fora da URL).
- Os parâmetros de lista só valem em `GET /consultas/`; nas rotas `/consultas/<id>/` são
  ignorados.

### Busca por profissional (exemplo)

`GET /api/v1/consultas/?profissional=6f1c0e0a-2b7d-4c55-9a51-0d3b8f6c2e11&inicio_de=2026-12-11&inicio_ate=2026-12-17&situacao=agendada`

### Ordem

- Padrão: `inicio` crescente (a mais próxima primeiro), depois `id`.
- Toda ordem termina em `id`, para a paginação não repetir nem pular consultas.

### Resposta 200

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [ { "...": "consulta como na representação acima" } ]
}
```

## Cancelamento

`DELETE /api/v1/consultas/<id>/` → 204 sem corpo. A consulta passa a `situacao: "cancelada"`,
continua na busca e na lista, deixa de ocupar a agenda e deixa de impedir a exclusão da pessoa
profissional. Não há como desfazer: agenda-se uma consulta nova.

## Efeito na exclusão de profissional (rota da spec 003)

`DELETE /api/v1/profissionais/<id>/` passa a responder 409 (`conflict`) enquanto houver consulta
`agendada` desse cadastro cujo `fim` ainda não chegou (futura ou em andamento). Os demais
comportamentos da rota (204, 404, 401) não mudam.
