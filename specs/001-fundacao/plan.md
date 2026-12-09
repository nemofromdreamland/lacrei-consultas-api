# Implementation Plan: Fundação do serviço de consultas

**Branch**: `001-fundacao` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-fundacao/spec.md`

## Summary

Criar o esqueleto do serviço: projeto Django 5.2 + DRF com settings divididas por ambiente,
PostgreSQL 17 em contêiner, um comando único (`docker compose up --build`) que sobe banco e
aplicação, com a aplicação esperando o banco por até 60 s. A app `apps/core` entrega o endpoint
público `GET /api/v1/health/` (quatro chaves, 200/503, limite de 3 s), o envelope de erro único
para erros do DRF e do Django (400, 403, 404, 405, 500), o identificador da requisição
(`X-Request-ID`, UUID4 quando ausente ou inválido) propagado para cabeçalho, corpo de erro e logs.
A CI no GitHub Actions roda Ruff, testes com cobertura mínima de 70% contra PostgreSQL e
`docker build` sem publicar. Nenhum modelo de domínio é criado. Detalhes e alternativas em
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 5.2 LTS, Django REST Framework 3.18, psycopg 3 (binário),
gunicorn (lista completa com versões em [Dependências](#dependências))

**Storage**: PostgreSQL 17 (contêiner `postgres:17-alpine` localmente e na CI). Nenhuma tabela
própria nesta spec; só as migrations de `auth` e `contenttypes`.

**Testing**: `django.test` + `rest_framework.test.APITestCase`, `coverage` com `fail_under = 70`,
sempre contra PostgreSQL

**Target Platform**: contêiner Linux (`python:3.13-slim`), orquestrado localmente por
`docker compose`; deploy em nuvem fica para a spec 005

**Project Type**: web service (API REST)

**Performance Goals**: health em menos de 1 s com banco disponível e no máximo 4 s com banco
indisponível (SC-002); serviço respondendo em menos de 5 min a partir de clone limpo (SC-001)

**Constraints**: toda resposta em JSON, inclusive fora do DRF; nenhum stack trace, SQL ou caminho
em respostas; nenhum segredo versionado; nenhum SQL escrito no código (sem `cursor()`); espera
pelo banco de 60 s com nova tentativa a cada 1 s; verificação do banco no health limitada a 3 s

**Scale/Scope**: 1 endpoint público, 4 handlers de erro, 1 middleware, 1 comando de
gerenciamento, 1 workflow de CI. Sem usuários nem dados de domínio.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Ruff com E, F, I, B, UP, S, DJ, SIM em `pyproject.toml`; CI falha em `ruff check` e `ruff format --check`; type hints nas funções públicas de `health.py`, `request_id.py`, `exceptions.py` e `config/env.py`; uma exceção por arquivo prevista: F403/F405 em `config/settings/*.py`, com comentário (settings em camadas). |
| **P2 Testes** | ✅ (com N/A registrado) | `APITestCase` para health, erros, request id, `wait_for_db` e leitura de ambiente; PostgreSQL local e na CI; `fail_under = 70`. No health, 400 e 409 são N/A (sem entrada e sem regra de negócio) e o caso 401 vira "sem credenciais responde 200", porque o endpoint é público por P3 — decisão da pessoa responsável em 2026-12-08 ([research.md R17](research.md#r17-testes-da-fundação-p2)). |
| **P3 Segurança** | ✅ | Só ORM/API do Django; o health usa `ensure_connection()`/`is_usable()`, sem `cursor()`. `AllowAny` apenas no health. Permissão padrão `IsAuthenticated`. Segredos só por variável de ambiente, `.env` fora do Git e da imagem, `.env.example` documentando cada variável. Logs sem corpo, tokens ou dados pessoais; `X-Request-ID` inválido é descartado. Sem entrada de texto nesta spec, então `SanitizedCharField` ainda não é necessário (entra na 002). CORS não é configurado (nenhuma origem é aceita; entra na 002). |
| **P4 JSON padronizado** | ✅ (constituição 1.1.0) | Envelope em todos os erros do DRF e do Django (400, 403, 404, 405, 500), sem stack trace, SQL ou caminhos; `DEBUG` desligado por padrão e `APPEND_SLASH = False` para nunca sair HTML. O 503 do health com o corpo de saúde é a exceção única ao envelope prevista em P4 desde a emenda 1.1.0 (ver [Pré-requisito](#pré-requisito-antes-do-speckit-implement)). |
| **P5 Linguagem inclusiva** | ✅ | Mensagens de erro em português com linguagem neutra, numa tabela única revisável; nenhum dado pessoal coletado. |
| **P6 Commits** | ✅ | Branch `001-fundacao`; um commit por tarefa; arquivos compartilhados em commits separados; PR para `main` com CI verde. |
| **P7 Documentação viva** | ✅ (schema OpenAPI ainda não vigente) | README criado nesta spec (FR-007); ADRs listados abaixo, escritos no fim da spec; `DECISOES_E_ERROS.md` atualizado. **Schema OpenAPI**: pela seção Vigência da constituição 1.1.0, a regra vale a partir da spec 005, que DEVE documentar também o health e as respostas de erro desta spec; até lá o contrato do health e do envelope vive em [contracts/](contracts/). |
| **P8 Simplicidade** | ✅ | Só quatro dependências de produção; leitor de `.env`, espera pelo banco, request id e envelope feitos com recursos nativos; nenhum app Django sem uso (`admin`, `sessions`, `staticfiles` ficam fora). Cada dependência entra em `docs/DECISOES_E_ERROS.md`. |
| **Restrições de Produção** | ✅ (`check --deploy` ainda não vigente) | `DEBUG = False` fixo e `ALLOWED_HOSTS` obrigatório em `production.py`. `check --deploy` sem alertas: pela seção Vigência da constituição 1.1.0, vale a partir da spec 002, que põe a checagem na CI antes de existir ambiente de produção (spec 005); coerente com as Clarifications da spec. |
| **Fluxo de Desenvolvimento** | ✅ | specify → clarify → plan concluídos; seguem tasks → analyze → implement. |

**Resultado do gate**: aprovado para a Fase 0 e a Fase 1. A pendência de P4 foi resolvida pela
emenda 1.1.0; o `/speckit-implement` depende só de o `/speckit-analyze` não ter achados CRITICAL.

### Pré-requisito antes do `/speckit-implement`

**Feito**: emenda **1.1.0** da constituição, em 2026-12-08, a pedido explícito da pessoa
responsável (commit `docs(constituicao): emenda 1.1.0 ...` na branch `001-fundacao`):

- **503** incluído na lista de status semânticos de P4;
- P4 diz que o endpoint de saúde, quando o banco está indisponível, responde 503 com o próprio
  corpo de saúde (`status`, `database`, `environment`, `version`) em vez do envelope de erro,
  única exceção ao envelope;
- nova seção **Vigência**: `check --deploy` sem alertas vale a partir da spec 002 e o schema
  OpenAPI de P7 a partir da spec 005.

Registro em `docs/DECISOES_E_ERROS.md`, seção "Emendas da constituição". O gate T001 do
[tasks.md](tasks.md) confere que a emenda está na branch antes de qualquer código.

### Reavaliação após a Fase 1

Depois de escrever [data-model.md](data-model.md), [contracts/](contracts/) e
[quickstart.md](quickstart.md), nenhum novo conflito apareceu. Os contratos mantêm as decisões da
tabela acima; a pendência de P4 foi resolvida pela emenda 1.1.0.

## Dependências

Versões verificadas no PyPI em 2026-12-08. Faixas com `~` (aceitam só correções do mesmo
minor); o Ruff é fixado exatamente porque versões novas mudam a formatação. Toda dependência fora
desta lista exige confirmação antes de entrar.

| Pacote | Versão | Grupo | Justificativa |
| --- | --- | --- | --- |
| `django` | `~5.2.20` | main | Framework exigido pelo desafio; 5.2 é LTS. |
| `djangorestframework` | `~3.18.3` | main | Exigido pelo desafio; views, handler de exceções e renderização JSON. |
| `psycopg[binary]` | `~3.3.10` | main | Driver PostgreSQL recomendado pelo Django 5.2; o pacote binário evita compilar a libpq na imagem. |
| `gunicorn` | `~27.0.1` | main | Servidor WSGI para o contêiner; `runserver` não serve para produção ([R12](research.md#r12-servidor-de-aplicação-e-imagem-adr)). |
| `ruff` | `0.17.6` | dev | Lint e formatação (P1). |
| `coverage` | `~7.18.0` | dev | Cobertura com `fail_under = 70` (P2). |

Fora da lista, de propósito: `drf-spectacular` (spec 005), `python-dotenv`/`django-environ`
([R4](research.md#r4-configuração-por-variáveis-de-ambiente-sem-dependência-nova-adr)),
`django-cors-headers` (spec 002), `djangorestframework-simplejwt` (spec 002),
`django-health-check` ([R7](research.md#r7-endpoint-de-saúde)). Ferramentas fora do Python:
Poetry 2.0.1 (fixado no Dockerfile e na CI), imagens `python:3.13-slim` e `postgres:17-alpine`.

## Arquivos compartilhados que esta spec cria ou edita

Só estes ficam autorizados sem confirmação (AGENTS.md). Cada um vai em commit separado e é citado
no handoff.

| Arquivo | Ação | Conteúdo |
| --- | --- | --- |
| `pyproject.toml` | criar | Projeto Poetry (`package-mode = false`, Python `>=3.13,<3.14`), dependências acima, configuração do Ruff e do coverage. |
| `poetry.lock` | criar | Gerado por `poetry add`/`poetry lock`, nunca editado à mão. |
| `config/__init__.py` | criar | Vazio. |
| `config/env.py` | criar | Leitor de `.env` e helpers de variável de ambiente ([R4](research.md#r4-configuração-por-variáveis-de-ambiente-sem-dependência-nova-adr)). |
| `config/settings/__init__.py` | criar | Vazio. |
| `config/settings/base.py` | criar | Configuração comum: apps, middlewares, DRF, banco, logging, idioma e fuso; `APP_ENV` com padrão `development` e validação da lista. |
| `config/settings/development.py` | criar | `DEBUG` por variável (padrão `False`), hosts locais padrão. |
| `config/settings/test.py` | criar | Ajustes de teste (hasher de senha rápido, logging silencioso), mesmo PostgreSQL. |
| `config/settings/production.py` | criar | `DEBUG = False`, `require_env` das variáveis obrigatórias, `APP_ENV` em `staging`/`production`. |
| `config/urls.py` | criar | `api/v1/` → `apps.core.urls`; `handler400/403/404/500`. |
| `config/wsgi.py` | criar | Entrada WSGI do gunicorn (padrão `config.settings.production`). |
| `Dockerfile` | criar | Dois estágios, `python:3.13-slim`, usuário sem privilégios, `ARG APP_VERSION=dev`. |
| `.dockerignore` | criar | Exclui `.env`, `.git`, `specs/`, `docs/`, caches. |
| `docker/entrypoint.sh` | criar | `wait_for_db` → `migrate --noinput` → `exec "$@"`. |
| `docker-compose.yml` | criar | Serviços `db` (PostgreSQL 17 com healthcheck e volume nomeado) e `web`. |
| `.env.example` | criar | Todas as variáveis com descrição e valores que funcionam localmente ([contracts/configuracao.md](contracts/configuracao.md)). |
| `.github/workflows/ci.yml` | criar | Jobs `lint`, `test` e `build` ([contracts/ci.md](contracts/ci.md)). |

Não está previsto: `docker-compose.override.yml`, `config/asgi.py` (não há servidor ASGI; P8),
`.github/workflows/deploy.yml` (spec 005), mudanças em `.gitignore` (já ignora `.env`,
`.coverage` e `htmlcov/`).

Outros arquivos (não compartilhados): `manage.py`, `apps/__init__.py`, `apps/core/**`,
`README.md`, ADRs em `docs/adr/`, `docs/DECISOES_E_ERROS.md` e `docs/ROADMAP.md`.

## Project Structure

### Documentation (this feature)

```text
specs/001-fundacao/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # Fase 0: decisões e alternativas
├── data-model.md        # Fase 1: estruturas (nada persistido)
├── quickstart.md        # Fase 1: roteiro de validação ponta a ponta
├── contracts/
│   ├── health.md        # GET /api/v1/health/
│   ├── erros.md         # envelope de erro, códigos e mensagens
│   ├── request-id.md    # cabeçalho X-Request-ID
│   ├── configuracao.md  # variáveis de ambiente e comportamento na inicialização
│   └── ci.md            # etapas e critérios de reprovação da CI
├── checklists/
└── tasks.md             # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

```text
manage.py                      # padrão development; troca para test no subcomando test; lê .env
config/
├── __init__.py
├── env.py
├── urls.py
├── wsgi.py
└── settings/
    ├── __init__.py
    ├── base.py
    ├── development.py
    ├── test.py
    └── production.py
apps/
├── __init__.py
└── core/
    ├── __init__.py
    ├── apps.py
    ├── exceptions.py          # envelope, tabela de mensagens, handler do DRF, handlers 400/403/404/500
    ├── health.py              # banco_disponivel() -> bool
    ├── logging.py             # RequestIdFilter
    ├── middleware.py          # RequestIdMiddleware
    ├── request_id.py          # ContextVar, validação e geração (UUID4)
    ├── urls.py                # health/
    ├── views.py               # HealthView
    ├── management/
    │   ├── __init__.py
    │   └── commands/
    │       ├── __init__.py
    │       └── wait_for_db.py
    └── tests/
        ├── __init__.py
        ├── urls_falha.py      # URLconf só de teste para provocar 500
        ├── utils.py           # mixin com assertEnvelope (T015)
        ├── test_health.py
        ├── test_erros.py
        ├── test_request_id.py
        ├── test_wait_for_db.py
        └── test_configuracao.py
docker/
└── entrypoint.sh
Dockerfile
.dockerignore
docker-compose.yml
.env.example
pyproject.toml
poetry.lock
.github/workflows/ci.yml
README.md
```

**Structure Decision**: projeto Django único na raiz, com `config/` para configuração e
`apps/<nome>/` para as apps, como manda o AGENTS.md. Nesta spec só existe `apps/core`; as apps
de domínio chegam nas specs 003 a 006. Testes dentro de cada app, em `apps/<app>/tests/`.

## Ordem sugerida de implementação

Para o `/speckit-tasks` (cada etapa termina com lint, testes e commit):

1. `pyproject.toml`/`poetry.lock` (commit de arquivo compartilhado).
2. `manage.py`, `config/env.py` e settings (commit de arquivo compartilhado) + testes de
   configuração.
3. `docker-compose.yml` com o serviço `db`, para os testes locais (commit compartilhado).
4. Request id (US3): `request_id.py`, middleware, filtro de log + testes.
5. Envelope de erro (US3): `exceptions.py`, handlers em `config/urls.py` + testes de 404, 405,
   500 e 400.
6. Health (US2): `health.py`, view, URL + testes.
7. Espera pelo banco (US1): comando `wait_for_db` + testes; `docker/entrypoint.sh`,
   `Dockerfile`, `.dockerignore`, serviço `web` no compose, `.env.example` (commits
   compartilhados).
8. CI (US4): `.github/workflows/ci.yml`.
9. README, ADRs, `DECISOES_E_ERROS.md`, `ROADMAP.md` e validação pelo
   [quickstart.md](quickstart.md).

## ADRs que a spec vai gerar

Escritos no fim da spec, em `docs/adr/`, com linha no índice de `docs/DECISOES_E_ERROS.md`. A
numeração final segue a ordem de criação.

| Nº previsto | Título | Base |
| --- | --- | --- |
| 0001 | Settings divididas por ambiente e `DEBUG` desligado por padrão | [R2](research.md#r2-divisão-de-settings-e-seleção-do-módulo-adr), [R3](research.md#r3-debug-desligado-por-padrão-em-todos-os-ambientes-adr) |
| 0002 | Configuração por variáveis de ambiente com leitor próprio de `.env` | [R4](research.md#r4-configuração-por-variáveis-de-ambiente-sem-dependência-nova-adr), [R5](research.md#r5-variáveis-obrigatórias-em-produção-fr-005-fr-006) |
| 0003 | Códigos de ambiente (`APP_ENV`) e versão definida no build | [R6](research.md#r6-códigos-de-environment-e-version-adr) |
| 0004 | Envelope de erro único para DRF e Django | [R8](research.md#r8-envelope-de-erro-e-handlers-adr) |
| 0005 | Identificador da requisição com `X-Request-ID` e UUID4 | [R9](research.md#r9-identificador-da-requisição-adr) |
| 0006 | Health check sem SQL próprio e 503 com corpo de saúde | [R7](research.md#r7-endpoint-de-saúde) |
| 0007 | Espera pelo banco com comando próprio e migrations no entrypoint | [R11](research.md#r11-espera-pelo-banco-adr) |
| 0008 | Gunicorn e imagem em dois estágios no contêiner | [R12](research.md#r12-servidor-de-aplicação-e-imagem-adr) |
| 0009 | PostgreSQL 17 em todos os ambientes, inclusive testes e CI | [R1](research.md#r1-versões-da-stack), [R13](research.md#r13-banco-nos-testes-e-ci-adr) |

Dependências novas (tabela acima) entram na seção "Dependências adicionadas" de
`docs/DECISOES_E_ERROS.md`.

## Complexity Tracking

Nenhuma violação a justificar. As duas pendências do Constitution Check foram resolvidas pela
emenda 1.1.0 da constituição: P4 passou a prever o 503 do health com corpo de saúde, e a seção
Vigência fixa o schema OpenAPI de P7 a partir da spec 005 e o `check --deploy` a partir da 002.
