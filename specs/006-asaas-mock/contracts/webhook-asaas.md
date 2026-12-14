# Contrato: webhook da Asaas

Rota: `POST /api/v1/webhooks/asaas/` (nome de rota `webhook_asaas`). Única rota nova **sem** o
token de acesso da 002 (constituição P3). Chamada pela Asaas (ou pelo `curl` do quickstart, com o
mock). Detalhes e fontes em [R9](../research.md#r9-webhook-token-idempotência-e-eventos-adr).

| Método | Sucesso | Erros possíveis |
| --- | --- | --- |
| `POST` | 200 `{"recebido": true}` | 400, 401, 415 |

Outros métodos → 405. Não conta no limite anônimo da 002 (FR-019) e, sem JWT, não conta no
limite de conta. Corpo acima de 2,5 MB (`DATA_UPLOAD_MAX_MEMORY_SIZE`) → 400 `bad_request`: o
webhook confere o `Content-Length` depois do token e antes de ler o corpo, porque o limite do
Django não vale para JSON lido pelo DRF ([R9](../research.md#r9-webhook-token-idempotência-e-eventos-adr)).

## Autenticação

- Cabeçalho **`asaas-access-token`**, com o valor de `ASAAS_WEBHOOK_TOKEN` (32 a 255 caracteres).
- Comparação em tempo constante (`hmac.compare_digest`).
- 401 `authentication_failed` no envelope quando: o cabeçalho falta; o valor é diferente; a
  variável não está configurada no ambiente (recusa tudo); o token vem no corpo, na query string
  ou no `Authorization` (não são lidos); só há um JWT válido.
- O log de falha registra só o código do envelope (como a 002), nunca o valor recebido.

## Corpo

JSON da Asaas ([R1.5](../research.md#r15-webhook)). A API lê só:

| Campo | Obrigatório | Uso |
| --- | --- | --- |
| `id` | não | id do evento, só para o log |
| `event` | sim | tipo do evento (texto até 100) |
| `payment.id` | um dos dois | busca por `asaas_id` |
| `payment.externalReference` | um dos dois | busca por `referencia`, se não houver `payment.id` |
| `payment.clientPaymentDate`, `payment.paymentDate`, `payment.confirmedDate` | não | data do pagamento (nessa ordem de preferência), formato `AAAA-MM-DD` |

Todo o resto é ignorado (a Asaas avisa que campos novos podem surgir). Textos passam pela regra de
texto da 002 com tamanho máximo.

## Efeito

| Evento | Transição | Resposta |
| --- | --- | --- |
| `PAYMENT_RECEIVED`, `PAYMENT_CONFIRMED` | `pendente`/`vencida` → `paga`, com `data_pagamento` | 200 |
| `PAYMENT_OVERDUE` | `pendente` → `vencida` | 200 |
| `PAYMENT_DELETED` | `pendente`/`vencida` → `cancelada` | 200 |
| `PAYMENT_REFUNDED` | `paga` → `estornada` | 200 |
| qualquer um, transição não permitida ou repetida | nenhuma | 200 |
| outro tipo de evento | nenhuma | 200 |
| cobrança desconhecida | nenhuma | 200 |
| pagamento de cobrança `vencida` quando a consulta já tem outra cobrança `pendente` ou `paga` | nenhuma; log de aviso com `resultado=conflito` (E-030) | 200 |

- Idempotente: o mesmo evento N vezes = 1 mudança (SC-004).
- Log: id do evento, tipo, id da cobrança (ou `desconhecida`) e resultado (`aplicado`,
  `ignorado`, `desconhecida` ou `conflito`). Nunca o corpo, o link de pagamento ou o token.

## Erros

| Status | Código | Quando |
| --- | --- | --- |
| 400 | `validation_error` | falta `event`, ou faltam `payment.id` e `payment.externalReference`; data fora do formato; texto com controle ou HTML |
| 400 | `parse_error` | corpo que não é JSON |
| 400 | `bad_request` | `Content-Length` acima de 2,5 MB (conferido antes de ler o corpo) |
| 401 | `authentication_failed` | ver Autenticação |
| 405 | `method_not_allowed` | método diferente de `POST` |
| 415 | `unsupported_media_type` | `Content-Type` que não é JSON |

Qualquer resposta diferente de 200 conta como falha para a Asaas; 15 seguidas interrompem a fila
(o `docs/ASAAS.md` explica como reativar).
