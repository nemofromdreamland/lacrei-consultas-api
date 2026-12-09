---

description: "Lista de tarefas da spec 001-fundacao"
---

# Tasks: Fundação do serviço de consultas

**Input**: documentos de design em `specs/001-fundacao/` (spec.md, plan.md, research.md,
data-model.md, contracts/, quickstart.md)

**Prerequisites**: emenda de P4 na constituição (T001) e `/speckit-analyze` sem achados CRITICAL.

**Tests**: obrigatórios (constituição P2). Toda tarefa de código traz seus testes `APITestCase` em
`apps/core/tests/`, um teste por comportamento, com nome que descreve o comportamento, sempre
contra PostgreSQL (nunca SQLite).

**Organization**: as fases seguem a "Ordem sugerida de implementação" do [plan.md](plan.md):
setup → fundação (settings) → US3 (identificador e erros) → US2 (saúde) → US1 (subida com um
comando) → US4 (CI) → documentação e entrega. A ordem difere da prioridade da spec (US1 é P1)
porque o teste independente de US1 ("o serviço responde no endereço documentado") precisa do
endpoint de saúde (US2), e o 405 do health precisa do envelope (US3).

## Formato: `[ID] [P?] [Story] [compartilhado?] Descrição`

- **[P]**: não depende de nenhuma tarefa incompleta além do gate T001 e toca arquivos que nenhuma
  outra tarefa aberta toca. Mesmo assim, só um agente implementa por vez (AGENTS.md); o [P] só
  indica que a ordem entre essas tarefas é livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[compartilhado]**: cria ou edita arquivo compartilhado (`pyproject.toml`, `poetry.lock`,
  `config/**`, `Dockerfile`, `.dockerignore`, `docker/**`, `docker-compose.yml`, `.env.example`,
  `.github/workflows/**`). Sempre em commit separado do código de app e citado no handoff.
  Só os arquivos da tabela "Arquivos compartilhados" do plan.md; qualquer outro exige
  confirmação.

## Regras que valem para todas as tarefas

- **Uma tarefa = um assunto = um commit** em Conventional Commits com escopo, usando a mensagem
  sugerida, com o rodapé de coautoria do agente.
- **Antes de cada commit**: `poetry run ruff check .`, `poetry run ruff format --check .` e
  `poetry run python manage.py test apps.core` (a partir de T008), com o banco no ar
  (`docker compose up -d db`, a partir de T006). Marque a tarefa como `[X]` neste arquivo no
  mesmo commit.
- **Dependências**: só as 6 do plan.md, só com `poetry add` (nunca editar `poetry.lock` à mão).
- **Fora de escopo** (não implementar): CORS, JWT, throttling ativo, `check --deploy`, HSTS/HTTPS,
  drf-spectacular/OpenAPI, teste de fumaça da imagem, log de acesso/JSON estruturado, `admin`,
  `sessions`, `staticfiles`, `config/asgi.py`, `deploy.yml`.
- **Proibido**: `raw()`, `extra()`, `cursor()`, SQL em string; `AllowAny` fora do health;
  segredo no código; `# noqa` sem justificativa; logar corpo, `Authorization`, senha, token ou
  dados pessoais.
- Mensagens para pessoas em português do Brasil com linguagem neutra; códigos em inglês.

---

## Phase 1: Setup (infraestrutura compartilhada)

**Purpose**: gate da constituição, status do roadmap, projeto Poetry, esqueleto da app,
variáveis de exemplo e banco local para os testes.

- [X] T001 Gate: confirmar em `.specify/memory/constitution.md` que a emenda de P4 já está na branch `001-fundacao` (vinda da `main` ou feita nela): (a) **503** consta na lista de status semânticos de P4; (b) o texto diz que o endpoint de saúde, com o banco indisponível, responde 503 com o próprio corpo de saúde (`status`, `database`, `environment`, `version`) em vez do envelope de erro; (c) a versão subiu de 1.0.0 (para 1.0.1 ou 1.1.0). Confirmar também que o `/speckit-analyze` rodou sem achados CRITICAL. **Se qualquer item faltar, PARAR e avisar a pessoa responsável; não escrever a emenda.** Conferir ainda se a emenda está registrada em `docs/DECISOES_E_ERROS.md` (seção "Emendas da constituição"); se não estiver, avisar, mas isso não bloqueia.
  - Cobre: pré-requisito do plan.md (P4). Sem commit.
- [X] T002 [P] Atualizar `docs/ROADMAP.md`: linha `001-fundacao` com status "em implementação" e coluna "Branch / PR" com `001-fundacao`.
  - Cobre: fluxo do `docs/ROADMAP.md` (status da spec atualizado ao começar a implementação).
  - Commit: `docs(roadmap): spec 001 em implementação`
- [X] T003 [compartilhado] Criar `pyproject.toml` e `poetry.lock`: `poetry init --no-interaction` com `requires-python = ">=3.13,<3.14"` no formato `[project]` e `[tool.poetry] package-mode = false`; depois `poetry add "django@~5.2.20" "djangorestframework@~3.18.3" "psycopg[binary]@~3.3.10" "gunicorn@~27.0.1"` e `poetry add --group dev "ruff==0.17.6" "coverage@~7.18.0"`. Configurar no `pyproject.toml` (R15): Ruff com `target-version = "py313"`, `line-length = 100`, `select = ["E", "F", "I", "B", "UP", "S", "DJ", "SIM"]`, `extend-exclude` para migrations e uma única exceção por arquivo, com este texto exato:

  ```toml
  [tool.ruff.lint.per-file-ignores]
  # Settings em camadas: development/test/production herdam de base com import *,
  # padrão documentado do Django para settings divididas (ADR 0001). Única exceção do projeto.
  "config/settings/*.py" = ["F403", "F405"]
  ```

  Coverage com `source = ["apps", "config"]`, `branch = true`, `omit` de migrations e de `config/wsgi.py`, `fail_under = 70`, `show_missing = true`.
  - Cobre: FR-021 (`fail_under`), SC-007, P1. Verificação: `poetry check` e `poetry run ruff --version` mostra 0.17.6.
  - Commit: `build(deps): projeto Poetry com Django, DRF, psycopg, gunicorn, Ruff e coverage`
- [X] T004 Criar o esqueleto da app core: `apps/__init__.py` (vazio), `apps/core/__init__.py` (vazio), `apps/core/apps.py` (`CoreConfig` com `name = "apps.core"`) e `apps/core/tests/__init__.py` (vazio). Nenhum comportamento ainda, então nenhum teste.
  - Cobre: estrutura de código do plan.md (Project Structure, `apps/core`).
  - Commit: `chore(core): esqueleto da app core`
- [X] T005 [P] [compartilhado] Criar `.env.example` com todas as variáveis de [contracts/configuracao.md](contracts/configuracao.md), cada uma com uma linha de comentário descrevendo-a e o valor do contrato: `DJANGO_SECRET_KEY` (texto de exemplo marcado "troque em produção", não um segredo real), `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1`, `APP_ENV=development`, `APP_VERSION` documentada como definida pelo build (comentada, não editável), `POSTGRES_DB=lacrei_consultas`, `POSTGRES_USER=lacrei`, `POSTGRES_PASSWORD` (senha local de exemplo), `POSTGRES_HOST=localhost` (com nota: o compose troca para `db`), `POSTGRES_PORT=5432`, `DB_WAIT_TIMEOUT=60`, `WEB_CONCURRENCY=2`, `WEB_HOST_PORT=8000`, `POSTGRES_HOST_PORT=5432`. Acrescentar também uma linha **comentada** documentando `DJANGO_SETTINGS_MODULE`, com o texto "definido pelo compose ou pelo manage.py; não defina aqui" (se alguém a descomentar, `load_env_file` a ignora; ver T007/T008). Os valores precisam funcionar localmente sem edição. Conferir que `.gitignore` já ignora `.env` (não editar `.gitignore`).
  - Cobre: FR-002, FR-003, SC-005.
  - Commit: `chore(config): .env.example com todas as variáveis documentadas`
