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

## Respostas sem corpo

Duas respostas desta spec não têm corpo, como o 204 que a P4 já prevê, e por isso não levam o
envelope nem outro JSON:

| Resposta | Status | Origem |
| --- | --- | --- |
| Redirecionamento para HTTPS (produção) | 301 + `Location` | `SecurityMiddleware` do Django |
| Preflight de CORS (`OPTIONS` + `Access-Control-Request-Method`) | 200 | `CorsMiddleware` |

O `Content-Type` que o Django põe nessas respostas não acompanha corpo: nenhum conteúdo que não
seja JSON é enviado. Os testes conferem que o corpo é vazio.

O envelope nunca repete o `detail` da biblioteca de JWT (texto em inglês, com o motivo técnico):
só o código e a mensagem da tabela, com `details: null`.
