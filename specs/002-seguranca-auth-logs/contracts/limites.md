# Contrato: limite de requisições

Requisitos: FR-008 a FR-011. Decisão: [research.md R8](../research.md).

| Escopo | Onde | Contado por | Padrão | Variável |
| --- | --- | --- | --- | --- |
| `auth_token` | `POST /api/v1/auth/token/` (substitui os demais nessa rota) | IP | 5/min | `THROTTLE_RATE_TOKEN` |
| `anon` | rotas sem autenticação válida que chegam à view (na prática, `/auth/token/refresh/`) | IP | 60/hora | `THROTTLE_RATE_ANON` |
| `user` | rotas protegidas, com autenticação válida | conta | 1000/hora | `THROTTLE_RATE_USER` |
| — | `GET /api/v1/health/` | — | sem limite | — |

- Formato das taxas: `<número>/<unidade>`, com unidade `s`, `sec`, `min`, `hour` ou `day` (e as
  abreviações aceitas pelo DRF: `m`, `h`, `d`). Valor inválido → o serviço não inicia
  (`ImproperlyConfigured` com o nome da variável).
- IP: endereço da conexão (`REMOTE_ADDR`) quando `THROTTLE_NUM_PROXIES=0` (padrão). Com `N > 0`,
  o N-ésimo endereço da direita no `X-Forwarded-For`. Nunca o cabeçalho inteiro.
- Excedido: 429, envelope `throttled`, cabeçalho `Retry-After` com os segundos (inteiro) até
  liberar.
- Pedidos de token com credenciais erradas contam no limite.
- Rota protegida sem credencial responde 401 antes da checagem de limite e não conta.
- Contagem em memória, por processo: com `WEB_CONCURRENCY=2`, o limite efetivo pode chegar ao
  dobro. Reiniciar o processo zera a contagem.