- [X] T006 [compartilhado] Criar `docker-compose.yml` só com o serviço `db`: imagem `postgres:17-alpine`; `POSTGRES_DB`, `POSTGRES_USER` e `POSTGRES_PASSWORD` vindos do `.env`; healthcheck com `pg_isready -U $POSTGRES_USER -d $POSTGRES_DB`; volume nomeado para os dados; porta `127.0.0.1:${POSTGRES_HOST_PORT:-5432}:5432` (R12). Depende de T005.
  - Cobre: FR-001 (parte), FR-022. Verificação: `cp .env.example .env && docker compose up -d db` e `docker compose ps` mostra `db` como `healthy`.
  - Commit: `build(docker): serviço db do PostgreSQL 17 no docker-compose`

**Checkpoint**: dependências instaladas, banco local no ar, app core vazia.

---

## Phase 2: Foundational (pré-requisitos que bloqueiam todas as histórias)

**Purpose**: settings por ambiente, leitor de variáveis e `manage.py`. Sem isso nenhum teste roda.

**⚠️ CRITICAL**: nenhuma história começa antes do fim desta fase.

- [X] T007 [compartilhado] Criar a configuração do projeto (R2–R7, R10, R16):
  - `config/__init__.py` e `config/settings/__init__.py` vazios.
  - `config/env.py` (cerca de 40 linhas, com type hints): `load_env_file(path)` lê linhas `CHAVE=valor`, ignora linhas vazias e com `#`, **não** sobrescreve variável já definida, **ignora `DJANGO_SETTINGS_MODULE` vinda do arquivo** (a escolha do módulo é do `manage.py` ou do compose; T008) e não falha se o arquivo não existir; `env_str`, `env_bool`, `env_int`, `env_list` com valor padrão; `require_env(*nomes)` confere todas de uma vez e, faltando alguma, levanta `ImproperlyConfigured("Variáveis de ambiente obrigatórias ausentes: A, B")` com os nomes em ordem alfabética e nunca com valores; variável definida com valor vazio conta como ausente.
  - `config/settings/base.py`: `INSTALLED_APPS` = `django.contrib.contenttypes`, `django.contrib.auth`, `rest_framework`, `apps.core`; `MIDDLEWARE` = `SecurityMiddleware`, `CommonMiddleware` (o `RequestIdMiddleware` entra em T011); `ROOT_URLCONF = "config.urls"`; `APPEND_SLASH = False`; `DATABASES` PostgreSQL lendo `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_HOST` com padrão vazio e `POSTGRES_PORT` com padrão 5432; `base.py` **nunca falha por ausência dessas variáveis** (quem exige é o `production.py`); `CONN_MAX_AGE = 0`, `OPTIONS = {"connect_timeout": 3}`; `REST_FRAMEWORK` com só `JSONRenderer` e `JSONParser`, `DEFAULT_PERMISSION_CLASSES = ["rest_framework.permissions.IsAuthenticated"]` e `DEFAULT_AUTHENTICATION_CLASSES = []` (o `EXCEPTION_HANDLER` entra em T014); `APP_ENV` com padrão `development`, que falha na inicialização com mensagem listando `development`, `staging`, `production` se vier fora da lista; `APP_VERSION` com padrão `"dev"`; `DB_WAIT_TIMEOUT` inteiro positivo, padrão 60 (valor inválido falha na inicialização); `LANGUAGE_CODE = "pt-br"`, `TIME_ZONE = "America/Sao_Paulo"`, `USE_TZ = True`; `LOGGING` com handler de console e loggers `api` (INFO), `django` (INFO) e `django.request` (ERROR), ainda sem `request_id` no formato (entra em T011).
  - **Herança das settings**: `development.py`, `test.py` e `production.py` começam com `from .base import *` (`test.py` pode herdar de `development` do mesmo jeito, com `from .development import *`), sempre no topo do arquivo, antes de qualquer outro código, para não acionar E402. O F403/F405 desse import é a exceção configurada em T003.
  - `config/settings/development.py`: `DEBUG = env_bool("DJANGO_DEBUG", False)`; `ALLOWED_HOSTS` de `DJANGO_ALLOWED_HOSTS` com padrão `localhost,127.0.0.1`; `SECRET_KEY` de `DJANGO_SECRET_KEY`.
  - `config/settings/test.py`: importa de `development`/`base`, `PASSWORD_HASHERS` com `MD5PasswordHasher`, logging de console silencioso; mesmo PostgreSQL.
  - `config/settings/production.py`, nesta ordem obrigatória: (1) `from .base import *`; (2) `require_env("DJANGO_SECRET_KEY", "DJANGO_ALLOWED_HOSTS", "APP_ENV", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST")`, antes de qualquer outra validação; (3) só depois a checagem de que `APP_ENV` é `staging` ou `production`, `DEBUG = False` fixo, `SECRET_KEY` e `ALLOWED_HOSTS` lidos da variável (`ALLOWED_HOSTS` sem padrão). Assim a falta de variáveis sempre gera uma única mensagem com todos os nomes ausentes.
  - `config/urls.py`: `urlpatterns = []` por enquanto (a rota `api/v1/` entra em T017 e os handlers em T014).
  - `config/wsgi.py`: `DJANGO_SETTINGS_MODULE` padrão `config.settings.production`.
  - Cobre: FR-005, FR-006, FR-010 (`APP_ENV`, `APP_VERSION`), FR-009/SC-002 (`connect_timeout` 3), FR-012 (`DEBUG` desligado e `APPEND_SLASH = False`), FR-022. Testes em T009 (commit separado, porque arquivo compartilhado não vai junto com código de app).
  - **Nota (P2)**: T007 só é considerada pronta junto com T009. O commit de T007 entra sem testes porque arquivo compartilhado não vai junto com código de app, mas P2 diz que nenhuma tarefa está pronta sem os testes correspondentes passando.
  - Commit: `build(config): settings por ambiente e leitor de variáveis de ambiente`
- [X] T008 Criar `manage.py`, nesta ordem: (1) escolhe o módulo de settings olhando **só o ambiente real**, antes de ler qualquer arquivo: `DJANGO_SETTINGS_MODULE` já definido no ambiente sempre prevalece; senão, `config.settings.test` quando o subcomando é `test` e `config.settings.development` nos demais; (2) só depois chama `load_env_file` no `.env` da raiz, que ignora `DJANGO_SETTINGS_MODULE` vinda do arquivo (T007). Assim um `.env` com essa variável nunca troca as settings de teste. Depende de T007.
  - Cobre: FR-022 (testes com as settings de teste no PostgreSQL). Verificação: `poetry run python manage.py check` e `poetry run python manage.py test apps.core` (0 testes, sem erro).
  - Commit: `build(projeto): manage.py com leitura do .env e settings de teste automáticas`
