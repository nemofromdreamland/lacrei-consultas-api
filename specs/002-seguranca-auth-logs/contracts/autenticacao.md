# Contrato: autenticação por token

Requisitos: FR-001 a FR-007, FR-023. Decisões: [research.md R1 a R5](../research.md).

Rotas públicas (sem `Authorization`), só `POST`, corpo JSON. Outro método → 405
`method_not_allowed` no envelope ([erros.md](erros.md)).

## `POST /api/v1/auth/token/` — obter tokens

Requisição:

```json
{"username": "equipe-lacrei", "password": "senha da conta"}
```

| Campo | Regra |
| --- | --- |
| `username` | obrigatório; regra de texto ([texto.md](texto.md)), até 150 caracteres |
| `password` | obrigatório; até 128 caracteres; não passa pela regra de texto e não é alterado |

| Situação | Status | Corpo |
| --- | --- | --- |
| Conta ativa e senha correta | 200 | `{"refresh": "<jwt>", "access": "<jwt>"}` |
| Campo ausente, vazio, acima do limite, `username` com HTML ou caractere de controle | 400 | envelope `validation_error`, `details` por campo |
| Corpo não-JSON | 400 | envelope `parse_error` |
| Usuário inexistente, senha errada ou conta inativa | 401 | envelope `authentication_failed`, mesma mensagem nos três casos |
| Limite do endereço de token excedido | 429 | envelope `throttled` + `Retry-After` ([limites.md](limites.md)) |

## `POST /api/v1/auth/token/refresh/` — renovar o token de acesso

Requisição: `{"refresh": "<jwt>"}`

| Situação | Status | Corpo |
| --- | --- | --- |
| Token de renovação válido, conta ativa | 200 | `{"access": "<jwt>"}` (sem novo `refresh`: não há rotação) |
| `refresh` ausente ou vazio | 400 | envelope `validation_error` |
| Token expirado, adulterado, malformado ou de acesso no lugar do de renovação | 401 | envelope `token_not_valid` |
| Conta inativa ou apagada depois da emissão | 401 | envelope `authentication_failed` |
| Limite anônimo excedido | 429 | envelope `throttled` + `Retry-After` |

## Rotas protegidas (todas as outras, exceto `GET /api/v1/health/`)

Cabeçalho: `Authorization: Bearer <access>`.

| Situação | Status | Corpo e cabeçalhos |
| --- | --- | --- |
| Token de acesso válido, conta ativa | conforme a rota | — |
| Sem `Authorization`, ou com outro esquema (ex.: `Basic`) | 401 | envelope `not_authenticated` + `WWW-Authenticate: Bearer realm="api"` |
| `Bearer` sem token, ou com mais de um valor | 401 | envelope `authentication_failed` + `WWW-Authenticate` |
| Token expirado, adulterado, malformado ou de renovação | 401 | envelope `token_not_valid` + `WWW-Authenticate` |
| Conta inativa ou apagada depois da emissão | 401 | envelope `authentication_failed` + `WWW-Authenticate` |

Rota inexistente continua 404 `not_found`, com ou sem credencial (roteamento antes da
autenticação).

## Tokens

| Token | Validade | Variável | Uso |
| --- | --- | --- | --- |
| Acesso | 15 min | `JWT_ACCESS_TOKEN_MINUTES` | cabeçalho `Authorization` das rotas protegidas |
| Renovação | 24 h | `JWT_REFRESH_TOKEN_HOURS` | só no corpo de `/auth/token/refresh/` |

JWT HS256 assinado com a `DJANGO_SECRET_KEY`: trocar a chave invalida todos os tokens emitidos.
Conteúdo (claims): `token_type`, `exp`, `iat`, `jti` e `user_id` (id numérico interno da conta,
sem nome nem e-mail). O token não é guardado pelo serviço e não pode ser revogado (M-001).

## Registro

Toda resposta 401 gera um aviso em `api.auth` ("Falha de autenticação.") com o código e o
`request_id`, sem nome de usuário, senha ou token ([logs.md](logs.md)).
