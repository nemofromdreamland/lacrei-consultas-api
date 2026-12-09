# Implementation Plan: Segurança, autenticação e logs

**Branch**: `002-seguranca-auth-logs` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/002-seguranca-auth-logs/spec.md`

## Summary

Adicionar a camada de segurança sobre a fundação da 001, toda em `apps/core` e `config/`:

- **Autenticação JWT**: `djangorestframework-simplejwt` com `POST /api/v1/auth/token/` e
  `/auth/token/refresh/`. Acesso de 15 min, renovação de 24 h, sem rotação. Serializers próprios
  aplicam a regra de texto ao nome de usuário e corrigem o 500 da biblioteca ao renovar o token
  de uma conta apagada.
- **Regra de texto**: `SanitizedCharField`, que recusa HTML (inclusive codificado) e
  caracteres de controle, e limita o tamanho.
- **Limites**: classes nativas do DRF, com escopo próprio para o pedido de token e contagem em
  memória.
- **CORS**: `django-cors-headers`, com `CORS_ALLOWED_ORIGINS` validado na inicialização.
- **Logs**: formatter JSON próprio, com lista fechada de campos e exceção registrada sem a
  mensagem (M-006), e um middleware de acesso.
- **Produção**: redirecionamento para HTTPS (exceto health), HSTS de 1 ano, cookies seguros e
  os middlewares de CSRF e X-Frame-Options. O `check --deploy --fail-level WARNING` roda na CI
  e hoje dá 4 alertas; o plano zera todos sem silenciar nenhum.

Nenhuma tabela nova. Detalhes e alternativas em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 5.2 LTS, DRF 3.18, psycopg 3, gunicorn (da 001);
novas: `djangorestframework-simplejwt ~5.5.1` (traz `pyjwt`), `django-cors-headers ~4.9.0`
([Dependências](#dependências))

**Storage**: PostgreSQL 17, sem tabela nova (usa `auth_user` da 001). Contador de limites no
`LocMemCache` de cada processo.

**Testing**: `APITestCase` contra PostgreSQL, `coverage` com `fail_under = 70`; URLconf só de
teste para a rota protegida; `mock.patch` das taxas de limite

**Target Platform**: contêiner Linux (`python:3.13-slim`) com gunicorn; produção atrás de proxy
HTTPS (spec 005)

**Project Type**: web service (API REST)

**Performance Goals**: sem meta nova de latência. O log de acesso e o formatter acrescentam só
uma serialização JSON por requisição. O pedido de token custa um hash PBKDF2 (1.000.000 de
iterações no padrão do Django 5.2), o que também encarece a força bruta.

**Constraints**: nenhum `AllowAny` novo; nenhum alerta silenciado; nenhum dado pessoal, token,
senha, corpo ou query string em log; toda configuração nova validada na inicialização; HTTPS
obrigatório só em produção

**Scale/Scope**: 2 endpoints públicos novos, 1 campo de serializer reutilizável, 1 middleware, 1
formatter, 1 passo de CI, 8 variáveis de ambiente novas

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Ruff sem exceção nova; type hints nas funções públicas de `sanitizers.py`, `fields.py`, `autenticacao.py`, `logging.py` e nos helpers novos de `config/env.py`. |
| **P2 Testes** | ✅ (com N/A registrado) | `APITestCase` para tudo. Nas rotas de token: 200, 400, 404 (rota vizinha inexistente), 405; o caso "sem autenticação → 401" vira "credencial errada → 401", porque as rotas são públicas por P3; 409 é N/A (sem regra de conflito). O uso do token é testado numa rota protegida só de teste ([R5](research.md#r5-rota-protegida-para-os-testes), [R12](research.md#r12-testes-da-spec-p2)). |
| **P3 Segurança** | ✅ (exceção da senha prevista na 1.2.0) | Públicas só token, renovação e health. CORS só com `CORS_ALLOWED_ORIGINS`, sem `CORS_ALLOW_ALL_ORIGINS`, e `*` impede a inicialização. `SanitizedCharField` em todo texto de entrada. **Senha fora da regra de texto**, como decidido nas Clarifications e exigido pelo FR-017: exceção prevista na P3 desde a constituição 1.2.0 (emenda feita depois do `/speckit-analyze`, achado D1) e explicada no ADR 0011. Logs sem dados pessoais garantidos pelo formatter. Sem SQL próprio. |
| **P4 JSON padronizado** | ✅ | 401 e 429 no envelope; código novo `token_not_valid` na tabela; falha de CSRF no envelope via `CSRF_FAILURE_VIEW`; o `detail` da biblioteca de JWT nunca vai para a resposta. |
| **P5 Linguagem inclusiva** | ✅ | Mensagens novas em português, neutras ("Este campo não pode conter HTML."). Logs sem identificação da conta (Clarifications), o que é minimização (LGPD). |
| **P6 Commits** | ✅ | Branch `002-seguranca-auth-logs`; um commit por tarefa; arquivos compartilhados em commits separados. |
| **P7 Documentação viva** | ✅ (schema OpenAPI ainda não vigente) | README (como obter e usar token) e `.env.example` atualizados; 6 ADRs; `DECISOES_E_ERROS.md` com as 2 dependências, a M-006 resolvida e os erros encontrados. **Schema OpenAPI**: pela seção Vigência da constituição (desde a 1.1.0), vale a partir da 005, que DEVE documentar também os endpoints de token e os 401/429 desta spec; até lá o contrato vive em [contracts/](contracts/). |
| **P8 Simplicidade** | ✅ | Só 2 dependências novas, ambas previstas no plano da 001 e justificadas (R1, R7). Limites, logs JSON e regra de texto com recursos nativos. Sem app nova: tudo em `apps/core`. |
| **Restrições de Produção** | ✅ (vigente a partir desta spec) | `check --deploy --fail-level WARNING` sem alertas, rodando na CI (seção Vigência). |
| **Fluxo de Desenvolvimento** | ✅ | specify → clarify → plan concluídos; seguem tasks → analyze → implement. |

**Resultado do gate**: aprovado para a Fase 0 e a Fase 1, sem violações a justificar.

### Reavaliação após a Fase 1

Depois de escrever [data-model.md](data-model.md), [contracts/](contracts/) e
[quickstart.md](quickstart.md), nenhum conflito novo apareceu. Dois achados da pesquisa entraram
no desenho em vez de virar risco: o 500 do simplejwt ao renovar o token de uma conta apagada
([R3](research.md#r3-ajustes-sobre-o-simplejwt)) e o `X-Forwarded-For` que burlaria o limite sem
`NUM_PROXIES` ([R8](research.md#r8-limite-de-requisições-adr)). Mudança de comportamento
visível: rota protegida sem credencial passa de 403 para 401
([contracts/erros.md](contracts/erros.md)).

## Dependências

Versões verificadas no PyPI em 2026-12-09. Faixas com `~` (aceitam só correções do mesmo minor).
Toda dependência fora desta lista exige confirmação antes de entrar.

| Pacote | Versão | Grupo | Justificativa |
| --- | --- | --- | --- |
| `djangorestframework-simplejwt` | `~5.5.1` | main | JWT pedido na descrição da spec; tokens sem estado com expiração ([R1](research.md#r1-biblioteca-de-jwt-adr)). Traz `pyjwt` como dependência transitiva. |
| `django-cors-headers` | `~4.9.0` | main | Preflight, `Vary` e cabeçalhos CORS testados; prevista no plano da 001 ([R7](research.md#r7-cors-adr)). |

Fora da lista, de propósito: `python-json-logger`/`structlog` ([R9](research.md#r9-logs-estruturados-em-json-adr)),
`bleach`/`nh3` ([R6](research.md#r6-regra-de-texto-sanitizedcharfield-adr)), `django-ratelimit`
e Redis ([R8](research.md#r8-limite-de-requisições-adr)), `dj-rest-auth`/`djoser` ([R1](research.md#r1-biblioteca-de-jwt-adr)).

## Arquivos compartilhados que esta spec cria ou edita

Só estes ficam autorizados sem confirmação (AGENTS.md). Cada um vai em commit separado e é citado
no handoff.

| Arquivo | Ação | Conteúdo |
| --- | --- | --- |
| `pyproject.toml` | editar | As 2 dependências acima (via `poetry add`). |
| `poetry.lock` | editar | Gerado por `poetry add`, nunca à mão. |
| `config/env.py` | editar | `env_positive_int`, `env_rate`, `env_origins` (validação com `ImproperlyConfigured`). |
| `config/settings/base.py` | editar | Apps `rest_framework_simplejwt` e `corsheaders`; ordem dos middlewares ([contracts/configuracao.md](contracts/configuracao.md#ordem-dos-middlewares)); `CACHES`; DRF (autenticação, limites, `NUM_PROXIES`); `SIMPLE_JWT`; CORS; `CSRF_FAILURE_VIEW`; `LOGGING` com o formatter JSON e os loggers `api.access` e `api.auth`. |
| `config/settings/production.py` | editar | HTTPS, HSTS, cookies seguros, `SECURE_PROXY_SSL_HEADER` ([R11](research.md#r11-endurecimento-de-produção-e-check---deploy-adr)). |
| `config/settings/test.py` | editar | `CACHES` com `DummyCache`, para a contagem de limite não se acumular entre os testes; só `test_limites.py` liga o `LocMemCache` ([R8](research.md#r8-limite-de-requisições-adr)). O console já é silencioso. |
| `.env.example` | editar | As 8 variáveis novas ([contracts/configuracao.md](contracts/configuracao.md#variáveis-novas)). |
| `.github/workflows/ci.yml` | editar | Passo de `check --deploy` no job `lint` ([contracts/ci.md](contracts/ci.md)). |

Não previsto: `Dockerfile`, `docker-compose.yml`, `docker/entrypoint.sh` e `config/urls.py` (as
rotas novas entram em `apps/core/urls.py`). O compose passa as variáveis novas pelo `env_file`
que já existe.

Outros arquivos (não compartilhados): `apps/core/**`, `README.md`, `AGENTS.md` (stack e comando
de checagem de produção), ADRs em `docs/adr/`, `docs/DECISOES_E_ERROS.md` e `docs/ROADMAP.md`.

## Project Structure

### Documentation (this feature)

```text
specs/002-seguranca-auth-logs/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # Fase 0: decisões e alternativas
├── data-model.md        # Fase 1: nenhuma tabela nova; conta, tokens, logs, configuração
├── quickstart.md        # Fase 1: roteiro de validação ponta a ponta
├── contracts/
│   ├── autenticacao.md  # POST /auth/token/, /auth/token/refresh/, rotas protegidas
│   ├── erros.md         # mudanças no envelope (token_not_valid, 401 em vez de 403, 429)
│   ├── cors.md          # CORS_ALLOWED_ORIGINS e respostas
│   ├── limites.md       # escopos, taxas e identidade
│   ├── texto.md         # SanitizedCharField
│   ├── logs.md          # formato JSON e o que nunca aparece
│   ├── configuracao.md  # variáveis novas, produção, ordem dos middlewares
│   └── ci.md            # passo de check --deploy
├── checklists/
└── tasks.md             # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

Só o que esta spec cria (+) ou altera (~):

```text
config/
├── env.py                         ~ env_positive_int, env_rate, env_origins
└── settings/
    ├── base.py                    ~
    ├── production.py              ~
    └── test.py                    ~ CACHES com DummyCache
apps/core/
├── autenticacao.py                + serializers e views de token
├── exceptions.py                  ~ token_not_valid, log de 401 em api.auth, csrf_failure
├── fields.py                      + SanitizedCharField
├── logging.py                     ~ JsonFormatter
├── middleware.py                  ~ AccessLogMiddleware
├── sanitizers.py                  + contem_html, contem_controle
├── urls.py                        ~ auth/token/, auth/token/refresh/
├── views.py                       ~ HealthView com throttle_classes = []
└── tests/
    ├── urls_falha.py              ~ views de teste sem autenticação; falhas com dado pessoal
    ├── utils.py                   ~ captura de logs em JSON; importação das settings de produção
    ├── urls_protegidas.py         + URLconf só de teste com rota protegida
    ├── test_autenticacao.py       +
    ├── test_limites.py            +
    ├── test_cors.py               +
    ├── test_sanitizacao.py        +
    ├── test_logs.py               +
    ├── test_seguranca_producao.py +
    ├── test_configuracao.py       ~ env_origins, env_rate, HSTS
    └── test_erros.py              ~ token_not_valid, CSRF no envelope
.env.example                       ~
.github/workflows/ci.yml           ~
pyproject.toml / poetry.lock       ~
```

**Structure Decision**: tudo em `apps/core`, que o AGENTS.md define para health, exceções,
middleware, sanitizers e fields. Autenticação é infraestrutura transversal, sem modelo próprio,
então não justifica uma app nova.

## Ordem sugerida de implementação

Para o `/speckit-tasks` (cada etapa termina com lint, testes e commit):

1. Dependências: `poetry add` das duas bibliotecas (commit de arquivo compartilhado).
2. `config/env.py`: helpers de validação + testes em `test_configuracao.py` (compartilhado).
3. Logs (US2, base para o resto): `JsonFormatter` + testes (M-006 incluída); `LOGGING` em
   `base.py` (compartilhado); `AccessLogMiddleware` + testes.
4. Regra de texto (US5): `sanitizers.py`, `fields.py` + testes.
5. Autenticação (US1): settings de DRF e `SIMPLE_JWT` (compartilhado); `autenticacao.py`, rotas,
   `token_not_valid` e log em `api.auth`; `urls_protegidas.py`; testes; health continua público
   com token inválido.
6. Limites (US3): settings (compartilhado); escopo na view de token; health sem limite; testes.
7. CORS (US4): settings e middleware (compartilhado); testes.
8. Produção (US6): middlewares de CSRF e X-Frame-Options, `CSRF_FAILURE_VIEW` e `production.py`
   (compartilhado) + testes; confirmar 0 alertas localmente; passo na CI (compartilhado).
9. `.env.example` (compartilhado), README, AGENTS.md, ADRs, `DECISOES_E_ERROS.md` (dependências,
   M-006 resolvida), `ROADMAP.md` e validação pelo [quickstart.md](quickstart.md).

## ADRs que a spec vai gerar

Escritos no fim da spec, em `docs/adr/`, com linha no índice de `docs/DECISOES_E_ERROS.md`. A
numeração final segue a ordem de criação.

| Nº previsto | Título | Base |
| --- | --- | --- |
| 0010 | Autenticação JWT com simplejwt, sem rotação nem revogação | [R1](research.md#r1-biblioteca-de-jwt-adr) a [R4](research.md#r4-autenticação-padrão-e-rotas-públicas) |
| 0011 | Regra única de texto que recusa HTML e caracteres de controle, com senha isenta | [R6](research.md#r6-regra-de-texto-sanitizedcharfield-adr) |
| 0012 | CORS com django-cors-headers e origens validadas na inicialização | [R7](research.md#r7-cors-adr) |
| 0013 | Limites nativos do DRF com contagem em memória e proxies declarados | [R8](research.md#r8-limite-de-requisições-adr) |
| 0014 | Logs em JSON com formatter próprio e exceções sem mensagem | [R9](research.md#r9-logs-estruturados-em-json-adr), [R10](research.md#r10-log-de-acesso) |
| 0015 | Endurecimento de produção e `check --deploy` sem alertas na CI | [R11](research.md#r11-endurecimento-de-produção-e-check---deploy-adr) |

O ADR 0008 (gunicorn) ganha uma nota: o log de acesso agora vem da aplicação (ADR 0014).

## Complexity Tracking

Nenhuma violação a justificar. A senha fora da regra de texto foi decidida nas Clarifications
da spec e passou a constar da P3 na constituição 1.2.0 (achado D1 do `/speckit-analyze`); o
ADR 0011 explica a decisão.