- [X] T009 Escrever `apps/core/tests/test_configuracao.py` (`APITestCase`). Para as settings de produção, importar o módulo no próprio processo de teste, com ambiente controlado (assim a regra S603 do Ruff não é acionada e T003 continua só com a exceção das settings (F403/F405)): `mock.patch.dict(os.environ, {...}, clear=True)`; `sys.modules.pop("config.settings.production", None)` e `sys.modules.pop("config.settings.base", None)`; `importlib.import_module("config.settings.production")`. Ao fim de cada teste (em `addCleanup` ou `finally`), restaurar `sys.modules` com as entradas originais desses dois módulos (ou removê-las, se não existiam), para não contaminar as settings do processo de teste. Testes:
  - `test_load_env_file_le_chave_valor_e_ignora_comentarios_e_linhas_vazias`
  - `test_load_env_file_nao_sobrescreve_variavel_ja_definida`
  - `test_load_env_file_sem_arquivo_nao_falha`
  - `test_django_settings_module_no_env_file_e_ignorado` (arquivo temporário com `DJANGO_SETTINGS_MODULE=config.settings.production`, ambiente sem a variável: depois de `load_env_file`, ela continua ausente)
  - `test_env_helpers_usam_padrao_quando_variavel_ausente`
  - `test_env_bool_int_e_list_convertem_valores`
  - `test_require_env_lista_todos_os_nomes_ausentes_em_ordem_alfabetica`
  - `test_require_env_nao_expoe_valores_de_variaveis`
  - `test_require_env_trata_variavel_vazia_como_ausente`
  - `test_app_env_invalido_falha_listando_valores_aceitos`
  - `test_db_wait_timeout_invalido_falha_na_inicializacao`
  - `test_settings_de_producao_sem_variaveis_obrigatorias_falham_so_com_nomes` (ambiente vazio: a mensagem lista exatamente as 7 variáveis, em ordem alfabética: `APP_ENV, DJANGO_ALLOWED_HOSTS, DJANGO_SECRET_KEY, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_USER`)
  - `test_settings_de_producao_validam_variaveis_antes_de_app_env` (`APP_ENV=development` e `DJANGO_SECRET_KEY` ausente: a mensagem é a de variáveis ausentes, não a de `APP_ENV`)
  - `test_settings_de_producao_aceitam_apenas_staging_ou_production`
  - `test_settings_de_producao_fixam_debug_desligado`
  - `test_banco_configurado_e_postgresql`
  - `test_testes_rodam_com_settings_de_teste`
  - Cobre: FR-005, FR-006, FR-010, FR-022.
  - Commit: `test(config): leitura de ambiente, variáveis obrigatórias e settings de produção`

**Checkpoint**: `poetry run python manage.py test apps.core` roda contra PostgreSQL e passa.

---

## Phase 3: User Story 3 - Erros sempre no mesmo formato (Priority: P2)

**Goal**: toda resposta traz `X-Request-ID`; todo erro (DRF ou Django) sai no envelope
`{"error": {"code", "message", "details", "request_id"}}`, em JSON, sem detalhes internos, e
falhas 500 ficam no log com o mesmo identificador.

**Independent Test**: chamar rota inexistente (404), método não permitido (405), host inválido
(400) e uma rota de falha só de teste (500); conferir envelope, status, `request_id` igual ao
cabeçalho, ausência de stack trace/SQL/caminhos e o registro no log.

### Identificador da requisição

- [X] T010 [US3] Implementar o identificador da requisição (R9, [contracts/request-id.md](contracts/request-id.md)), com type hints:
  - `apps/core/request_id.py`: `ContextVar` com o valor atual; `get_request_id()` devolve `"-"` fora de requisição; validação com `re.fullmatch(r"[A-Za-z0-9._-]{1,128}", valor)`, só ASCII; geração com `str(uuid.uuid4())` (36 caracteres, minúsculo, com hifens).
  - `apps/core/middleware.py`: `RequestIdMiddleware` lê `X-Request-ID`, reaproveita se válido ou gera um novo, grava em `request.request_id` e na `ContextVar`, escreve `X-Request-ID` em toda resposta e restaura a `ContextVar` com `reset` em `finally`.
  - `apps/core/logging.py`: `RequestIdFilter` injeta `record.request_id` (valor atual ou `"-"`).
  - Testes unitários em `apps/core/tests/test_request_id.py` (`APITestCase`): `test_valor_valido_e_aceito` (subTest: `teste-123`, `a.b_c-1`, 128 caracteres válidos); `test_valor_vazio_e_rejeitado`; `test_valor_com_129_caracteres_e_rejeitado`; `test_valor_com_caracteres_proibidos_e_rejeitado` (subTest: espaço, `/`, `:`, quebra de linha, caractere não ASCII); `test_identificador_gerado_e_uuid4_de_36_caracteres_e_passa_na_validacao`; `test_get_request_id_fora_de_requisicao_devolve_hifen`; `test_filtro_de_log_injeta_request_id_atual`.
  - Cobre: FR-017, FR-018, FR-019.
  - Commit: `feat(core): identificador da requisição com validação, middleware e filtro de log`
- [X] T011 [US3] [compartilhado] Editar `config/settings/base.py`: `apps.core.middleware.RequestIdMiddleware` como **primeiro** item de `MIDDLEWARE`; `RequestIdFilter` no handler de console do `LOGGING` com o formato `%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s` (R10); ajustar `config/settings/test.py` se o logging de teste precisar do filtro. Depende de T010.
  - Cobre: FR-017, FR-019, FR-016 (formato do log sem corpo nem cabeçalhos). Testes ponta a ponta em T012.
  - Commit: `build(config): registra RequestIdMiddleware e request_id no formato de log`
- [X] T012 [US3] Acrescentar a `apps/core/tests/test_request_id.py` os testes ponta a ponta via cliente HTTP (ainda sem rotas, usando uma rota inexistente):
  - `test_resposta_sem_cabecalho_traz_uuid4_novo`
  - `test_cabecalho_valido_volta_igual_na_resposta`
  - `test_cabecalho_invalido_e_substituido_por_uuid4_novo` (subTest: vazio, 129 caracteres, espaço, quebra de linha)
  - `test_requisicoes_diferentes_recebem_identificadores_diferentes`
  - `test_contexto_do_identificador_e_restaurado_apos_a_resposta`
  - Cobre: FR-017, FR-018.
  - Commit: `test(core): X-Request-ID ponta a ponta`

### Envelope de erro

