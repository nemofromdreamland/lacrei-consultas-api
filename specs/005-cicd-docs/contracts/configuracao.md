# Contrato: configuração (variáveis novas e mudanças)

Complementa os contratos de configuração das specs [001](../../001-fundacao/contracts/configuracao.md)
e [002](../../002-seguranca-auth-logs/contracts/configuracao.md), que continuam valendo. Fonte:
[research.md](../research.md) R1, R5, R6 e R8.

## Variáveis novas ou com regra nova

| Variável | Onde | Obrigatória | Regra | Segredo |
| --- | --- | --- | --- | --- |
| `DATABASE_URL` | todas as settings | **sim em produção**; opcional nos outros ambientes | `postgres://` ou `postgresql://usuario:senha@host[:porta]/banco[?sslmode=...&channel_binding=...]`. Se definida, prevalece sobre as `POSTGRES_*`. Em produção, `sslmode` DEVE ser `require`, `verify-ca` ou `verify-full`. Outros parâmetros da URL são ignorados; `connect_timeout` fica em 3 s. | **sim** |
| `RUN_MIGRATIONS_ON_START` | `docker/entrypoint.sh` | não (padrão: não migra) | `true` faz o entrypoint rodar `migrate --noinput` antes do `CMD`. O `docker-compose.yml` define `true`; o Render não define. | não |
| `APP_VERSION` | settings | não | Como hoje, definida pelo build da CI. Vazia: usa `RENDER_GIT_COMMIT`; vazia também: `dev`. O `Dockerfile` passa a ter `ARG APP_VERSION=` vazio. | não |
| `RENDER_GIT_COMMIT` | settings | não | Definida pelo próprio Render; só lida, nunca definida pelo projeto. | não |

`POSTGRES_*` continuam iguais para desenvolvimento, compose e CI de testes. Em produção, deixam de
ser exigidas (a lista de obrigatórias de `production.py` troca as quatro `POSTGRES_*` por
`DATABASE_URL`).

## Mensagens de erro na inicialização

Nunca repetem o valor (a URL tem a senha).

| Situação | Mensagem (`ImproperlyConfigured`) |
| --- | --- |
| produção sem `DATABASE_URL` | `Variáveis de ambiente obrigatórias ausentes: DATABASE_URL` (junto das demais ausentes, como hoje) |
| esquema diferente de `postgres`/`postgresql`, sem host ou sem nome do banco | `DATABASE_URL inválida. Use postgres://usuario:senha@host:porta/banco.` |
| porta não numérica | a mesma mensagem acima |
| produção com `sslmode` ausente ou fraco (`disable`, `allow`, `prefer`) | `DATABASE_URL precisa de sslmode=require, verify-ca ou verify-full em produção.` |

## Cache em produção

| Setting | Desenvolvimento | Testes | Produção |
| --- | --- | --- | --- |
| `CACHES["default"]` | `LocMemCache` (como hoje) | `DummyCache` (como hoje, E-008) | `DatabaseCache`, `LOCATION = "cache_limites"`, `MAX_ENTRIES = 10000`, `CULL_FREQUENCY = 3` |

A tabela `cache_limites` é criada por `createcachetable` no job de deploy; não é migration.

## Produção (Render)

Definidas no painel do serviço. Nenhum valor secreto vai para o Git, para a imagem nem para o log.

| Variável | Valor | Segredo |
| --- | --- | --- |
| `APP_ENV` | `production` | não |
| `DJANGO_SECRET_KEY` | 50+ caracteres aleatórios (`python -c "import secrets; print(secrets.token_urlsafe(50))"`) | **sim** |
| `DJANGO_ALLOWED_HOSTS` | `<serviço>.onrender.com` | não |
| `DATABASE_URL` | conexão direta do Neon | **sim** |
| `CORS_ALLOWED_ORIGINS` | vazio (nenhuma origem até a spec 007) | não |
| `THROTTLE_NUM_PROXIES` | valor medido no primeiro deploy (começa em `1`, R6) | não |
| `THROTTLE_RATE_TOKEN`, `THROTTLE_RATE_ANON`, `THROTTLE_RATE_USER` | padrões da 002 (`5/min`, `60/hour`, `1000/hour`) | não |
| `PORT` | `8000` (porta do gunicorn na imagem) | não |
| `WEB_CONCURRENCY` | `2` (explícito: o Render injeta um valor próprio) | não |

Não definidas no Render: `DJANGO_SETTINGS_MODULE` (a imagem já usa produção), `APP_VERSION` (vem
de `RENDER_GIT_COMMIT`), `RUN_MIGRATIONS_ON_START` (produção não migra ao subir), `DJANGO_DEBUG`.

## `.env.example`

Ganha `DATABASE_URL` (comentada, com exemplo sem senha real e a explicação de que prevalece sobre
as `POSTGRES_*`) e `RUN_MIGRATIONS_ON_START` (comentada, explicando que o compose já define).
