# Contrato: configuração nova e produção

Requisitos: FR-010, FR-013, FR-024 a FR-028. Decisões: [research.md R7, R8 e R11](../research.md).
Base: [contrato da 001](../../001-fundacao/contracts/configuracao.md), que continua valendo.

## Variáveis novas

Todas entram no `.env.example` com uma linha de descrição; os valores do exemplo funcionam
localmente sem edição.

| Variável | Descrição | `.env.example` | Padrão | Validação na inicialização |
| --- | --- | --- | --- | --- |
| `CORS_ALLOWED_ORIGINS` | Origens de navegador autorizadas, separadas por vírgula | `http://localhost:3000` | vazio (nenhuma) | [cors.md](cors.md) |
| `JWT_ACCESS_TOKEN_MINUTES` | Validade do token de acesso, em minutos | `15` | `15` | inteiro > 0 |
| `JWT_REFRESH_TOKEN_HOURS` | Validade do token de renovação, em horas | `24` | `24` | inteiro > 0 |
| `THROTTLE_RATE_TOKEN` | Limite de pedidos de token por IP | `5/min` | `5/min` | `<número>/<unidade>` ([limites.md](limites.md)) |
| `THROTTLE_RATE_ANON` | Limite de requisições anônimas por IP | `60/hour` | `60/hour` | idem |
| `THROTTLE_RATE_USER` | Limite de requisições autenticadas por conta | `1000/hour` | `1000/hour` | idem |
| `THROTTLE_NUM_PROXIES` | Quantos proxies confiáveis ficam na frente do serviço (para achar o IP real) | `0` | `0` | inteiro ≥ 0 |
| `DJANGO_SECURE_HSTS_SECONDS` | Duração do HSTS, em segundos (só produção) | linha comentada, documentando | `31536000` | inteiro > 0 |

Valor inválido: o serviço se recusa a iniciar com `ImproperlyConfigured` dizendo o nome da
variável e a regra, sem exibir valores de outras variáveis.

## Produção (`config.settings.production`, `staging` e `production`)

| Configuração | Valor |
| --- | --- |
| `SECURE_SSL_REDIRECT` | `True` (301 para `https://` no mesmo caminho, sem corpo: [erros.md](erros.md#respostas-sem-corpo)) |
| `SECURE_REDIRECT_EXEMPT` | `[r"^api/v1/health/$"]` |
| `SECURE_PROXY_SSL_HEADER` | `("HTTP_X_FORWARDED_PROTO", "https")` |
| `SECURE_HSTS_SECONDS` | `DJANGO_SECURE_HSTS_SECONDS` (31536000) |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` / `SECURE_HSTS_PRELOAD` | `True` / `True` |
| `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE` | `True` / `True` |

Em todos os ambientes (`base.py`): `CsrfViewMiddleware`, `XFrameOptionsMiddleware`
(`X-Frame-Options: DENY`) e `CSRF_FAILURE_VIEW` no envelope. Em development e test, nenhuma das
opções de HTTPS acima está ligada.

## Ordem dos middlewares

```text
1. apps.core.middleware.RequestIdMiddleware
2. apps.core.middleware.AccessLogMiddleware
3. django.middleware.security.SecurityMiddleware      # redirecionamento HTTPS e HSTS
4. corsheaders.middleware.CorsMiddleware              # antes do CommonMiddleware
5. django.middleware.common.CommonMiddleware
6. django.middleware.csrf.CsrfViewMiddleware
7. django.middleware.clickjacking.XFrameOptionsMiddleware
```

## Checagem de segurança de implantação

```bash
DJANGO_SETTINGS_MODULE=config.settings.production APP_ENV=production \
DJANGO_ALLOWED_HOSTS=api.exemplo.org DJANGO_SECRET_KEY="<50+ caracteres aleatórios>" \
POSTGRES_DB=x POSTGRES_USER=x POSTGRES_PASSWORD=x POSTGRES_HOST=x \
poetry run python manage.py check --deploy --fail-level WARNING
```

Esperado: `System check identified no issues (0 silenced).` e código de saída 0. Nenhum alerta
em `SILENCED_SYSTEM_CHECKS`.