- [X] T013 [US3] Implementar `apps/core/exceptions.py` (R8, [contracts/erros.md](contracts/erros.md)), com type hints:
  - Tabela única de mensagens por código, com o texto do contrato: `bad_request` → "Requisição inválida."; `validation_error` → "Dados inválidos. Confira os campos informados."; `parse_error` → "Não foi possível ler o corpo da requisição."; `not_authenticated` → "Autenticação necessária."; `authentication_failed` → "Não foi possível autenticar com as credenciais informadas."; `permission_denied` → "Você não tem permissão para esta ação."; `not_found` → "Recurso não encontrado."; `method_not_allowed` → "Método não permitido para este endereço."; `not_acceptable` → "Formato de resposta não suportado."; `unsupported_media_type` → "Tipo de conteúdo não suportado."; `throttled` → "Muitas requisições. Tente novamente mais tarde."; `internal_error` → "Ocorreu um erro interno. Tente novamente mais tarde.". `APIException` fora da tabela usa o `default_code` da exceção e uma mensagem genérica pelo status HTTP.
  - Função que monta o envelope: `code` (snake_case em inglês), `message` (nunca o texto da exceção original), `details` (`null`, exceto em `validation_error`, que leva os erros por campo), `request_id` (de `get_request_id()`).
  - `api_exception_handler(exc, context)`: converte `APIException`, `Http404` e `PermissionDenied` do Django; `ValidationError` vira `validation_error`; exceção inesperada é registrada no logger `api.errors` em ERROR com `exc_info` e vira 500 `internal_error`, sem depender de `DEBUG`; mantém cabeçalhos do DRF (ex.: `Allow` no 405).
  - Views `bad_request`, `permission_denied`, `page_not_found` e `server_error` (assinaturas de `handler400/403/404/500`) devolvendo `JsonResponse` com o envelope.
  - Testes unitários em `apps/core/tests/test_erros.py` (`APITestCase`, chamando o handler e as views diretamente com `APIRequestFactory`): `test_excecoes_do_drf_usam_default_code_e_mensagem_da_tabela` (subTest para `ParseError`, `NotAuthenticated`, `AuthenticationFailed`, `PermissionDenied`, `NotFound`, `MethodNotAllowed`, `NotAcceptable`, `UnsupportedMediaType`, `Throttled`, conferindo status e `code`); `test_validation_error_vira_validation_error_com_erros_por_campo_em_details`; `test_http404_do_django_vira_not_found`; `test_permission_denied_do_django_vira_permission_denied`; `test_excecao_inesperada_vira_internal_error_500_e_registra_em_api_errors`; `test_mensagem_nao_usa_texto_da_excecao_original`; `test_apiexception_fora_da_tabela_usa_default_code_e_mensagem_generica`; `test_handlers_do_django_devolvem_envelope_json` (subTest 400, 403, 404, 500); `test_details_e_nulo_fora_de_validation_error`.
  - Cobre: FR-012, FR-013, FR-014, FR-015, FR-016.
  - Commit: `feat(core): envelope de erro único para DRF e Django`
- [X] T014 [US3] [compartilhado] Ligar o envelope: em `config/settings/base.py`, `REST_FRAMEWORK["EXCEPTION_HANDLER"] = "apps.core.exceptions.api_exception_handler"`; em `config/urls.py`, `handler400`, `handler403`, `handler404` e `handler500` apontando para as views de `apps.core.exceptions`. Depende de T013.
  - Cobre: FR-012, FR-014. Testes ponta a ponta em T015.
  - Commit: `build(config): liga o envelope de erro no DRF e nos handlers do Django`
- [X] T015 [US3] Criar `apps/core/tests/utils.py` com o helper `assertEnvelope(response, status, code)` (método de um mixin para `APITestCase`), que confere de uma vez: status HTTP igual a `status`; `Content-Type` `application/json`; corpo com só a chave `error` e, dentro dela, exatamente as 4 chaves `code`, `message`, `details`, `request_id`; `error.code` igual a `code`; `error.request_id` igual ao cabeçalho `X-Request-ID` da mesma resposta; e ausência, no corpo, de `Traceback`, `File "`, `SELECT` e caminhos (`/app`, `apps/core`, `.py`). **Todos os testes de erro desta tarefa DEVEM usar `assertEnvelope`** (SC-003: `request_id` em todo erro), assim como o 405 de T018. Criar também `apps/core/tests/urls_falha.py` (URLconf só de teste) com: uma view Django que levanta `RuntimeError` cuja mensagem contém um falso SQL e um falso caminho (ex.: `SELECT * FROM segredo` e `/app/apps/core/x.py`); uma `APIView` que levanta a mesma exceção; uma `APIView` com `http_method_names = ["get"]`; uma view que levanta `django.core.exceptions.PermissionDenied`. Acrescentar a `apps/core/tests/test_erros.py` os testes ponta a ponta (`@override_settings(ROOT_URLCONF="apps.core.tests.urls_falha")` onde preciso e `self.client.raise_request_exception = False` nos testes de 500):
  - `test_rota_inexistente_sem_credenciais_retorna_404_not_found_no_envelope` (404, não 401)
  - `test_metodo_nao_permitido_retorna_405_method_not_allowed_no_envelope`
  - `test_falha_interna_fora_do_drf_retorna_500_internal_error_no_envelope`
  - `test_falha_interna_dentro_do_drf_retorna_500_internal_error_no_envelope`
  - `test_resposta_500_nao_contem_stack_trace_sql_nem_caminhos` (ausência de `Traceback`, `File "`, `SELECT`, `/app`, `apps/core` e do texto da exceção)
  - `test_falha_interna_registra_log_error_com_o_mesmo_request_id` (logger `django.request` fora do DRF e `api.errors` dentro; **armadilha**: o `RequestIdFilter` fica no handler, e o `assertLogs` instala um handler próprio que não passa pelo filtro; anexar ao logger um handler de captura com `RequestIdFilter` e comparar `record.request_id` com o cabeçalho e com `error.request_id`)
  - `test_log_da_falha_nao_contem_corpo_nem_authorization` (requisição com corpo e cabeçalho `Authorization`; nenhum dos dois aparece no texto formatado do log)
  - `test_host_nao_permitido_retorna_400_bad_request_no_envelope` (`HTTP_HOST="invalido.exemplo"`)
  - `test_host_nao_permitido_traz_x_request_id_no_cabecalho_e_no_corpo` (o `DisallowedHost` é levantado num middleware posterior ao `RequestIdMiddleware`; o 400 precisa trazer o cabeçalho e o mesmo valor em `error.request_id`; usa `assertEnvelope`)
  - `test_permissao_negada_retorna_403_permission_denied_no_envelope`
  - `test_request_id_enviado_volta_no_cabecalho_e_no_corpo_do_erro`
  - `test_respostas_de_erro_sao_application_json` (subTest 400, 403, 404, 405, 500)
  - Cobre: FR-012 a FR-016, FR-017 (cabeçalho no 400 de host), FR-019, SC-003, SC-004.
  - Commit: `test(core): erros 400, 403, 404, 405 e 500 no envelope com request_id`

**Checkpoint**: US3 completa e testável sozinha (sem rota de domínio, usando rota inexistente e a
URLconf de teste).

---

## Phase 4: User Story 2 - Consultar a saúde do serviço (Priority: P2)

**Goal**: `GET /api/v1/health/` público com exatamente `status`, `database`, `environment` e
`version`; 200 com banco disponível, 503 com corpo de saúde quando o banco não responde em 3 s.

**Independent Test**: com o serviço no ar, `curl -i http://localhost:8000/api/v1/health/` sem
credenciais dá 200 com as quatro chaves; com `docker compose stop db`, dá 503 com `"unavailable"`
em no máximo 4 s.

- [X] T016 [US2] Implementar o health (R7, [contracts/health.md](contracts/health.md)), com type hints:
  - `apps/core/health.py`: `banco_disponivel() -> bool` com `connection.ensure_connection()` seguido de `connection.is_usable()`, capturando `django.db.Error`; em falha, registra no logger `api.health` uma linha curta sem host, usuário, senha nem mensagem do driver. **Sem `cursor()`.**
  - `apps/core/views.py`: `HealthView(APIView)` com `authentication_classes = []`, `permission_classes = [AllowAny]` (única exceção permitida por P3 nesta spec) e `http_method_names = ["get"]`; devolve `{"status", "database", "environment", "version"}` com `database` de `banco_disponivel()`, `status` igual a `database`, `environment` de `settings.APP_ENV`, `version` de `settings.APP_VERSION`; 200 quando `"ok"`, 503 quando `"unavailable"` (corpo de saúde, não o envelope).
  - `apps/core/urls.py`: `path("health/", HealthView.as_view(), name="health")`.
  - Testes unitários em `apps/core/tests/test_health.py` (`APITestCase`): `test_banco_disponivel_retorna_true_com_postgresql_no_ar`; `test_banco_disponivel_retorna_false_quando_a_conexao_falha` (mock de `ensure_connection` levantando `OperationalError`); `test_banco_disponivel_retorna_false_quando_a_conexao_nao_e_utilizavel` (mock de `is_usable` devolvendo `False`); `test_banco_configurado_com_connect_timeout_de_3_segundos`.
  - Cobre: FR-008, FR-009, FR-010, FR-011, SC-002.
  - Commit: `feat(core): endpoint de saúde com verificação do banco`
