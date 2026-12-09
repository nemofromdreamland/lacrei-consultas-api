# Contrato: configuração e inicialização

Requisitos: FR-001 a FR-006. Decisões: [research.md R2 a R6, R11 e R12](../research.md).

## Variáveis de ambiente

Todas aparecem no `.env.example`, com uma linha de descrição cada. Os valores do exemplo
funcionam localmente sem edição; nenhum deles é segredo real.

| Variável | Descrição | Valor no `.env.example` | Development / test | Production |
| --- | --- | --- | --- | --- |
| `DJANGO_SETTINGS_MODULE` | Módulo de settings | linha **comentada**, só documentando: "definido pelo compose ou pelo manage.py; não defina aqui". Se vier do arquivo `.env`, é ignorada | `config.settings.development` / `config.settings.test` | `config.settings.production` |
| `DJANGO_SECRET_KEY` | Chave de assinatura do Django | texto de exemplo marcado como "troque em produção" | obrigatória | obrigatória |
| `DJANGO_DEBUG` | Liga páginas de depuração (HTML) | `False` | opcional, padrão `False` | ignorada (`False` fixo) |
| `DJANGO_ALLOWED_HOSTS` | Hosts aceitos, separados por vírgula | `localhost,127.0.0.1` | opcional, padrão `localhost,127.0.0.1` | obrigatória |
| `APP_ENV` | Código do ambiente | `development` | opcional, padrão `development` | obrigatória: `staging` ou `production` |
| `APP_VERSION` | Versão do código (o build da imagem define) | não listada como editável; documentada | opcional, padrão `dev` | opcional, padrão `dev` |
| `POSTGRES_DB` | Nome do banco | `lacrei_consultas` | obrigatória | obrigatória |
| `POSTGRES_USER` | Usuário do banco | `lacrei` | obrigatória | obrigatória |
| `POSTGRES_PASSWORD` | Senha do banco | senha local de exemplo | obrigatória | obrigatória |
| `POSTGRES_HOST` | Host do banco | `localhost` (o compose troca para `db`) | obrigatória | obrigatória |
| `POSTGRES_PORT` | Porta do banco | `5432` | opcional, padrão `5432` | opcional, padrão `5432` |
| `DB_WAIT_TIMEOUT` | Segundos de espera pelo banco na inicialização | `60` | opcional, padrão `60` | opcional, padrão `60` |
| `WEB_CONCURRENCY` | Número de workers do gunicorn | `2` | opcional, padrão `2` | opcional, padrão `2` |
| `WEB_HOST_PORT` | Porta publicada da API no computador (só compose) | `8000` | opcional | — |
| `POSTGRES_HOST_PORT` | Porta publicada do banco no computador (só compose) | `5432` | opcional | — |

As mesmas variáveis `POSTGRES_*` configuram o contêiner `postgres` do compose.

## Inicialização do contêiner `web`

```text
entrypoint.sh
  1. python manage.py wait_for_db      # tenta a cada 1 s, até DB_WAIT_TIMEOUT
  2. python manage.py migrate --noinput
  3. exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --timeout 30
```

O número de workers vem de `WEB_CONCURRENCY`, que o gunicorn lê sozinho do ambiente; por isso o
`CMD` não passa `--workers` e fica em forma exec, sem `sh -c`. A imagem define
`ENV WEB_CONCURRENCY=2`, para que o padrão seja 2 mesmo sem a variável.

| Situação | Comportamento | Código de saída |
| --- | --- | --- |
| Banco responde dentro do prazo | segue para migrate e gunicorn | — |
| Banco não responde em `DB_WAIT_TIMEOUT` s | mensagem "O banco de dados não respondeu em 60 s." (com o valor configurado) | 1 |
| Production sem variável obrigatória (ou com ela vazia) | `ImproperlyConfigured: Variáveis de ambiente obrigatórias ausentes: DJANGO_SECRET_KEY, POSTGRES_HOST` (só nomes, em ordem alfabética, nunca valores) | ≠ 0 |
| `APP_ENV` com valor fora da lista | mensagem com os valores aceitos | ≠ 0 |

## Comandos locais

`manage.py` escolhe o módulo de settings **antes** de ler o `.env`, olhando só o ambiente real:
usa `DJANGO_SETTINGS_MODULE` se estiver definido no ambiente; senão, `config.settings.test` no
subcomando `test` e `config.settings.development` nos demais. Depois lê o arquivo `.env` da raiz,
se existir, sem sobrescrever variáveis já definidas no ambiente e ignorando
`DJANGO_SETTINGS_MODULE` vinda do arquivo (assim um `.env` copiado de outro lugar não faz
`manage.py test` rodar com as settings erradas).
