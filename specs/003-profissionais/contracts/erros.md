# Contrato: mudanças no envelope de erro

O envelope continua o da spec 001 (`{"error": {"code", "message", "details", "request_id"}}`). Esta
spec acrescenta um código.

| Código | Status | Mensagem | `details` | Quem usa |
| --- | --- | --- | --- | --- |
| `conflict` | 409 | `Os dados informados conflitam com um cadastro existente.` | objeto campo → lista de mensagens | unicidade de profissionais (003); consultas futuras na exclusão e conflito de horário (004) |

- A exceção é `ConflictError` em `apps/core/exceptions.py`. É a única exceção não-`ValidationError`
  cujo `details` vai para o envelope.
- A mensagem vem da tabela `MENSAGENS`, como as demais (ADR 0004); o texto de `details` é escrito
  pelo serviço, nunca copiado de exceção do banco (nada de nome de restrição, SQL ou valor de
  outro cadastro).
- Nenhum código existente muda. Os 400, 401, 404, 405 e 429 das rotas de profissionais usam os
  códigos da 001 e da 002 (`validation_error`, `parse_error`, `not_authenticated`,
  `token_not_valid`, `not_found`, `method_not_allowed`, `throttled`).