- [X] T017 [US2] [compartilhado] Editar `config/urls.py`: `path("api/v1/", include("apps.core.urls"))`. Depende de T016.
  - Cobre: FR-008. Testes ponta a ponta em T018.
  - Commit: `build(config): rota api/v1/ para a app core`
- [X] T018 [US2] Acrescentar a `apps/core/tests/test_health.py` os testes ponta a ponta. Na docstring do módulo, registrar os casos de P2 que não se aplicam, com a justificativa do plan.md e do research.md R17: 400 N/A (o endpoint não recebe entrada), 409 N/A (sem regra de negócio), 401 substituído por "sem credenciais responde 200" (endpoint público por P3), 404 coberto pela rota sem barra final e pelos testes de rota inexistente de T015. Testes:
  - `test_health_sem_credenciais_retorna_200_com_exatamente_as_quatro_chaves`
  - `test_health_com_cabecalho_authorization_e_ignorado_e_retorna_200`
  - `test_health_com_banco_indisponivel_retorna_503_com_corpo_de_saude` (mock de `banco_disponivel`)
  - `test_health_503_nao_expoe_detalhes_internos` (mock de `ensure_connection` levantando `OperationalError` com host e senha falsos na mensagem; o corpo só tem as quatro chaves e nenhum desses textos)
  - `test_health_version_vale_dev_sem_app_version`
  - `test_health_version_reflete_app_version` (`override_settings(APP_VERSION="4f1c2ab")`)
  - `test_health_environment_reflete_staging` (`override_settings(APP_ENV="staging")`)
  - `test_health_metodos_diferentes_de_get_retornam_405_com_allow_get` (subTest POST, PUT, PATCH, DELETE, HEAD, OPTIONS; `assertEnvelope(response, 405, "method_not_allowed")` de `apps/core/tests/utils.py` (T015) em todos exceto no HEAD, que não tem corpo; cabeçalho `Allow: GET` e `X-Request-ID` em todos)
  - `test_health_sem_barra_final_retorna_404_sem_redirecionamento`
  - `test_health_traz_x_request_id_e_content_type_json`
  - `test_health_responde_em_menos_de_1_segundo_com_banco_disponivel` (`time.perf_counter`)
  - O limite de 4 s com banco indisponível (SC-002) é coberto por `test_banco_configurado_com_connect_timeout_de_3_segundos` (T016) e medido de verdade no passo 2 do quickstart (T031), porque simular um banco inalcançável no teste deixaria a suíte lenta e instável.
  - Cobre: FR-008 a FR-011, FR-014 (405), SC-002, SC-003 (405), SC-004.
  - Commit: `test(core): endpoint de saúde com 200, 503, 405 e casos de P2 não aplicáveis`

**Checkpoint**: US2 completa: `poetry run python manage.py runserver` + `curl` no health dá 200.

---

## Phase 5: User Story 1 - Subir o serviço completo com um comando (Priority: P1) 🎯 MVP

**Goal**: `cp .env.example .env && docker compose up --build` sobe banco e aplicação; a aplicação
espera o banco (1 s entre tentativas, até 60 s), aplica migrations e serve com gunicorn.

**Independent Test**: a partir de um clone limpo, copiar o `.env.example`, rodar o comando e
receber 200 em `GET /api/v1/health/` em menos de 5 minutos, sem nenhum outro passo manual.

- [X] T019 [US1] Implementar o comando `wait_for_db` (R11) em `apps/core/management/__init__.py` (vazio), `apps/core/management/commands/__init__.py` (vazio) e `apps/core/management/commands/wait_for_db.py`: opções `--interval` (padrão 1 s) e `--timeout` (padrão `settings.DB_WAIT_TIMEOUT`, 60 s; inteiro positivo); tenta `connection.ensure_connection()`; a cada falha fecha a conexão e registra no logger `api.startup` uma linha curta sem host nem senha; ao esgotar o prazo levanta `CommandError(f"O banco de dados não respondeu em {timeout} s.")`, e o Django sai com código 1. O prazo é medido com `time.monotonic()` (prazo final = início + `timeout`), **não** por contagem de tentativas: uma tentativa pode durar até 3 s por causa do `connect_timeout`, então contar tentativas de 1 s estouraria o prazo. Testes em `apps/core/tests/test_wait_for_db.py` (`APITestCase`, com `time.sleep` e `time.monotonic` simulados, cada teste em menos de 1 s):
  - `test_wait_for_db_com_banco_disponivel_termina_sem_esperar`
  - `test_wait_for_db_tenta_de_novo_a_cada_intervalo_ate_o_banco_responder`
  - `test_wait_for_db_esgota_o_prazo_e_levanta_command_error_com_a_mensagem_esperada`
  - `test_wait_for_db_usa_o_prazo_configurado_na_mensagem` (`DB_WAIT_TIMEOUT=3` → "O banco de dados não respondeu em 3 s.")
  - `test_wait_for_db_fecha_a_conexao_apos_cada_falha`
  - `test_wait_for_db_log_de_falha_nao_expoe_host_nem_senha`
  - Cobre: FR-004.
  - Commit: `feat(core): comando wait_for_db com nova tentativa a cada 1 s e prazo configurável`
- [X] T020 [US1] [compartilhado] Criar `docker/entrypoint.sh` em POSIX `sh` com `set -eu`: `python manage.py wait_for_db`, depois `python manage.py migrate --noinput`, depois `exec "$@"`. **Armadilha (Windows)**: o arquivo precisa ter fim de linha LF; conferir com `git ls-files --eol docker/entrypoint.sh` depois do `git add`. Se o Git converter para CRLF, parar e pedir confirmação antes de criar `.gitattributes`, que não está na tabela do plan.md. **Armadilha (bit de execução)**: este repositório tem `core.filemode=false` (Windows), então o Git não guarda o bit de execução do arquivo de forma confiável e o clone pode chegar sem ele. Não confiar no bit: o `Dockerfile` chama o script via `sh` (T021), sem `chmod` nem `git update-index --chmod`.
  - Cobre: FR-004, FR-001.
  - Commit: `build(docker): entrypoint com espera pelo banco e migrations`
