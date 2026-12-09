# API de Consultas · Lacrei Saúde

API REST (Django 5.2 + Django REST Framework) para gerenciar profissionais de saúde e consultas.
Desafio técnico da Lacrei Saúde.

## O que esta versão entrega

Esta é a **fundação** do serviço (spec `001-fundacao`). Ainda não há profissionais, consultas nem
login; isso chega nas próximas specs (ver [docs/ROADMAP.md](docs/ROADMAP.md)). Hoje o serviço já
tem:

- subida completa (banco PostgreSQL 17 + API) com **um comando**;
- `GET /api/v1/health/`, público, que informa se a API e o banco estão respondendo;
- **toda** resposta em JSON, inclusive erros fora do DRF (rota inexistente, método não permitido,
  host inválido, falha interna), sempre no mesmo formato de erro;
- identificador de requisição `X-Request-ID` em toda resposta, no corpo dos erros e nos logs;
- verificação automática (GitHub Actions) de lint, formatação, testes com cobertura e build da
  imagem em todo push e pull request.

## Pré-requisitos

- Git e Docker com `docker compose` v2.
- Só para rodar testes e lint fora do contêiner: Python 3.13 e Poetry 2.
- Portas 8000 (API) e 5432 (banco) livres no computador. Se estiverem ocupadas, mude
  `WEB_HOST_PORT` e `POSTGRES_HOST_PORT` no `.env`.

## Subir o serviço

Um passo e um comando:

```bash
cp .env.example .env
docker compose up --build
```

Medido num clone limpo: 43 s do comando até o health responder 200, com as imagens base do
Python e do PostgreSQL já baixadas; na primeira vez, some o download delas (algumas centenas de MB). A aplicação espera o banco responder (nova tentativa a cada
1 s, por até 60 s), aplica as migrations e sobe o gunicorn em `http://localhost:8000`.

Os valores do `.env.example` funcionam localmente sem edição. O `.env` nunca vai para o Git nem
para a imagem Docker.

## Variáveis de ambiente

Cada variável está descrita no [.env.example](.env.example).

| Variável | Para quê | Padrão | Obrigatória em produção |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | Chave de assinatura do Django | — | sim |
| `DJANGO_DEBUG` | Páginas de depuração em HTML (deixe `False`) | `False` | ignorada (`False` fixo) |
| `DJANGO_ALLOWED_HOSTS` | Hosts aceitos, separados por vírgula | `localhost,127.0.0.1` | sim |
| `APP_ENV` | Código do ambiente: `development`, `staging` ou `production` | `development` | sim (`staging` ou `production`) |
| `APP_VERSION` | Versão exibida no health; definida no build da imagem | `dev` | não |
| `POSTGRES_DB` | Nome do banco | — | sim |
| `POSTGRES_USER` | Usuário do banco | — | sim |
| `POSTGRES_PASSWORD` | Senha do banco | — | sim |
| `POSTGRES_HOST` | Host do banco (o compose usa `db`) | — | sim |
| `POSTGRES_PORT` | Porta do banco | `5432` | não |
| `DB_WAIT_TIMEOUT` | Segundos de espera pelo banco na inicialização | `60` | não |
| `WEB_CONCURRENCY` | Número de workers do gunicorn | `2` | não |
| `WEB_HOST_PORT` | Porta da API publicada no computador (só compose) | `8000` | — |
| `POSTGRES_HOST_PORT` | Porta do banco publicada no computador (só compose) | `5432` | — |

Com as settings de produção (`config.settings.production`), faltar qualquer variável obrigatória
(ou deixá-la vazia) impede a inicialização, com uma mensagem que lista só os nomes, por exemplo:
`Variáveis de ambiente obrigatórias ausentes: DJANGO_ALLOWED_HOSTS, DJANGO_SECRET_KEY`. A imagem
Docker usa as settings de produção por padrão; o `docker-compose.yml` troca para development.

## Conferir a saúde

```bash
curl -i http://localhost:8000/api/v1/health/
```

Resposta esperada (`200`, em menos de 1 s):

```json
{"status": "ok", "database": "ok", "environment": "development", "version": "dev"}
```

Com o banco fora do ar, a resposta é `503` com o mesmo formato, em no máximo 4 s:

```bash
docker compose stop db
curl -i http://localhost:8000/api/v1/health/
# {"status": "unavailable", "database": "unavailable", "environment": "development", "version": "dev"}
docker compose start db
```

Só `GET` é aceito; qualquer outro método responde `405`.

## Erros e `X-Request-ID`

Todo erro vem no mesmo formato, em JSON, sem stack trace, SQL ou caminhos de arquivo:

```bash
curl -i -H "X-Request-ID: avaliacao-001" http://localhost:8000/api/v1/nao-existe/
```

```json
{
  "error": {
    "code": "not_found",
    "message": "Recurso não encontrado.",
    "details": null,
    "request_id": "avaliacao-001"
  }
}
```

- `code` é um código fixo em inglês (`not_found`, `method_not_allowed`, `bad_request`,
  `internal_error` etc.); `message` é o texto para pessoas, em português.
- O `X-Request-ID` enviado é reaproveitado se tiver de 1 a 128 caracteres entre letras, números,
  `.`, `_` e `-`. Ausente ou inválido, a API gera um UUID4. O valor final volta no cabeçalho
  `X-Request-ID`, em `error.request_id` e em todo log da requisição (`request_id=...`), o que
  liga uma reclamação ao registro exato no log.

## Testes, cobertura e lint

```bash
docker compose up -d db
poetry install
poetry run coverage run manage.py test && poetry run coverage report
poetry run ruff check .
poetry run ruff format --check .
```

Os testes rodam sempre contra PostgreSQL (nunca SQLite). O `manage.py` usa as settings de teste
automaticamente no subcomando `test`. A cobertura mínima é 70% (o relatório reprova abaixo
disso); a fundação está em 98%.

## O que a CI verifica

O workflow [.github/workflows/ci.yml](.github/workflows/ci.yml) roda em todo push e pull request,
com três jobs independentes que precisam passar:

| Job | O que faz | Reprova quando |
| --- | --- | --- |
| `lint` | `ruff check` e `ruff format --check` | erro de lint ou arquivo fora do formato |
| `test` | testes com cobertura contra PostgreSQL 17 | teste falhando ou cobertura abaixo de 70% |
| `build` | `docker build` da imagem, sem publicar | Dockerfile quebrado |

## Documentação

- [docs/ROADMAP.md](docs/ROADMAP.md): ordem das specs e status.
- [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md): índice das decisões, erros encontrados,
  melhorias e dependências.
- [docs/adr/](docs/adr/): uma decisão técnica por arquivo, com o que abrimos mão.
- [specs/001-fundacao/](specs/001-fundacao/): especificação, plano e contratos desta versão.
