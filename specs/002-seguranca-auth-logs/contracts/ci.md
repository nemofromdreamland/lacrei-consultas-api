# Contrato: mudança na CI

Requisitos: FR-025, SC-006. Decisão: [research.md R11](../research.md).
Base: [contrato da 001](../../001-fundacao/contracts/ci.md), que continua valendo.

Job `lint` ganha, depois de "Ruff (formatação)":

| Passo | Comando | Reprova quando |
| --- | --- | --- |
| Gerar `DJANGO_SECRET_KEY` descartável | igual ao do job `test` (`secrets.token_urlsafe(50)`, mascarada) | — |
| Checagem de segurança de produção | `poetry run python manage.py check --deploy --fail-level WARNING` | qualquer alerta ou erro |

Variáveis do passo: `DJANGO_SETTINGS_MODULE=config.settings.production`, `APP_ENV=production`,
`DJANGO_ALLOWED_HOSTS=api.exemplo.org` e `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
`POSTGRES_HOST` com valores fictícios (a checagem não conecta ao banco). Sem
`--fail-level WARNING`, o comando sai com 0 mesmo com alertas.

Prova de reprovação (SC-006), feita localmente na implementação: comentar `SECURE_SSL_REDIRECT`
em `production.py` e rodar o mesmo comando com as mesmas variáveis → código de saída 1 com
`security.W008`; desfazer antes do commit. Como o passo da CI roda exatamente esse comando, a
mesma alteração reprova o job `lint`. Não é preciso abrir um PR descartável.