- [X] T021 [US1] [compartilhado] Criar `Dockerfile` e `.dockerignore` (R12). `Dockerfile` em dois estágios a partir de `python:3.13-slim`, com `WORKDIR /app` nos dois: build instala Poetry 2.0.1 fixo, define `ENV POETRY_VIRTUALENVS_IN_PROJECT=true` (o venv nasce em `/app/.venv`) e roda `poetry install --only main --no-root`; o estágio final copia `/app/.venv` para o **mesmo** caminho `/app/.venv` (os scripts do venv guardam caminho absoluto), define `ENV PATH="/app/.venv/bin:$PATH"`, copia o código para `/app`, cria o usuário `app` (UID 1000) e roda com ele, define `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `ARG APP_VERSION=dev` + `ENV APP_VERSION=$APP_VERSION`, `ENV WEB_CONCURRENCY=2` (padrão do contrato; o gunicorn lê a variável sozinho e, sem ela, usaria 1 worker), `EXPOSE 8000`, `ENTRYPOINT ["sh", "docker/entrypoint.sh"]` (não depende do bit de execução; ver T020) e `CMD` em forma exec, sem `--workers` e sem `sh -c`: `["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--timeout", "30"]`, sem log de acesso. `.dockerignore` exclui `.env`, `.git`, `specs/`, `docs/`, `.venv`, caches (`__pycache__`, `.ruff_cache`), `.coverage` e `htmlcov/`. Depende de T020.
  - Cobre: FR-001, FR-003 (`.env` fora da imagem), FR-010 (`APP_VERSION` no build), SC-005. Verificação: `docker build --build-arg APP_VERSION=teste -t lacrei-consultas-api:local .` termina com sucesso, e `docker run --rm lacrei-consultas-api:local python -c "import django, rest_framework, gunicorn"` termina sem erro (o job `build` da CI não pega venv ou `PATH` errados; o teste de fumaça da imagem só entra na 005).
  - Commit: `build(docker): imagem em dois estágios com gunicorn e usuário sem privilégios`
- [X] T022 [US1] [compartilhado] Editar `docker-compose.yml`, acrescentando o serviço `web`: `build: .`; `env_file: .env`; `environment` sobrescrevendo `DJANGO_SETTINGS_MODULE=config.settings.development` e `POSTGRES_HOST=db`; `depends_on: db: condition: service_healthy`; porta `127.0.0.1:${WEB_HOST_PORT:-8000}:8000`. Depende de T021.
  - Cobre: FR-001, FR-004, SC-001. Verificação: `docker compose up --build` e `curl -i http://localhost:8000/api/v1/health/` dá 200 com `X-Request-ID`.
  - Commit: `build(docker): serviço web no docker-compose`

**Checkpoint**: MVP pronto: o serviço sobe com um comando e responde no health.

---

## Phase 6: User Story 4 - Verificação automática de cada alteração (Priority: P3)

**Goal**: todo push e PR roda lint, formatação, testes com cobertura ≥ 70% contra PostgreSQL e
build da imagem; qualquer falha reprova.

**Independent Test**: PR com erro de lint, teste quebrado ou Dockerfile inválido reprova o job
correspondente; corrigido, fica verde.

- [X] T023 [US4] [compartilhado] Criar `.github/workflows/ci.yml` conforme [contracts/ci.md](contracts/ci.md) e R14: disparo em `push` (todas as branches) e `pull_request`; `permissions: contents: read`; `concurrency` por branch com `cancel-in-progress: true`; três jobs independentes:
  - `lint`: Python 3.13, Poetry 2.0.1, `poetry install`, `poetry run ruff check .` e `poetry run ruff format --check .`.
  - `test`: `services: postgres` com `postgres:17-alpine`, `--health-cmd pg_isready` e porta 5432; `env` do job com `POSTGRES_*`, `POSTGRES_HOST=localhost`, `APP_ENV=development` e `DJANGO_SECRET_KEY` descartável gerada na própria execução (nenhum segredo do repositório); `poetry install`; `poetry run coverage run manage.py test` e `poetry run coverage report` (reprova abaixo de `fail_under = 70`).
  - `build`: `docker build --build-arg APP_VERSION=${{ github.sha }} .`, sem login e sem push.
  - `actions/checkout` e `actions/setup-python` na versão maior estável vigente; cache do Poetry pela hash do `poetry.lock`.
  - Cobre: FR-020, FR-021, FR-022, SC-006. Verificação: `git push -u origin 001-fundacao` e os três jobs verdes (`gh run watch`).
  - Commit: `ci(fundacao): lint, testes com cobertura no PostgreSQL e build da imagem`
- [X] T024 [US4] Validar a reprovação (SC-006, quickstart passo 5): numa branch temporária criada a partir de `001-fundacao` (ex.: `tmp-001-ci-reprova`), abrir um PR de rascunho e, em commits separados, introduzir um import não usado, um teste que falha e um erro de sintaxe no `Dockerfile`; conferir que reprovam `lint`, `test` e `build`, respectivamente. Registrar os links das execuções para a descrição do PR (T034). Depois, fechar o PR sem merge e pedir confirmação antes de apagar a branch temporária (exclusão exige confirmação). Nada disso entra na branch `001-fundacao`.
  - Cobre: FR-020, FR-021, SC-006. Sem commit na `001-fundacao`.

**Checkpoint**: CI ativa e comprovadamente reprovando nos três tipos de falha.

---

## Phase 7: Polish, documentação e entrega

**Purpose**: cobertura, README, ADRs, registro de decisões, validação ponta a ponta, converge e PR.

- [X] T025 Conferir a cobertura: `poetry run coverage run manage.py test && poetry run coverage report`. Exigido ≥ 70% (reprova abaixo); meta 85%. Se estiver abaixo de 85%, usar o `show_missing` para acrescentar testes de comportamento que faltam em `apps/core/tests/` (nunca baixar `fail_under`, nunca excluir código do relatório para subir o número). Anotar o percentual final para o PR.
  - Cobre: FR-021, SC-007.
  - Commit (só se houver testes novos): `test(core): amplia cobertura da fundação para NN%`
- [X] T026 Criar `README.md` (FR-007), em português, para quem nunca viu o projeto: o que é o serviço e o que esta versão entrega; pré-requisitos (Git e Docker com `docker compose` v2; Python 3.13 e Poetry 2 só para rodar testes fora do contêiner; portas 8000 e 5432 livres ou alteradas no `.env`); subida com um passo e um comando (`cp .env.example .env` e `docker compose up --build`), tempo esperado (menos de 5 min, sem contar a instalação dos pré-requisitos); tabela de variáveis (nome, para quê, padrão, obrigatória em produção), apontando para o `.env.example`; como conferir a saúde (`curl` do 200 e do 503 com `docker compose stop db`, com o corpo esperado); exemplos de erro no envelope e uso do `X-Request-ID`; comandos de teste e cobertura (`docker compose up -d db`, `poetry install`, `poetry run coverage run manage.py test && poetry run coverage report`) e de lint e formatação (`poetry run ruff check .`, `poetry run ruff format --check .`); o que a CI verifica; links para `docs/ROADMAP.md`, `docs/DECISOES_E_ERROS.md` e `docs/adr/`.
  - Cobre: FR-007, FR-001, SC-001.
  - Commit: `docs(fundacao): README com subida, variáveis, saúde, testes e lint`
- [X] T027 Escrever os ADRs de configuração seguindo `docs/adr/0000-modelo.md` (Status "aceita", Data, Spec `001-fundacao`; Contexto, Opções consideradas, Decisão, Do que abrimos mão preenchida com custos concretos e mitigação, Quando revisitar; no máximo uma página cada) e acrescentar as três linhas no índice de `docs/DECISOES_E_ERROS.md`:
  - `docs/adr/0001-settings-por-ambiente-e-debug-desligado.md` (R2, R3; em "Do que abrimos mão", a exceção do Ruff F403/F405 em `config/settings/*.py` que o `from .base import *` exige, única do projeto)
  - `docs/adr/0002-variaveis-de-ambiente-com-leitor-proprio.md` (R4, R5)
  - `docs/adr/0003-codigos-de-ambiente-e-versao-no-build.md` (R6)
  - Cobre: P7 (documentação viva).
  - Commit: `docs(adr): ADRs 0001 a 0003 de configuração`
