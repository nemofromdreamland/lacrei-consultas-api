# ADR 0005 — Identificador da requisição com `X-Request-ID` e UUID4

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
Quando alguém relata um erro, precisamos achar o registro exato no log sem pedir dados pessoais
(FR-017 a FR-019). O identificador precisa estar no cabeçalho de toda resposta, no corpo dos
erros e em cada linha de log da requisição, inclusive em erros gerados por middlewares (host
inválido). Aceitar o valor enviado pelo cliente ajuda a rastrear chamadas entre serviços, mas um
valor arbitrário poderia injetar quebras de linha ou texto falso nos logs.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| ULID ou UUID7 | Ordenáveis por tempo | Dependência nova ou Python 3.14 |
| `django-guid` / `django-request-id` | Prontos | Dependências novas (P8) |
| `threading.local` para guardar o valor | Simples | Não acompanha código assíncrono |
| **UUID4 nativo + `ContextVar` + middleware próprio** | Sem dependência; 122 bits aleatórios | Não ordenável |

## Decisão
`RequestIdMiddleware` é o primeiro item de `MIDDLEWARE`. Reaproveita `X-Request-ID` se casar
inteiro com `[A-Za-z0-9._-]{1,128}` (só ASCII); senão, gera `str(uuid.uuid4())` (36 caracteres).
Grava o valor em `request.request_id` e numa `ContextVar`, escreve o cabeçalho em toda resposta
e restaura a `ContextVar` no `finally`. `RequestIdFilter` injeta `request_id` em todo registro de
log (`-` fora de requisição), no formato
`%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s`.

## Do que abrimos mão
- **Valor do cliente pode se repetir:** um cliente pode mandar sempre o mesmo `X-Request-ID`, e
  o log terá várias requisições com o mesmo valor. Mitigação: o valor só serve para busca; o
  horário de cada linha separa as requisições.
- **Valor inválido é descartado em silêncio:** o cliente não é avisado de que o identificador foi
  trocado. Mitigação: o valor final sempre volta no cabeçalho da resposta.
- **Não ordenável:** UUID4 não indica a ordem das requisições. Mitigação: o log tem horário.
- **`assertLogs` não passa pelo filtro:** testes que conferem o `request_id` do log precisam de
  um handler de captura com `RequestIdFilter`. Mitigação: o handler está em `test_erros.py`, com
  comentário explicando.

## Quando revisitar
Se houver tracing distribuído (OpenTelemetry), trocar pelo cabeçalho `traceparent` e manter
`X-Request-ID` como apelido.
