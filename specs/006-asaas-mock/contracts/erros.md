# Contrato: erros das rotas de pagamentos

O envelope continua o da spec 001 (`{"error": {"code", "message", "details", "request_id"}}`).
Esta spec acrescenta **um** código, `payment_gateway_error` (502); o resto reutiliza
`validation_error` (400), `conflict` (409) e os códigos das specs 001 e 002.

## 502 `payment_gateway_error` (novo)

- Mensagem (tabela `MENSAGENS`): `Não foi possível falar com o serviço de pagamentos. Tente
  novamente em alguns minutos.`
- `details`: `null`. Nunca traz a mensagem, o corpo, o status ou o endereço da Asaas.
- Quando: na criação ou no cancelamento de cobrança, se a Asaas (ou o mock em teste) não responde
  em 10 s no total, responde 5xx, recusa com 4xx (inclusive carteira inexistente ou da própria
  conta, divisão acima do `netValue`, valor fora do limite dela) ou devolve algo ilegível.
- Efeito: nada gravado na criação; nada muda no cancelamento.

## 409 `conflict`

Mensagem geral da spec 003: `Os dados informados conflitam com um cadastro existente.`

| Rota | Situação | `details` |
| --- | --- | --- |
| `POST /cobrancas/` | consulta cancelada | `{"consulta": ["Esta consulta está cancelada e não pode receber cobrança."]}` |
| `POST /cobrancas/` | consulta já começou | `{"consulta": ["Esta consulta já começou e não pode receber cobrança."]}` |
| `POST /cobrancas/` | pessoa profissional sem conta de recebimento | `{"consulta": ["A pessoa profissional desta consulta não tem conta de recebimento. Cadastre a conta antes de cobrar."]}` |
| `POST /cobrancas/` | consulta já tem cobrança `pendente` ou `paga` | `{"consulta": ["Esta consulta já tem cobrança pendente ou paga."]}` |
| `DELETE /cobrancas/<id>/` | cobrança `paga` | `{"non_field_errors": ["Esta cobrança já foi paga e não pode ser cancelada. Faça o estorno no painel da Asaas."]}` |
| `DELETE /cobrancas/<id>/` | cobrança `cancelada` ou `estornada` | `{"non_field_errors": ["Esta cobrança já está cancelada ou estornada."]}` |
| `POST /contas-recebimento/` | já existe conta para a pessoa profissional | `{"profissional": ["Esta pessoa profissional já tem conta de recebimento. Altere a existente."]}` |

`details` nunca traz identificador de outra cobrança, CPF/CNPJ ou dado da Asaas.

## 401

- Rotas de cobranças e contas: `not_authenticated` ou `token_not_valid` (spec 002, sem mudança).
- Webhook: `authentication_failed` (token próprio, [webhook-asaas.md](webhook-asaas.md)).

## Outros códigos

400 (`validation_error`, `parse_error`, `bad_request`), 404 (`not_found`), 405
(`method_not_allowed`), 415 (`unsupported_media_type`), 429 (`throttled`) e 500
(`internal_error`) vêm das specs 001 e 002, sem mudança.
