# Implementation Plan: Entrega contínua, deploy e documentação da API

**Branch**: `005-cicd-docs` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/005-cicd-docs/spec.md`

## Summary

Publicar a API no Render (plano gratuito, imagem do `Dockerfile`) com banco PostgreSQL 17 no Neon,
publicar cada merge na `main` pela CI e documentar a API com OpenAPI gerado do código.

- **Deploy pela CI** ([R2](research.md#r2-gatilho-do-deploy-commit-exato-e-espera-do-fim-adr),
  [R3](research.md#r3-migrations-tabela-de-cache-e-collation-antes-do-tráfego-m-005-m-010-adr)):
  job `deploy` só em push na `main`, depois de lint, testes e build verdes. Ele aplica as
  migrations no Neon, cria a tabela de cache, confere a collation `pt-BR-x-icu` e chama o gancho do
  Render com `ref=<sha>`. Depois espera o health público mostrar o mesmo `sha`, por até 12 min.
  Deploy automático do Render desligado. A imagem deixa de migrar ao subir; o compose continua
  migrando.
- **Banco** ([R5](research.md#r5-conexão-com-o-banco-database_url-com-leitor-próprio-e-tls-obrigatório-adr)):
  `DATABASE_URL` lida por código próprio em `config/env.py`, obrigatória em produção e com
  `sslmode` mínimo `require`. As `POSTGRES_*` continuam valendo no compose e na CI de testes.
  Conexão direta, sem pooler.
- **Limites de requisição** ([R6](research.md#r6-limites-de-requisição-com-cache-em-banco-e-throttle_num_proxies-medido-m-007-adr)):
  cache em banco nativo do Django em produção, e `THROTTLE_NUM_PROXIES` medido no primeiro deploy
  com um teste de cabeçalho forjado.
- **Health** ([R7](research.md#r7-health-no-render-exceção-do-https-mantida-e-503-medido-m-008-adr-0006-adr),
  [R8](research.md#r8-version-do-health-com-o-commit-publicado-fr-010-adr-altera-o-adr-0003)):
  exceção do redirecionamento HTTPS mantida (M-008), e `version` com o `RENDER_GIT_COMMIT` quando
  não há `APP_VERSION`.
- **Documentação** ([R10](research.md#r10-schema-openapi-com-drf-spectacular-p7-m-004-m-009-m-011-m-016-adr),
  [R11](research.md#r11-arquivos-da-swagger-ui-cdn-com-versão-fixa-adr)): drf-spectacular,
  `GET /api/v1/schema/` (JSON) e `GET /api/v1/docs/` (Swagger UI de CDN com versão fixa), ambas
  públicas. `AutoSchema` própria acrescenta o envelope de erro a cada operação. Os 409, o 400 de
  parâmetro repetido e o 503 do health são descritos à mão. A CI reprova aviso do gerador, e um
  teste reprova rota sem documentação.
- **Rollback e README** ([R12](research.md#r12-rollback-fr-030-fr-031)): `docs/ROLLBACK.md` com
  rollback pelo painel do Render (só os 2 deploys anteriores no gratuito), restauração do Neon
  (janela de 6 h), regra de migration compatível e `git revert`. O ensaio é medido.

Uma dependência nova: `drf-spectacular`. Detalhes, fontes e alternativas em
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 5.2 LTS, DRF 3.18, psycopg 3, gunicorn, simplejwt 5.5 e
django-cors-headers 4.9 (specs 001 e 002). **Nova**: drf-spectacular ~0.30.0
([Dependências](#dependências)).

**Storage**: PostgreSQL 17. Local e CI: `postgres:17-alpine`. Produção: Neon Free, PostgreSQL 17
escolhido na criação. Nenhuma migration nova. Em produção, a tabela `cache_limites` é criada por
`createcachetable` ([data-model.md](data-model.md)).

**Testing**: `APITestCase` contra PostgreSQL, `coverage` com `fail_under = 70`. Testes novos de
schema (cobertura de rotas, 401, envelope), configuração (`DATABASE_URL`, `sslmode`, versão, cache
de produção), entrypoint (migra só com a variável) e do comando `conferir_banco`. A validação em
produção segue o [quickstart.md](quickstart.md), parte C.

**Target Platform**: contêiner Linux (`python:3.13-slim`) com gunicorn no Render Free, 1 instância,
porta 8000 (`PORT=8000` no Render); CI no GitHub Actions.

**Project Type**: web service (API REST)

**Performance Goals**: SC-002 (merge → produção ≤ 15 min, com a CI incluída); SC-004 (health ≤ 1 s
em 9 de 10 chamadas com o serviço ativo; 503 ≤ 4 s); SC-003 (rollback ≤ 10 min).

**Constraints**: plano gratuito do Render sem pre-deploy, shell nem tarefa avulsa, suspensão depois
de 15 min sem tráfego e cerca de 1 min para acordar
([R1](research.md#r1-o-que-o-plano-gratuito-do-render-permite-confere-o-clarify)). Neon gratuito
suspende o banco depois de 5 min sem uso, com histórico de restauração de 6 h. Nenhum segredo no
Git, na imagem ou no log. Só ORM: a conferência da collation usa `Collate`, sem SQL próprio.
Nenhuma rota, regra ou resposta das specs 001 a 004 muda.

**Scale/Scope**: 2 rotas novas (documentação), 1 job de CI novo, 1 comando de gerenciamento novo,
1 módulo de schema, `@extend_schema` em 5 views, 1 leitor de variável novo, 3 documentos
(`ROLLBACK.md`, README, ADRs), 0 modelos, 0 migrations.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Ruff sem exceção nova; type hints em `env_database_url`, no comando `conferir_banco` e em `apps/core/schema.py`. |
| **P2 Testes** | ✅ | Rotas novas com `APITestCase`: 200 sem token, 405, e 401 ausente mesmo com token inválido (rotas públicas: não há 404 de recurso nem 409). Testes de schema, configuração, entrypoint e comando. PostgreSQL. Os 437 testes continuam. |
| **P3 Segurança** | ✅ | Únicas rotas públicas novas: documentação da API, exceção prevista em P3. Nenhum `AllowAny` fora disso: as views do drf-spectacular usam `SERVE_PERMISSIONS` (`AllowAny`), o mesmo caso. Segredos (`DATABASE_URL`, gancho, chave) só no Render e no ambiente `producao` do GitHub, nunca em log, com mensagens de erro que não repetem a URL. TLS obrigatório até o banco. CORS sem origem nova. Sem SQL próprio: `conferir_banco` usa `Collate` do ORM. A tabela de cache guarda IP, que expira com a janela e não vai para log. |
| **P4 JSON padronizado** | ✅ (interpretação confirmada pela pessoa responsável em 2026-12-10) | O schema sai em JSON. Erros das rotas novas (405, 404, 429) usam o envelope. **A página `/api/v1/docs/` é HTML**: é uma página para pessoas, prevista na spec (FR-020) e listada como rota pública na P3 ("documentação da API"). A P4 vale para as respostas de recurso e de erro da API, não para a página que a documenta. Sem emenda na constituição. A interpretação fica registrada no ADR 0032 e no FR-020. Só a resposta 200 da página é HTML; qualquer erro nessa rota sai no envelope JSON. |
| **P5 Linguagem e dados mínimos** | ✅ | Descrições do schema em pt-BR com linguagem neutra; exemplos fictícios. Nenhum dado novo coletado. |
| **P6 Commits** | ✅ | Branch `005-cicd-docs`; um commit por tarefa; `pyproject.toml`/`poetry.lock`, `config/**`, `docker*`, `Dockerfile` e `.github/workflows/**` em commits separados. |
| **P7 Documentação viva** | ✅ (**schema OpenAPI passa a valer**, seção Vigência) | O schema é gerado do código e descreve todos os endpoints e respostas de erro, inclusive o health e os erros da 001 (exigência da seção Vigência). A CI reprova aviso, e um teste reprova rota sem documentação. README, ADRs 0026 a 0032, `DECISOES_E_ERROS.md` (M-004, M-005, M-007 a M-011 e M-016 resolvidas) e `docs/ROLLBACK.md`. |
| **P8 Simplicidade** | ✅ | Uma dependência (drf-spectacular), justificada; recusadas: `dj-database-url`, sidecar + `whitenoise`, Redis. Cache em banco e leitor de URL nativos. Plano B da collation só se a conferência falhar. |
| **Restrições de Produção** | ✅ | `DEBUG` desligado, `ALLOWED_HOSTS` com o domínio do Render, `check --deploy --fail-level WARNING` sem alertas, agora também com o schema (`ENABLE_DJANGO_DEPLOY_CHECK`). |
| **Fluxo de Desenvolvimento** | ✅ | specify → clarify (5 decisões) → plan concluídos; seguem tasks → analyze → implement. |

**Resultado do gate**: aprovado para a Fase 0 e a Fase 1. Nenhuma violação. A interpretação da P4
para a página HTML de documentação foi confirmada pela pessoa responsável e entra no ADR 0032.

### Reavaliação após a Fase 1

Nenhum conflito novo com a constituição. A pesquisa trouxe achados que mudaram o desenho em vez
de virar risco:

- O health no Render conta **3xx como saudável**. Sem a exceção do HTTPS, uma versão sem banco
  passaria na verificação com 301. Por isso a M-008 fecha mantendo a exceção
  ([R7](research.md#r7-health-no-render-exceção-do-https-mantida-e-503-medido-m-008-adr-0006-adr)).
- A Swagger UI do drf-spectacular é renderizada por template, e o projeto **não tem `TEMPLATES`**:
  entra em `base.py` ([R11](research.md#r11-arquivos-da-swagger-ui-cdn-com-versão-fixa-adr)).
- O `cancel-in-progress` atual da CI cancelaria um deploy no meio das migrations: passa a valer só
  fora da `main` ([R2](research.md#r2-gatilho-do-deploy-commit-exato-e-espera-do-fim-adr)).
- O Render injeta `WEB_CONCURRENCY` e usa a porta 10000 por padrão. As duas ficam explícitas no
  painel (`2` e `8000`), para não mudar o comportamento da imagem
  ([R1](research.md#r1-o-que-o-plano-gratuito-do-render-permite-confere-o-clarify)).
- O `MAX_ENTRIES` padrão do cache em banco (300) apagaria contagens em andamento: vai para 10 000
  ([R6](research.md#r6-limites-de-requisição-com-cache-em-banco-e-throttle_num_proxies-medido-m-007-adr)).
- *Achado do `/speckit-tasks` e do analyze (2026-12-10)*: a `SpectacularSwaggerView` usa
  `TemplateHTMLRenderer`, que renderiza erros (405, 429) como texto em HTML, fora do envelope. As
  rotas de documentação usam subclasses próprias em `apps/core/views.py` (`SchemaView` e
  `DocumentacaoView`) que trocam o renderizador pelo `JSONRenderer` só quando há exceção (FR-020,
  P4). As mesmas views são o lugar para tratar `?lang=` e `?version=`, que o drf-spectacular lê
  da query string sem serializer, se o teste mostrar reflexo sem escape (P3).
- *Achado do analyze (2026-12-10)*: os comandos de Django do job `deploy` rodam com
  `poetry run`, porque o Poetry instala num ambiente virtual próprio e o `python` do executor
  não tem Django ([contracts/deploy.md](contracts/deploy.md)).

## Decisões do clarify à luz da pesquisa

| Decisão do clarify | Situação | Observação |
| --- | --- | --- |
| Pendências de produção entram todas | mantida | A M-010 depende de uma conferência no Neon (quickstart passo 7). Se `pt-BR-x-icu` não existir, é preciso decidir o plano B ([R4](research.md#r4-collation-pt-br-x-icu-no-neon-m-010)). |
| Deploy por job da CI com o gancho do Render | mantida | O gancho aceita `ref=<sha>`, o que garante o FR-017. A espera usa o health, não a API do Render, para não criar uma terceira credencial. |
| Contagem dos limites no PostgreSQL, "exata entre processos" | **mantida; FR-007 ajustado** | O cache em banco resolve a multiplicação por processos e a perda da contagem no deploy. A documentação do DRF diz que os limites nativos "are open to race conditions, so under high concurrency they may allow a few extra requests through". Com a aprovação da pessoa responsável, o FR-007 passou a exigir contagem exata só para pedidos em sequência; sob pedidos simultâneos do mesmo cliente, alguns a mais podem passar. Um limitador atômico próprio fica como melhoria (M-023). |
| Migrations no job de deploy (plano gratuito) | **confirmada** | Pre-deploy é só de plano pago, e o gratuito não tem shell nem tarefa avulsa ([R1](research.md#r1-o-que-o-plano-gratuito-do-render-permite-confere-o-clarify)). |
| Documentação pública em todos os ambientes | mantida | As views do drf-spectacular já são `AllowAny` por padrão; falta só `SERVE_AUTHENTICATION = []`. |

## Dependências

| Pacote | Versão | Grupo | Para quê | Alternativas recusadas |
| --- | --- | --- | --- | --- |
| `drf-spectacular` | `~0.30.0` | principal | Gera o schema OpenAPI 3 do código (P7), serve schema e Swagger UI, valida na CI com `--validate --fail-on-warn` e tem suporte nativo ao simplejwt ([R10](research.md#r10-schema-openapi-com-drf-spectacular-p7-m-004-m-009-m-011-m-016-adr)). Traz `uritemplate`, `PyYAML`, `jsonschema` e `inflection`. | schema nativo do DRF (em depreciação), `drf-yasg`, schema à mão |

**Risco registrado**: a lista oficial do drf-spectacular 0.30.0 cobre DRF até 3.17, e o projeto
usa 3.18.3. A primeira tarefa de implementação instala o pacote e gera o schema com
`--validate --fail-on-warn` antes de qualquer outra coisa. Se falhar por incompatibilidade, a
tarefa para e pergunta.

Fora da lista, de propósito: `drf-spectacular-sidecar` e `whitenoise`
([R11](research.md#r11-arquivos-da-swagger-ui-cdn-com-versão-fixa-adr)), `dj-database-url`
([R5](research.md#r5-conexão-com-o-banco-database_url-com-leitor-próprio-e-tls-obrigatório-adr)),
Redis ([R6](research.md#r6-limites-de-requisição-com-cache-em-banco-e-throttle_num_proxies-medido-m-007-adr)).
O `poetry add` é feito na implementação, com confirmação, nunca no plan.

## Arquivos compartilhados que esta spec cria ou edita

Só estes ficam autorizados sem confirmação (AGENTS.md). Cada um vai em commit separado e é citado
no handoff.

| Arquivo | Ação | Conteúdo |
| --- | --- | --- |
| `pyproject.toml`, `poetry.lock` | editar (`poetry add`) | `drf-spectacular (>=0.30.0,<0.31.0)` |
| `config/env.py` | editar | `env_database_url()` |
| `config/settings/base.py` | editar | `DATABASES` por `DATABASE_URL` ou `POSTGRES_*`; `APP_VERSION` com `RENDER_GIT_COMMIT`; `"drf_spectacular"` em `INSTALLED_APPS`; `TEMPLATES` com `APP_DIRS`; `DEFAULT_SCHEMA_CLASS` no `REST_FRAMEWORK`; `SPECTACULAR_SETTINGS` |
| `config/settings/production.py` | editar | `DATABASE_URL` obrigatória com `sslmode` mínimo; `CACHES` com `DatabaseCache`; comentário da exceção do health atualizado (M-008) |
| `config/urls.py` | editar | rotas `api/v1/schema/` e `api/v1/docs/`, com as views próprias `SchemaView` e `DocumentacaoView` de `apps/core/views.py` |
| `Dockerfile` | editar | `ARG APP_VERSION=` vazio por padrão |
| `docker/entrypoint.sh` | editar | `migrate` só com `RUN_MIGRATIONS_ON_START=true` |
| `docker-compose.yml` | editar | `RUN_MIGRATIONS_ON_START: "true"` no `web` |
| `.github/workflows/ci.yml` | editar | concorrência só fora da `main`; passo do schema no `lint`; `DATABASE_URL` fictícia no `check --deploy`; job `deploy` |
| `.env.example` | editar | `DATABASE_URL` e `RUN_MIGRATIONS_ON_START`, comentadas |

Não previsto: `config/settings/development.py` e `test.py` (não mudam), `config/wsgi.py`.

Outros arquivos (não compartilhados): `apps/core/schema.py`, `apps/core/management/commands/conferir_banco.py`,
`@extend_schema` em `apps/core/views.py`, `apps/core/autenticacao.py`,
`apps/profissionais/views.py` e `apps/consultas/views.py`, testes em `apps/core/tests/`,
`README.md`, `AGENTS.md`, `docs/ROLLBACK.md` (novo), `docs/adr/0026` a `0032`, nota de
encerramento nos ADRs 0003, 0006, 0007, 0013, 0015 e 0019, `docs/DECISOES_E_ERROS.md` e
`docs/ROADMAP.md`.

## Project Structure

### Documentation (this feature)

```text
specs/005-cicd-docs/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # Fase 0: R1–R13, com as fontes oficiais
├── data-model.md        # Fase 1: tabela de cache, versão publicada (sem modelo de domínio)
├── quickstart.md        # Fase 1: validação local (A), preparação (B) e produção (C)
├── contracts/
│   ├── deploy.md        # jobs da CI, segredos, Render, Neon, primeira conta
│   ├── configuracao.md  # DATABASE_URL, RUN_MIGRATIONS_ON_START, versão, cache, variáveis do Render
│   └── openapi.md       # rotas da documentação, o que o schema descreve, garantias
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

Só o que esta spec cria (+) ou altera (~):

```text
.github/workflows/ci.yml           ~ concorrência, passo do schema, job deploy
Dockerfile                         ~ ARG APP_VERSION vazio
docker/entrypoint.sh               ~ migrate só com RUN_MIGRATIONS_ON_START=true
docker-compose.yml                 ~ RUN_MIGRATIONS_ON_START no web
.env.example                       ~ DATABASE_URL, RUN_MIGRATIONS_ON_START
pyproject.toml, poetry.lock        ~ drf-spectacular
config/
├── env.py                         ~ env_database_url
├── settings/base.py               ~ DATABASES, APP_VERSION, TEMPLATES, drf_spectacular, SPECTACULAR_SETTINGS
├── settings/production.py         ~ DATABASE_URL obrigatória com sslmode, DatabaseCache
└── urls.py                        ~ schema/ e docs/
apps/core/
├── schema.py                      + AutoSchemaLacrei, ErroEnvelopeSerializer, SaudeSerializer, exemplos
├── management/commands/conferir_banco.py + collation pt-BR-x-icu pelo ORM
├── views.py                       ~ @extend_schema no health (200 e 503); SchemaView e DocumentacaoView (erros no envelope JSON)
├── autenticacao.py                ~ @extend_schema nas views de token
└── tests/
    ├── test_schema.py             + cobertura de rotas, 401, 500, envelope, token, health, enum de code
    ├── test_documentacao.py       + /schema/ e /docs/: 200 sem token, token inválido ignorado, 405, 404 sem barra
    ├── test_database_url.py       + leitura, precedência, mensagens sem o valor, sslmode em produção
    ├── test_configuracao.py       ~ versão (APP_VERSION → RENDER_GIT_COMMIT → dev), cache de produção
    ├── test_conferir_banco.py     + sucesso com a collation; falha com collation inexistente
    └── test_entrypoint.py         + migra só com a variável (lê o script, sem Docker)
apps/profissionais/views.py        ~ @extend_schema: filtros, 400 repetido, 409
apps/consultas/views.py            ~ @extend_schema: filtros, 400 repetido, 409 por operação
docs/ROLLBACK.md                   + procedimento e tempo do ensaio
README.md                          ~ produção, documentação, deploy, variáveis, primeira conta
```

**Structure Decision**: tudo o que é transversal fica em `apps/core/` (schema, comando de
conferência), como o AGENTS.md prevê para "schema helpers". As rotas de documentação vão em
`config/urls.py`, ao lado das demais inclusões de `api/v1/`. Nada muda nos modelos.

## Ordem sugerida de implementação

Para o `/speckit-tasks` (cada etapa termina com lint, testes e commit):

1. `poetry add drf-spectacular` (confirmação) em commit próprio; gerar o schema cru com
   `--validate` para medir o ponto de partida (avisos esperados) e confirmar o DRF 3.18.
2. Settings do drf-spectacular, `TEMPLATES` e rotas `schema/` e `docs/` + `test_documentacao.py`.
3. `apps/core/schema.py` (`AutoSchemaLacrei`, envelope, saúde) + health e token com
   `@extend_schema` + `test_schema.py` (US2, cenários 2 a 4 e 6).
4. Profissionais e consultas com `@extend_schema` (filtros, 400 repetido, 409) até
   `--fail-on-warn` passar (US2, cenário 5; FR-025, FR-026).
5. Passo do schema no job `lint` da CI.
6. `env_database_url` + `DATABASES` + exigência em produção + testes; `check --deploy` da CI com
   `DATABASE_URL` fictícia; `.env.example`.
7. Versão com `RENDER_GIT_COMMIT` + `ARG APP_VERSION=` vazio + testes.
8. Cache em banco em produção + teste com `createcachetable`.
9. Entrypoint sem `migrate` por padrão + compose + teste.
10. Comando `conferir_banco` + testes.
11. Job `deploy` e concorrência no `ci.yml`.
12. `docs/ROLLBACK.md`, README, `.env.example` final.
13. **Parada para ações externas** (pessoa responsável): partes B e C do quickstart. Valores medidos
    (`THROTTLE_NUM_PROXIES`, tempos) voltam para README, ADRs e `ROLLBACK.md`.
14. ADRs 0026 a 0032, notas nos ADRs antigos, `DECISOES_E_ERROS.md`, `ROADMAP.md`, `AGENTS.md`.

## ADRs que a spec vai gerar

Escritos no fim da spec, em `docs/adr/`, com linha no índice de `docs/DECISOES_E_ERROS.md`.

| Nº previsto | Título | Base | Fecha |
| --- | --- | --- | --- |
| 0026 | Deploy pela CI com gancho do Render no commit exato, migrations e conferência do banco antes do gancho | [R2](research.md#r2-gatilho-do-deploy-commit-exato-e-espera-do-fim-adr), [R3](research.md#r3-migrations-tabela-de-cache-e-collation-antes-do-tráfego-m-005-m-010-adr), [R4](research.md#r4-collation-pt-br-x-icu-no-neon-m-010), [R9](research.md#r9-primeira-conta-da-api-sem-shell-da-plataforma-fr-012) | M-005 (ADR 0007), M-010 (ADR 0019) |
| 0027 | Conexão com o banco por `DATABASE_URL` com leitor próprio, TLS obrigatório e sem pooler | [R5](research.md#r5-conexão-com-o-banco-database_url-com-leitor-próprio-e-tls-obrigatório-adr) | — |
| 0028 | Limites de requisição com cache em banco e `THROTTLE_NUM_PROXIES` medido | [R6](research.md#r6-limites-de-requisição-com-cache-em-banco-e-throttle_num_proxies-medido-m-007-adr) | M-007 (ADR 0013) |
| 0029 | Health isento do redirecionamento HTTPS mantido no Render, e 503 medido com o Neon | [R7](research.md#r7-health-no-render-exceção-do-https-mantida-e-503-medido-m-008-adr-0006-adr) | M-008 (ADR 0015), medição do ADR 0006 |
| 0030 | Versão do health pelo `RENDER_GIT_COMMIT` quando a imagem não traz `APP_VERSION` | [R8](research.md#r8-version-do-health-com-o-commit-publicado-fr-010-adr-altera-o-adr-0003) | ajusta o ADR 0003 |
| 0031 | Schema OpenAPI com drf-spectacular, envelope de erro por `AutoSchema` própria e teste de cobertura de rotas | [R10](research.md#r10-schema-openapi-com-drf-spectacular-p7-m-004-m-009-m-011-m-016-adr) | M-004, M-009, M-011, M-016 |
| 0032 | Swagger UI pública, com arquivos do CDN em versão fixa, e página HTML fora da regra de JSON da P4 (só o 200; erros no envelope) | [R11](research.md#r11-arquivos-da-swagger-ui-cdn-com-versão-fixa-adr) | — |

Os ADRs 0003, 0006, 0007, 0013, 0015 e 0019 ganham uma linha apontando para o ADR que fechou a
pendência de cada um (FR-033).

Melhorias a registrar (a partir de M-022):

- M-022: Swagger UI servida pela própria API (sidecar com arquivos estáticos), sem script de
  terceiro na origem.
- M-023: limitador de requisições com contagem atômica (`F()` numa tabela própria), para que
  pedidos simultâneos do mesmo cliente também não passem do limite (FR-007 ajustado).
- M-024: pooler do Neon e `CONN_MAX_AGE`, se houver mais instâncias ou workers.
- M-025: separar "viva" de "pronta" no health, porque hoje o Render reinicia a instância quando o
  banco cai por mais de 60 s.

Erros a partir de E-021.

## Complexity Tracking

Nenhuma violação a justificar.
