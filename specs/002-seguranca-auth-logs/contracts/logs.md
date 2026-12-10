# Contrato: registros (logs)

Requisitos: FR-019 a FR-023. Decisões: [research.md R9 e R10](../research.md).

Saída: `stdout`, **um objeto JSON por linha**, UTF-8, para todo logger configurado (`api.*`,
`django`, `django.request`).

## Chaves

| Chave | Sempre | Conteúdo |
| --- | --- | --- |
| `timestamp` | sim | ISO 8601 em UTC com milissegundos, ex.: `2026-12-09T14:03:12.481Z` |
| `level` | sim | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `logger` | sim | nome do logger, ex.: `api.access` |
| `message` | sim | texto fixo do ponto de log, em português |
| `request_id` | sim | identificador da requisição, ou `"-"` fora de uma requisição |
| `method`, `path`, `status`, `duration_ms` | só quando o ponto de log os passa | únicos extras aceitos; qualquer outro `extra` é descartado |
| `exception` | só com exceção | `{"type": "django.db.utils.IntegrityError", "stack": ["apps/x.py:42 em criar", ...], "causes": ["psycopg.errors.UniqueViolation"]}`; **nunca a mensagem da exceção** |

## Registro de acesso (`api.access`)

Um por requisição atendida, inclusive 404 de roteamento, 301 de HTTPS, preflight e 500.

```json
{"timestamp": "2026-12-09T14:03:12.481Z", "level": "INFO", "logger": "api.access", "message": "Requisição atendida.", "request_id": "3f0c...", "method": "GET", "path": "/api/v1/health/", "status": 200, "duration_ms": 12}
```

- `path`: sem query string; até 512 caracteres (cortado).
- Nível: `INFO` (< 400), `WARNING` (400 a 499), `ERROR` (≥ 500).

## Outros pontos de log desta spec

| Logger | Nível | Mensagem | Quando |
| --- | --- | --- | --- |
| `api.auth` | WARNING | "Falha de autenticação." (código no texto, ex.: `código=token_not_valid`) | toda resposta 401 |
| `api.errors` | ERROR | "Erro inesperado ao processar a requisição." + `exception` | já existente (001), agora sem a mensagem da exceção |

## Nunca aparece em nenhum registro

Corpo da requisição ou da resposta; cabeçalho `Authorization` ou `Cookie`; senha; token (acesso
ou renovação); query string; nome de usuário; id da conta; e-mail ou outro dado pessoal; mensagem
de exceção; valores de variáveis locais.

Exceção conhecida: as linhas de início e parada dos workers do gunicorn continuam em texto, sem
dados de requisição ([research.md R10](../research.md); FR-020).

Mensagens dos loggers do Django (ex.: `django.security.DisallowedHost`, que cita o valor do
cabeçalho `Host` recusado) entram na chave `message` como o Django as escreve. Elas não trazem
credencial, corpo nem dado pessoal; a regra fica registrada no ADR 0014.
