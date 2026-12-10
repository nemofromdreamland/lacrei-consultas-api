# Contrato: erros das rotas de consultas

O envelope continua o da spec 001 (`{"error": {"code", "message", "details", "request_id"}}`).
Esta spec **não** acrescenta código nem muda mensagem: reutiliza `validation_error` (400) e o
`conflict` (409) da spec 003, com o motivo específico em `details`.

## 409 `conflict`

Mensagem geral (tabela `MENSAGENS`, spec 003): `Os dados informados conflitam com um cadastro
existente.`

| Rota | Situação | `details` |
| --- | --- | --- |
| `POST`, `PUT`, `PATCH /consultas/` | horário cruza outra consulta agendada da mesma pessoa profissional | `{"inicio": ["Esta pessoa profissional já tem consulta agendada neste horário."]}` |
| `PUT`, `PATCH`, `DELETE /consultas/<id>/` | consulta já começou (em andamento ou passada) | `{"non_field_errors": ["Esta consulta já começou e não pode ser alterada nem cancelada."]}` |
| `PUT`, `PATCH`, `DELETE /consultas/<id>/` | consulta cancelada | `{"non_field_errors": ["Esta consulta está cancelada e não pode ser alterada nem cancelada."]}` |
| `DELETE /profissionais/<id>/` | consulta agendada da pessoa profissional que ainda não terminou | `{"non_field_errors": ["Há consulta agendada com esta pessoa profissional que ainda não terminou. Cancele ou remarque as futuras e aguarde o término das que estão em andamento antes de excluir o cadastro. (E-020)"]}` |

- `details` nunca traz identificador, horário ou nome de outra consulta (FR-017).
- Quando um pedido tem dado inválido (400) e também cairia num 409 de estado, vale a ordem: 404 da
  rota, depois 400 do serializer (formato), depois o 409 de estado, depois 400 das regras do
  serviço (pessoa profissional, janela), depois 409 de horário.

## 400 `validation_error`

Mensagens próprias em [consultas.md](consultas.md#mensagens-de-validação-próprias-desta-spec-400-validation_error).
O `details` segue o padrão da 001: campo → lista de mensagens.

## Outros códigos

401 (`not_authenticated`, `token_not_valid`), 404 (`not_found`), 405 (`method_not_allowed`),
415 (`unsupported_media_type`) e 429 (`throttled`) vêm das specs 001 e 002, sem mudança.
