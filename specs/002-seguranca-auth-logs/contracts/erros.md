# Contrato: mudanças no envelope de erro

Base: [contrato da 001](../../001-fundacao/contracts/erros.md), que continua valendo. Aqui estão
só as mudanças desta spec.

## Código novo

| Código | Status | Mensagem | Quando |
| --- | --- | --- | --- |
| `token_not_valid` | 401 | "Token inválido ou expirado." | Token JWT expirado, adulterado, malformado ou do tipo errado |

## Códigos que passam a aparecer

| Código | Status | Mensagem (já na tabela da 001) | Origem nesta spec |
| --- | --- | --- | --- |
| `not_authenticated` | 401 | "Autenticação necessária." | Rota protegida sem credencial. **Antes desta spec era 403**, porque não havia esquema de autenticação para o `WWW-Authenticate`. |
| `authentication_failed` | 401 | "Não foi possível autenticar com as credenciais informadas." | Credenciais erradas, conta inativa ou apagada, cabeçalho `Bearer` malformado |
| `throttled` | 429 | "Muitas requisições. Tente novamente mais tarde." | Limite excedido; cabeçalho `Retry-After` em segundos |
| `validation_error` | 400 | (sem mudança) | Inclui as mensagens da regra de texto em `details` ([texto.md](texto.md)) |
| `permission_denied` | 403 | (sem mudança) | Também para falha de CSRF (`CSRF_FAILURE_VIEW`), que hoje não ocorre porque as views do DRF são isentas |

Respostas 401 trazem `WWW-Authenticate: Bearer realm="api"`.

O envelope nunca repete o `detail` da biblioteca de JWT (texto em inglês, com o motivo técnico):
só o código e a mensagem da tabela, com `details: null`.