- [X] T028 Escrever os ADRs de respostas da API, no mesmo modelo, e as três linhas no índice de `docs/DECISOES_E_ERROS.md`:
  - `docs/adr/0004-envelope-de-erro-unico.md` (R8, incluindo `APPEND_SLASH = False`)
  - `docs/adr/0005-identificador-da-requisicao-uuid4.md` (R9)
  - `docs/adr/0006-health-sem-sql-proprio-e-503-com-corpo-de-saude.md` (R7, citando a emenda 1.1.0 de P4 e, em "Do que abrimos mão": o risco aceito de servidor que aceita conexão mas não responde, não coberto pelo `connect_timeout` de 3 s; e o fato de a libpq aplicar o `connect_timeout` **por endereço**, então um host de banco que resolve para vários IPs pode fazer o 503 passar de 4 s)
  - Cobre: P7.
  - Commit: `docs(adr): ADRs 0004 a 0006 de respostas da API`
- [X] T029 Escrever os ADRs de infraestrutura, no mesmo modelo, e as três linhas no índice de `docs/DECISOES_E_ERROS.md`:
  - `docs/adr/0007-espera-pelo-banco-e-migrations-no-entrypoint.md` (R11; revisitar na 005 com mais de uma instância)
  - `docs/adr/0008-gunicorn-e-imagem-em-dois-estagios.md` (R12, incluindo a decisão de chamar o entrypoint com `ENTRYPOINT ["sh", "docker/entrypoint.sh"]` porque `core.filemode=false` neste repositório torna o bit de execução não confiável (T020), e o `CMD` em forma exec sem `--workers`, com `WEB_CONCURRENCY` lido pelo gunicorn)
  - `docs/adr/0009-postgresql-17-em-todos-os-ambientes.md` (R1, R13)
  - Cobre: P7.
  - Commit: `docs(adr): ADRs 0007 a 0009 de infraestrutura`
- [X] T030 Atualizar `docs/DECISOES_E_ERROS.md` (P7, P8):
  - Seção "Dependências adicionadas": as 6 linhas da tabela do plan.md (`django ~5.2.20`, `djangorestframework ~3.18.3`, `psycopg[binary] ~3.3.10`, `gunicorn ~27.0.1`, `ruff 0.17.6`, `coverage ~7.18.0`), com a justificativa de cada uma e a spec 001.
  - Seção "Melhorias propostas", seguindo a numeração existente (M-003 em diante): risco aceito do health (R7), com `statement_timeout` por conexão como opção; schema OpenAPI cobrindo o health e as respostas de erro desta spec (pendência da 005, P7); tirar as migrations do entrypoint do contêiner quando houver deploy com mais de uma instância (pendência da 005, R11).
  - Seção "Erros encontrados": uma entrada E-NNN para cada erro relevante encontrado durante a implementação desta spec (se houver), no modelo do arquivo.
  - Cobre: P7 (erros e melhorias registrados no mesmo PR), P8 (toda dependência nova justificada).
  - Commit: `docs(fundacao): dependências, melhorias e erros da spec 001 em DECISOES_E_ERROS`
- [X] T031 Validar ponta a ponta pelo [quickstart.md](quickstart.md), passos 1 a 6, a partir de um clone limpo da branch em outra pasta (`git clone -b 001-fundacao <origem> <pasta-temporária>`): (1) subida com um comando em menos de 5 min; (2) health 200 em menos de 1 s, e 503 em no máximo 4 s com `docker compose stop db` (nunca `down -v`); depois, para exercitar o `connect_timeout` de 3 s, `docker compose pause db`, `curl -i -w "\ntempo: %{time_total}s\n" http://localhost:8000/api/v1/health/` e `docker compose unpause db` (esperado: 503 em cerca de 3 s e no máximo 4 s); (3) 404, 405, `X-Request-ID` válido e inválido; (4) lint, testes e cobertura locais; (5) já coberto por T023/T024, então só conferir que a última execução da CI na branch está verde; (6) `git ls-files` sem `.env`, settings de produção sem variáveis falhando só com os nomes, `DB_WAIT_TIMEOUT=3` com o banco parado saindo com código diferente de zero. Anotar tempos e resultados para o PR. Qualquer divergência vira correção numa tarefa nova, com commit próprio, antes de seguir.
  - Cobre: SC-001, SC-002, SC-005, FR-001 a FR-005, FR-008 a FR-019 (conferência manual). Sem commit, salvo correções.
- [X] T035 [US2] [compartilhado] Correção encontrada em T031: com `docker compose stop db`, o 503 do health levou 9,1 s (SC-002 exige no máximo 4 s), porque o nome `db` some do DNS do Docker e a resolução falhava só depois de cerca de 8 s, antes de o `connect_timeout` de 3 s começar a contar. Acrescentar ao serviço `web` do `docker-compose.yml` `dns_opt: [timeout:1, attempts:1]` (falha de DNS em cerca de 1 s; pior caso 1 s + 3 s = 4 s). Registrar no ADR 0006 e em `docs/DECISOES_E_ERROS.md` (E-003).
  - Cobre: SC-002, FR-009. Verificação: refazer o passo 2 do quickstart com `stop` e com `pause`.
  - Commit: `fix(docker): limita a resolução de DNS do web para o 503 do health caber em 4 s`
- [X] T032 Rodar `/speckit-converge` para conferir o código contra spec.md, plan.md e tasks.md. Se ele acrescentar tarefas a este arquivo, implementá-las (uma por commit, com lint e testes) antes de seguir.
  - Commit: só o que o converge gerar.
- [X] T033 Preparar e abrir o PR: `git fetch origin && git rebase origin/main` (sem force push na `main`; na branch da spec, `git push --force-with-lease` só se o rebase reescrever commits já enviados), CI verde, e `gh pr create --base main --head 001-fundacao` com título `feat(fundacao): fundação do serviço de consultas (spec 001)` e descrição com:
  - **O que mudou**: projeto Django 5.2 + DRF, settings por ambiente, health, envelope de erro, `X-Request-ID`, `wait_for_db`, Docker/compose, CI; lista dos ADRs 0001–0009; nenhum modelo de domínio.
  - **Como testar (curl)**: `cp .env.example .env && docker compose up --build`; `curl -i http://localhost:8000/api/v1/health/` (200); `docker compose stop db` + mesmo `curl` (503) + `docker compose start db`; `curl -i http://localhost:8000/api/v1/nao-existe/` (404); `curl -i -X POST http://localhost:8000/api/v1/health/` (405); `curl -i -H "X-Request-ID: avaliacao-001" http://localhost:8000/api/v1/nao-existe/`; testes com `poetry run coverage run manage.py test && poetry run coverage report`.
  - **Checklist da Definição de Pronto** (da constituição e do AGENTS.md): emenda de P4 presente; `ruff check` e `ruff format --check` sem erros; todos os testes passando contra PostgreSQL; cobertura ≥ 70% (informar o valor; meta 85%); CI verde nos jobs `lint`, `test` e `build`, com os links de reprovação de T024; nenhum segredo versionado; README atualizado; ADRs 0001–0009 com "Do que abrimos mão" preenchido e índice atualizado; `DECISOES_E_ERROS.md` com dependências, melhorias e erros; quickstart 1–6 validado (T031); `/speckit-converge` sem pendências (T032); `docs/ROADMAP.md` em "em revisão" (T034); nada fora do escopo da spec.
  - Rodapé do PR com a atribuição do agente.
  - Sem commit.
- [X] T034 Atualizar `docs/ROADMAP.md`: linha `001-fundacao` com status "em revisão" e coluna "Branch / PR" com `001-fundacao` e o link do PR aberto em T033; `git push` para atualizar o PR.
  - Commit: `docs(roadmap): spec 001 em revisão`

---

## Dependencies & Execution Order

### Phase Dependencies

