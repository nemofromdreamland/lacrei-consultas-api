# Contrato: envelope de erro

Requisitos: FR-012 a FR-016, SC-003, SC-004. Decisões:
[research.md R8](../research.md#r8-envelope-de-erro-e-handlers-adr).

Vale para **toda** resposta de erro do serviço: exceções do DRF e erros gerados fora dele
(roteamento, middleware, host inválido), via `handler400`, `handler403`, `handler404` e
`handler500`. A única exceção é o 503 do health ([health.md](health.md)), prevista em P4 pela
constituição 1.1.0.

```json
{
  "error": {
    "code": "method_not_allowed",
    "message": "Método não permitido para este endereço.",
    "details": null,
    "request_id": "3f2b8c1e-9d4a-4f6b-8a2e-1c5d7e9f0a3b"
  }
}
```

- `Content-Type: application/json` sempre; nunca HTML.
- `request_id` é igual ao cabeçalho `X-Request-ID` da mesma resposta.
- Nunca contém stack trace, trecho de SQL, caminho de arquivo, nome de host do banco nem o texto
  original da exceção.

## Códigos e mensagens

A tabela mora em `apps/core/exceptions.py`. As mensagens abaixo são as propostas; a redação final
pode ser ajustada na implementação, mantendo português, linguagem neutra e nenhum detalhe técnico.

| HTTP | `code` | `message` (proposta) | Origem | Nesta spec |
| --- | --- | --- | --- | --- |
| 400 | `bad_request` | "Requisição inválida." | `handler400` (ex.: host não permitido) | testado |
| 400 | `validation_error` | "Dados inválidos. Confira os campos informados." | `ValidationError` do DRF; `details` = erros por campo | estrutura pronta, sem endpoint com entrada |
| 400 | `parse_error` | "Não foi possível ler o corpo da requisição." | `ParseError` | estrutura pronta |
| 401 | `not_authenticated` | "Autenticação necessária." | `NotAuthenticated` | usado a partir da 002 |
| 401 | `authentication_failed` | "Não foi possível autenticar com as credenciais informadas." | `AuthenticationFailed` | usado a partir da 002 |
| 403 | `permission_denied` | "Você não tem permissão para esta ação." | `PermissionDenied` (DRF e Django), `handler403` | estrutura pronta |
| 404 | `not_found` | "Recurso não encontrado." | `NotFound`, `Http404`, `handler404` | testado |
| 405 | `method_not_allowed` | "Método não permitido para este endereço." | `MethodNotAllowed` | testado |
| 406 | `not_acceptable` | "Formato de resposta não suportado." | `NotAcceptable` | estrutura pronta |
| 415 | `unsupported_media_type` | "Tipo de conteúdo não suportado." | `UnsupportedMediaType` | estrutura pronta |
| 429 | `throttled` | "Muitas requisições. Tente novamente mais tarde." | `Throttled` | usado a partir da 002 |
| 500 | `internal_error` | "Ocorreu um erro interno. Tente novamente mais tarde." | exceção inesperada no DRF ou `handler500` | testado |

Códigos de outras `APIException` não listadas usam o `default_code` da exceção e uma mensagem
genérica pelo status HTTP.

## Registro em log

- Toda falha 500 gera um registro de nível ERROR com `exc_info` e o mesmo `request_id` (logger
  `api.errors` dentro do DRF; `django.request` fora dele).
- O log nunca inclui corpo da requisição, cabeçalho `Authorization`, senhas, tokens ou dados
  pessoais.

## Exemplos

```bash
curl -i http://localhost:8000/api/v1/nao-existe/            # 404 not_found
curl -i -X DELETE http://localhost:8000/api/v1/health/      # 405 method_not_allowed
curl -i -H "Host: invalido.exemplo" http://localhost:8000/api/v1/health/   # 400 bad_request
```