- **T001 (gate)** bloqueia tudo. Sem a emenda de P4, nenhuma outra tarefa começa.
- **Setup (Phase 1)**: T002 e T005 são livres entre si; T003 → T004; T005 → T006.
- **Foundational (Phase 2)**: depende de T003, T004 e T006. Ordem: T007 → T008 → T009.
- **US3 (Phase 3)**: depende da Phase 2. T010 → T011 → T012; T013 → T014 → T015. T013 usa `get_request_id()` de T010, então T010 vem antes de T013.
- **US2 (Phase 4)**: depende de US3 (o 405 do health usa o envelope de T013/T014). T016 → T017 → T018.
- **US1 (Phase 5)**: depende de US2 (o teste independente usa o health). T019 → T020 → T021 → T022.
- **US4 (Phase 6)**: depende de US1 (o job `build` precisa do `Dockerfile` de T021). T023 → T024.
- **Polish (Phase 7)**: T025 depois de todo o código; T026–T030 depois de T025; T031 depois de T026–T030; T032 depois de T031; T033 depois de T032; T034 depois de T033.

### User Story Dependencies

- **US3 (P2)**: depende só da fundação; testável sozinha com rota inexistente e URLconf de teste.
- **US2 (P2)**: depende de US3 para o formato do 405.
- **US1 (P1)**: depende de US2, porque o critério "o serviço responde" é conferido no health.
- **US4 (P3)**: depende de US1 para o job de build.

### Dentro de cada história

- Código de app com seus testes unitários → ligação em arquivo compartilhado (commit separado) →
  testes ponta a ponta. Cada commit deixa lint e testes passando.

### Parallel Opportunities

Como só um agente implementa por vez, [P] aqui significa apenas "ordem livre":

- T002 (`docs/ROADMAP.md`) e T005 (`.env.example`): independentes de T003/T004. São as únicas
  tarefas [P].
- Phase 7 não tem [P]: T026 depende de T025 (cobertura conferida) e os ADRs (T027–T029) e T030
  editam o mesmo `docs/DECISOES_E_ERROS.md`. A ordem T026 → T030 é a recomendada.

---

## Parallel Example: Setup

```text
# Depois do gate T001, em qualquer ordem:
Task: "T002 Atualizar docs/ROADMAP.md para em implementação"
Task: "T005 Criar .env.example com todas as variáveis documentadas"
```

## Documentação (sequencial)

```text
# Depois de T025, uma por vez, nesta ordem:
Task: "T026 Criar README.md"
Task: "T027 ADRs 0001 a 0003"
Task: "T028 ADRs 0004 a 0006"
Task: "T029 ADRs 0007 a 0009"
Task: "T030 Dependências, melhorias e erros em DECISOES_E_ERROS.md"
```

---

## Implementation Strategy

### MVP (até a US1)

1. T001 (gate) → Phase 1 → Phase 2.
2. Phase 3 (US3) e Phase 4 (US2): contrato de erro e health, pré-requisitos técnicos do MVP.
3. Phase 5 (US1): **parar e validar** com `cp .env.example .env && docker compose up --build` e
   `curl` no health. Esse é o MVP avaliável.

### Entrega incremental

1. Fundação pronta → US3 (erros) → US2 (health) → US1 (um comando) → US4 (CI) → documentação.
2. Cada história termina num checkpoint testável, e cada tarefa num commit verde. Uma sessão
   interrompida perde no máximo uma tarefa (AGENTS.md: revezamento com handoff).

---

## Rastreabilidade

### Requisitos funcionais

| Requisito | Tarefas |
| --- | --- |
| FR-001 Subida com um comando | T006, T020, T021, T022, T026, T031 |
| FR-002 `.env.example` completo e funcional | T005, T031 |
| FR-003 Nenhum segredo versionado | T005, T021, T031 |
| FR-004 Espera pelo banco (1 s, 60 s, saída ≠ 0) | T019, T020, T022, T031 |
| FR-005 Produção recusa iniciar sem configuração | T007, T009, T031 |
| FR-006 Produção com `DEBUG` desligado e hosts explícitos | T007, T009 |
| FR-007 README | T026 |
| FR-008 Health público, só GET | T016, T017, T018 |
| FR-009 Quatro chaves, 200/503, 3 s | T007, T016, T018 |
| FR-010 `environment` e `version` ("dev") | T007, T009, T016, T018, T021 |
| FR-011 Health sem detalhes internos | T016, T018 |
| FR-012 Toda resposta em JSON | T007, T013, T014, T015 |
| FR-013 Formato padrão do erro | T013, T015 |
| FR-014 404, 405 e 500 no formato padrão | T013, T014, T015, T018 |
| FR-015 Sem stack trace, SQL ou caminhos | T013, T015, T018 |
| FR-016 Falha registrada com request id, sem dados pessoais | T011, T013, T015 |
| FR-017 Identificador em cabeçalho em toda resposta | T010, T011, T012, T015 |
| FR-018 Reaproveita válido, gera UUID4 se ausente/inválido | T010, T012 |
| FR-019 Identificador nos logs | T010, T011, T015 |
| FR-020 CI em push e PR (estilo, formato, testes, build) | T023, T024 |
| FR-021 CI reprova em qualquer falha e abaixo de 70% | T003, T023, T024, T025 |
| FR-022 Testes no PostgreSQL | T006, T007, T008, T009, T023 |

### Critérios de sucesso

| Critério | Tarefas |
| --- | --- |
| SC-001 Serviço no ar em < 5 min com 1 passo e 1 comando | T022, T026, T031 |
| SC-002 Health < 1 s (banco ok) e ≤ 4 s (banco fora) | T007, T016, T018, T031 |
| SC-003 100% dos 404/405/500 no formato com request id | T015, T018 |
| SC-004 0 respostas de erro com stack trace, SQL ou caminho | T015, T018 |
| SC-005 0 segredos versionados | T005, T021, T031 |
| SC-006 CI em todos os pushes/PRs e reprova as quebras | T023, T024 |
| SC-007 Cobertura ≥ 70% (meta 85%) | T003, T025 |

Nenhum requisito ou critério ficou sem tarefa. T018 aparece em FR-015 e SC-004 porque o 405 do
health é conferido com o `assertEnvelope` de T015, que verifica a ausência de stack trace, SQL e
caminhos.

### Documentação obrigatória

| Item | Tarefa |
| --- | --- |
| Gate da emenda de P4 | T001 |
| ROADMAP "em implementação" / "em revisão" | T002 / T034 |
| README (FR-007) | T026 |
| ADRs 0001–0003 / 0004–0006 / 0007–0009 + índice | T027 / T028 / T029 |
| Dependências, melhorias (R7, OpenAPI, migrations) e erros em `DECISOES_E_ERROS.md` | T030 |
| Quickstart 1–6 | T024 (passo 5), T031 |
| `/speckit-converge` | T032 |
| PR com o que mudou, curl e Definição de Pronto | T033 |

---

## Notes

- Testes do health que não se aplicam (400, 409) e o 401 trocado por "sem credenciais responde
  200" estão justificados na docstring de `test_health.py` (T018), conforme plan.md e R17.
- Arquivo compartilhado nunca vai no mesmo commit que código de app. Por isso o padrão
  "código + testes unitários → ligação → testes ponta a ponta" aparece em US3 e US2.
- Ao passar o bastão, parar ao fim de uma tarefa concluída, atualizar
  `specs/001-fundacao/handoff.md` (modelo no AGENTS.md) citando os arquivos compartilhados
  alterados e fazer o commit `chore(handoff): 001-fundacao após tarefa TNNN`.
