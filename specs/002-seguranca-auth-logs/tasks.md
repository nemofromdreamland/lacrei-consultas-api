---

description: "Lista de tarefas da spec 002-seguranca-auth-logs"
---

# Tasks: Segurança, autenticação e logs

**Input**: documentos de design em `specs/002-seguranca-auth-logs/` (spec.md, plan.md,
research.md, data-model.md, contracts/, quickstart.md)

**Prerequisites**: constituição 1.2.0 (P3 com a exceção da senha, commit `de7e86b`) e
`/speckit-analyze` sem achados CRITICAL (constituição, Fluxo de Desenvolvimento). Banco no ar
(`docker compose up -d db`).

**Tests**: obrigatórios (constituição P2). Toda tarefa de código traz seus testes `APITestCase` em
`apps/core/tests/`, um teste por comportamento, com nome que descreve o comportamento, sempre
contra PostgreSQL (nunca SQLite).

**Organization**: as fases seguem a "Ordem sugerida de implementação" do [plan.md](plan.md):
setup → fundação (`config/env.py`) → US2 (logs) → US5 (texto) → US1 (autenticação) → US3
(limites) → US4 (CORS) → US6 (produção) → documentação e entrega. A ordem difere da prioridade
da spec (US1 é P1 como US2) porque os logs são a base que registra tudo o que vem depois
(inclusive as falhas de autenticação) e a regra de texto é usada pelo serializer do pedido de
token.

## Formato: `[ID] [P?] [Story] [compartilhado?] Descrição`

- **[P]**: não depende de nenhuma tarefa incompleta e toca arquivos que nenhuma outra tarefa
  aberta toca. Mesmo assim, só um agente implementa por vez (AGENTS.md); o [P] só indica que a
  ordem entre essas tarefas é livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[compartilhado]**: cria ou edita arquivo compartilhado (`pyproject.toml`, `poetry.lock`,
  `config/**`, `.env.example`, `.github/workflows/**`). Sempre em commit separado do código de
  app e citado no handoff. Só os arquivos da tabela "Arquivos compartilhados" do plan.md;
  `Dockerfile`, `docker-compose.yml`, `docker/**` e `config/urls.py` **não** são previstos e
  exigem confirmação.

## Regras que valem para todas as tarefas

- **Uma tarefa = um assunto = um commit** em Conventional Commits com escopo, usando a mensagem
  sugerida, com o rodapé de coautoria do agente. Marque a tarefa como `[X]` neste arquivo no
  mesmo commit.
- **Antes de cada commit**: `poetry run ruff check .`, `poetry run ruff format --check .` e
  `poetry run python manage.py test apps.core`, com o banco no ar. **Todo commit deixa a suíte
  inteira verde**, inclusive os commits de arquivo compartilhado.
- **Dependências**: só as 2 do plan.md, só com `poetry add` (nunca editar `poetry.lock` à mão).
- **Fora de escopo** (não implementar): rotas de domínio (profissionais, consultas), cadastro
  público, logout, revogação/blacklist de token (M-001), `GET /auth/me/`, Redis ou cache
  compartilhado, drf-spectacular/OpenAPI, mudanças em `Dockerfile`/compose/entrypoint, log do
  gunicorn em JSON, webhook da Asaas.
- **Proibido**: `raw()`, `extra()`, `cursor()`, SQL em string; `AllowAny` novo (as views de token
  herdam `permission_classes = ()` do simplejwt; o health já existe);
  `CORS_ALLOW_ALL_ORIGINS`, `CORS_ALLOWED_ORIGIN_REGEXES` ou `*`; `SILENCED_SYSTEM_CHECKS`;
  segredo no código; `# noqa` sem justificativa; logar corpo, `Authorization`, cookie, senha,
  token, query string, nome de usuário, id da conta ou dado pessoal.
- Mensagens para pessoas em português do Brasil com linguagem neutra; códigos e chaves de log em
  inglês.

## Armadilhas conhecidas (do handoff e da pesquisa)

1. **500 do simplejwt com conta apagada**: `TokenRefreshSerializer` 5.5.1 faz
   `User.objects.get(...)` sem tratar `DoesNotExist`. Corrigido no `RenovarTokenSerializer`
   (T013), nunca no handler de exceções (R3).
2. **Taxas de limite lidas na importação**: `SimpleRateThrottle.THROTTLE_RATES` é fixado quando o
   DRF é importado; `override_settings(REST_FRAMEWORK=...)` não muda as taxas. Nos testes:
   `mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", {...})` + `cache.clear()` (T018).
3. **Contagem acumulada entre testes**: com o limite global ligado e o `LocMemCache`, a suíte
   inteira somaria requisições anônimas e passaria de 60/hora. `config/settings/test.py` usa
   `DummyCache` (nunca limita) e só `test_limites.py` liga o `LocMemCache` com
   `override_settings(CACHES=...)` (T017, T018).
4. **`--fail-level WARNING`**: sem a opção, `check --deploy` sai com 0 mesmo com alertas. Toda
   checagem (local e CI) usa a opção (T023, T025).
5. **Health sem autenticação nem limite**: `authentication_classes = []` já existe e precisa
   ficar (com JWT global, um token inválido daria 401 no health); `throttle_classes = []` entra
   em T018 (FR-011).
6. **Views de teste da 001 com `Authorization`**: `test_log_da_falha_nao_contem_corpo_nem_authorization`
   envia `Bearer token-secreto-456` à view DRF `falha-drf/`. Com JWT global, ela responderia 401
   em vez de 500 e o teste quebraria. As views de `urls_falha.py` ficam isentas de autenticação
   antes de ligar o JWT (T011).
7. **Expressão de HTML**: R6 cita `<\s*[A-Za-z!/?]`, que recusaria `a < b` (o `\s*` aceita o
   espaço antes do `b`). O contrato [texto.md](contracts/texto.md) exige aceitar `a < b`; use
   `<[A-Za-z!/?]` (sem `\s*`), que é também o que o navegador reconhece como início de tag (T010).

---

## Phase 1: Setup

**Purpose**: status do roadmap e dependências novas.

- [X] T001 Atualizar `docs/ROADMAP.md`: linha `002-seguranca-auth-logs` com status "em implementação" (coluna "Branch / PR" continua `002-seguranca-auth-logs`). Antes, confirmar que a constituição está na 1.2.0 (P3 com a exceção da senha) e que o `/speckit-analyze` rodou sem achados CRITICAL; se faltar algo, PARAR e avisar.
  - Cobre: regra do `docs/ROADMAP.md` ("em implementação" ao começar o `/speckit-implement`).
  - Commit: `docs(roadmap): spec 002 em implementação`
- [X] T002 [compartilhado] Adicionar as dependências com `poetry add "djangorestframework-simplejwt@~5.5.1" "django-cors-headers@~4.9.0"` (grupo main). Não mexer em `INSTALLED_APPS` ainda (entra em T012 e T019). Conferir que `pyjwt` veio como transitiva e que `poetry check` passa.
  - Cobre: plan.md (Dependências), P8. Verificação: `poetry run python -c "import rest_framework_simplejwt, corsheaders"` e suíte verde.
  - Commit: `build(deps): djangorestframework-simplejwt e django-cors-headers`

**Checkpoint**: bibliotecas instaladas, comportamento igual ao da 001.

---

## Phase 2: Foundational (validação das variáveis novas)

**Purpose**: helpers de `config/env.py` usados pelas settings de auth, limites, CORS e produção.

**⚠️ CRITICAL**: T012, T017, T019 e T023 dependem desta fase.

- [X] T003 [compartilhado] Acrescentar a `config/env.py` (com type hints e docstring de uma linha cada), sem mudar os helpers existentes:
  - `env_positive_int(name: str, default: int, *, minimo: int = 1) -> int`: usa `env_int`; valor menor que `minimo` levanta `ImproperlyConfigured(f"{name} deve ser um número inteiro maior ou igual a {minimo}.")`. Usado com `minimo=1` para `JWT_ACCESS_TOKEN_MINUTES`, `JWT_REFRESH_TOKEN_HOURS` e `DJANGO_SECURE_HSTS_SECONDS`, e `minimo=0` para `THROTTLE_NUM_PROXIES`.
  - `env_rate(name: str, default: str) -> str`: aceita só `^[1-9][0-9]*/(s|sec|m|min|h|hour|d|day)$` (o DRF aceita qualquer palavra que comece com s/m/h/d; aqui a lista é fechada, como em [contracts/limites.md](contracts/limites.md)); senão `ImproperlyConfigured(f"{name} deve ter o formato <número>/<unidade>, com unidade s, sec, m, min, h, hour, d ou day.")`. A mensagem não repete o valor.
  - `env_origins(name: str = "CORS_ALLOWED_ORIGINS") -> list[str]`: usa `env_list`; vazio → `[]`. Qualquer item que contenha `*` → `ImproperlyConfigured("CORS_ALLOWED_ORIGINS não aceita '*'. Liste as origens.")` (texto do contrato [cors.md](contracts/cors.md)). Cada item é validado com `urllib.parse.urlsplit`: esquema `http` ou `https`, `netloc` não vazio e sem `@`, `path`, `query` e `fragment` vazios (barra final conta como caminho); senão `ImproperlyConfigured(f"{name} tem uma origem inválida: '{item}'. Use esquema://host[:porta], sem caminho nem barra final.")`.
  - Cobre: FR-010, FR-013 (validação), contrato configuracao.md ("Valor inválido: o serviço se recusa a iniciar"). Testes em T004 (commit separado; **T003 só está pronta junto com T004**, P2).
  - Commit: `build(config): validação de inteiros positivos, taxas de limite e origens CORS`
- [X] T004 Acrescentar a `apps/core/tests/test_configuracao.py` (com `mock.patch.dict(os.environ, {...})`), um teste por comportamento:
  - `test_env_positive_int_usa_padrao_quando_ausente`, `test_env_positive_int_recusa_zero_e_negativo`, `test_env_positive_int_aceita_zero_com_minimo_zero`, `test_env_positive_int_recusa_texto`
  - `test_env_rate_aceita_unidades_do_contrato` (subTest com `5/min`, `60/hour`, `1000/day`, `10/s`, `3/m`, `2/h`, `1/d`, `7/sec`), `test_env_rate_recusa_formato_invalido` (subTest com `5`, `5/minuto`, `0/min`, `-1/min`, `abc/min`, `5/min/x`, `5 /min`) com a mensagem citando o nome da variável e sem o valor
  - `test_env_origins_vazio_retorna_lista_vazia`, `test_env_origins_aceita_lista_valida` (`https://app.lacrei.org,http://localhost:3000`), `test_env_origins_recusa_asterisco_sozinho_ou_na_lista`, `test_env_origins_recusa_sem_esquema_com_barra_final_com_caminho_query_ou_fragmento` (subTest; a mensagem cita o valor inválido)
  - Cobre: FR-010, FR-013, US4-AS4 (recusa de `*` na validação).
  - Commit: `test(config): helpers de validação das variáveis da spec 002`

**Checkpoint**: helpers prontos e testados; nenhuma setting nova usa-os ainda.

---

## Phase 3: User Story 2 - Rastrear cada acesso sem expor dados pessoais (Priority: P1)

**Goal**: todo registro sai em JSON de uma linha, com lista fechada de chaves e exceção sem
mensagem (M-006); um registro de acesso por requisição.

**Independent Test**: requisições de sucesso, de erro e de falha inesperada geram exatamente um
registro `api.access` cada, com `request_id` igual ao da resposta, e nenhum registro contém corpo,
`Authorization`, query string ou a mensagem da exceção com dado pessoal.

- [X] T005 [US2] Implementar `JsonFormatter(logging.Formatter)` em `apps/core/logging.py` ([R9](research.md#r9-logs-estruturados-em-json-adr), [contracts/logs.md](contracts/logs.md)), mantendo o `RequestIdFilter`:
  - Uma linha JSON (`json.dumps(..., ensure_ascii=False)`) com as chaves fixas `timestamp` (UTC, `YYYY-MM-DDTHH:MM:SS.mmmZ`, de `record.created`), `level` (`record.levelname`), `logger` (`record.name`), `message` (`record.getMessage()`), `request_id` (`getattr(record, "request_id", None)` ou `get_request_id()`, `"-"` fora de requisição).
  - Extras só da lista permitida `CAMPOS_EXTRAS = ("method", "path", "status", "duration_ms")`, e só quando presentes no registro; qualquer outro atributo do `extra=` é ignorado.
  - Com `record.exc_info`: chave `exception` = `{"type": <módulo.Classe>, "stack": [<"arquivo:linha em função">, ...], "causes": [<módulo.Classe>, ...]}`. `stack` vem de `traceback.extract_tb(tb)` usando só `filename`, `lineno` e `name` (nunca `line` nem valores de variáveis); `filename` relativo à raiz do projeto (`settings.BASE_DIR`) quando estiver dentro dela, senão a parte depois de `site-packages/`, senão só o nome do arquivo. `causes` percorre `__cause__` e depois `__context__` (sem repetir, no máximo 5). **A mensagem da exceção (`str(exc)`) nunca aparece.** `exc_text` e `stack_info` são descartados.
  - Testes novos em `apps/core/tests/test_logs.py` (formatando `logging.LogRecord` criados no teste): `test_formatter_gera_uma_linha_json_com_as_chaves_fixas`, `test_formatter_timestamp_em_utc_com_milissegundos`, `test_formatter_request_id_traco_fora_de_requisicao`, `test_formatter_inclui_extras_da_lista_permitida`, `test_formatter_descarta_extra_fora_da_lista` (ex.: `extra={"username": "ana", "body": "x"}`), `test_formatter_preserva_acentos_sem_escapar`, `test_formatter_excecao_traz_tipo_pilha_e_causas`, `test_formatter_excecao_nao_traz_mensagem_com_dado_pessoal` (M-006: `ValueError("pessoa@exemplo.com")` encadeada em `RuntimeError("cpf 123")`; nem o e-mail nem o CPF nem o texto das linhas de código aparecem), `test_formatter_descarta_stack_info`.
  - Cobre: FR-019 (formato), FR-020, FR-021, FR-022 (M-006), SC-003.
  - Commit: `feat(core): formatter JSON com lista fechada de campos e exceção sem mensagem`
- [X] T006 [compartilhado] Em `config/settings/base.py`, `LOGGING`: trocar o formatter `texto` por `"json": {"()": "apps.core.logging.JsonFormatter"}` e apontar o handler `console` para ele (filtro `request_id` mantido). Loggers continuam `api` (INFO; cobre `api.access`, `api.auth`, `api.errors` por propagação, sem entradas próprias para não duplicar), `django` (INFO) e `django.request` (ERROR). `config/settings/test.py` continua trocando o console por `NullHandler` (não editar). Depende de T005.
  - Cobre: FR-019, FR-020. Verificação: `poetry run python -c "import django, os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development'); django.setup(); import logging; logging.getLogger('api.teste').warning('olá')"` imprime uma linha JSON; suíte verde.
  - Commit: `build(config): logs em JSON no console`
- [X] T007 [US2] Implementar `AccessLogMiddleware` em `apps/core/middleware.py` ([R10](research.md#r10-log-de-acesso)): mede com `time.perf_counter()` em volta de `get_response`; registra em `logging.getLogger("api.access")` a mensagem fixa "Requisição atendida." com `extra={"method": request.method, "path": request.path[:512], "status": response.status_code, "duration_ms": int(...)}`; nível `INFO` (< 400), `WARNING` (400–499), `ERROR` (≥ 500). Nada do corpo, cabeçalhos, query string ou usuário. Testes unitários em `apps/core/tests/test_logs.py` chamando o middleware direto com `RequestFactory` e um `get_response` falso: `test_access_log_registra_metodo_caminho_status_e_duracao`, `test_access_log_caminho_sem_query_string`, `test_access_log_corta_caminho_em_512_caracteres`, `test_access_log_nivel_conforme_status` (subTest 200/301/404/429/500), `test_access_log_nao_registra_usuario_nem_cabecalhos`.
  - Cobre: FR-019, FR-021, US2-AS1, US2-AS5.
  - Commit: `feat(core): middleware de log de acesso`
- [X] T008 [compartilhado] Em `config/settings/base.py`, `MIDDLEWARE`: inserir `"apps.core.middleware.AccessLogMiddleware"` logo depois do `RequestIdMiddleware` (posição 2 de [contracts/configuracao.md](contracts/configuracao.md#ordem-dos-middlewares)). Depende de T007.
  - Cobre: FR-019. Verificação: suíte verde.
  - Commit: `build(config): log de acesso ligado logo após o identificador da requisição`
- [X] T009 [US2] Testes ponta a ponta de logs em `apps/core/tests/test_logs.py`, com um handler de captura novo em `apps/core/tests/utils.py` (`CapturaJson(logging.Handler)`: `RequestIdFilter` + `JsonFormatter`, guarda as linhas formatadas; helper `capturar_logs(self, *nomes)` que instala o handler em cada logger e remove no `addCleanup`). Em `apps/core/tests/urls_falha.py`, acrescentar `falha-com-dado-pessoal/` (view Django) e `falha-drf-com-dado-pessoal/` (view DRF) que levantam `ValueError("contato: pessoa@exemplo.com")`. Testes (com `@override_settings(ROOT_URLCONF="apps.core.tests.urls_falha")` onde precisar e `raise_request_exception = False`):
  - `test_cada_requisicao_gera_exatamente_um_registro_de_acesso` (subTest: health 200, rota inexistente 404, 405 em `/so-get/`, 500 em `/falha-django/` e `/falha-drf/`, host inválido 400) — SC-004
  - `test_registro_de_acesso_tem_request_id_igual_ao_da_resposta`
  - `test_registro_de_acesso_omite_query_string` (`/api/v1/health/?email=pessoa@exemplo.com`)
  - `test_registros_nao_contem_corpo_nem_authorization_nem_cookie` (POST com corpo, `HTTP_AUTHORIZATION` e `HTTP_COOKIE` em `/falha-django/`; busca nas linhas de `api`, `django` e `django.request`)
  - `test_falha_inesperada_com_dado_pessoal_nao_vaza_no_log` (subTest Django e DRF: a linha de `django.request`/`api.errors` tem `exception.type == "builtins.ValueError"`, `stack` não vazio e `request_id`, e não contém `pessoa@exemplo.com` nem `contato:`) — US2-AS4, M-006
  - Cobre: FR-019 a FR-022, SC-003, SC-004, US2-AS1, AS4, AS5. (US2-AS2/AS3 com token: T016.)
  - Commit: `test(core): logs de acesso e de erro ponta a ponta sem dados pessoais`

**Checkpoint**: logs estruturados e seguros; M-006 resolvida no código.

---

## Phase 4: User Story 5 - Texto de entrada limpo e com tamanho máximo (Priority: P2)

**Goal**: regra única `SanitizedCharField` para todo texto de entrada.

**Independent Test**: os exemplos de [contracts/texto.md](contracts/texto.md) produzem exatamente o
resultado da tabela.

- [X] T010 [P] [US5] Criar `apps/core/sanitizers.py` e `apps/core/fields.py` ([R6](research.md#r6-regra-de-texto-sanitizedcharfield-adr), [contracts/texto.md](contracts/texto.md)):
  - `contem_controle(texto: str, multilinha: bool) -> bool`: `True` se algum caractere tem `unicodedata.category(c) == "Cc"`, exceto `\n`, `\r`, `\t` quando `multilinha=True`. Categoria `Cf` (ZWJ de emojis) é aceita.
  - `contem_html(texto: str) -> bool`: decodifica com `html.unescape` até ficar estável (no máximo 3 vezes) e procura `re.compile(r"<[A-Za-z!/?]")` (**sem `\s*`**: armadilha 7) em cada versão (original e decodificadas).
  - `SanitizedCharField(serializers.CharField)`: `max_length` obrigatório (`TypeError("SanitizedCharField exige max_length.")` se faltar), `multilinha: bool = False`, `trim_whitespace=True`; em `to_internal_value`, depois do `super()` (que remove espaços), recusa controle com "Este campo não pode conter caracteres de controle." e depois HTML com "Este campo não pode conter HTML."; o tamanho fica com o `MaxLengthValidator` do DRF (mensagem pt-BR com o limite). Ordem igual à tabela do contrato.
  - Testes em `apps/core/tests/test_sanitizacao.py`: funções puras (cada linha de "Exemplos" do contrato como subTest, mais `&#60;script&#62;`, `&amp;lt;b&amp;gt;`, `<!DOCTYPE html>`, `</p>`, `<?xml`, `a <b`, `"5 > 3"`, `"a < b"`, `"<3"`, `"👩‍⚕️ Ana"`) e o campo num serializer de teste: `test_remove_espacos_nas_pontas`, `test_vazio_apos_remover_espacos_e_recusado`, `test_recusa_caractere_de_controle`, `test_multilinha_aceita_quebra_de_linha_e_tabulacao`, `test_uma_linha_recusa_quebra_de_linha`, `test_recusa_html_comum_codificado_e_incompleto`, `test_aceita_comparacoes_e_emoji_com_zwj`, `test_recusa_acima_do_limite_com_mensagem_do_limite`, `test_limite_contado_depois_de_remover_espacos`, `test_max_length_obrigatorio`, `test_texto_recusado_nao_e_alterado_nem_aceito_em_parte`.
  - Cobre: FR-016, FR-018, US5-AS1 a AS4. (FR-017 no pedido de token: T013.)
  - Commit: `feat(core): SanitizedCharField que recusa HTML e caracteres de controle`

**Checkpoint**: regra de texto pronta para o serializer de token e para as specs 003/004.

---

## Phase 5: User Story 1 - Obter e renovar credencial de acesso (Priority: P1) 🎯 MVP

**Goal**: `POST /api/v1/auth/token/` e `/auth/token/refresh/`; toda outra rota (exceto health)
exige JWT e responde 401 sem ele.

**Independent Test**: conta criada no teste → obter par de tokens → rota protegida de teste com o
`access` (200) e sem ele (401) → renovar → novo `access` funciona.

- [X] T011 [US1] Em `apps/core/tests/urls_falha.py`, isentar as views de teste da autenticação global: `SemPermissaoSoParaTeste` ganha `authentication_classes = []` e a docstring passa a dizer que isola o comportamento testado da autenticação e da permissão padrão (armadilha 6). Antes de commitar, aplicar provisoriamente a mudança de T012 em `base.py`, rodar a suíte e conferir que nenhum outro teste da 001 depende de rota DRF sem autenticação (desfazer a mudança provisória antes do commit).
  - Cobre: pré-requisito de T012 (suíte verde em todo commit).
  - Commit: `test(core): views de teste isentas da autenticação global`
- [X] T012 [compartilhado] Em `config/settings/base.py` ([R1](research.md#r1-biblioteca-de-jwt-adr), [R4](research.md#r4-autenticação-padrão-e-rotas-públicas)): `INSTALLED_APPS` + `"rest_framework_simplejwt"`; `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] = ["rest_framework_simplejwt.authentication.JWTAuthentication"]` (permissão padrão `IsAuthenticated` mantida); `SIMPLE_JWT = {"ACCESS_TOKEN_LIFETIME": timedelta(minutes=env_positive_int("JWT_ACCESS_TOKEN_MINUTES", 15)), "REFRESH_TOKEN_LIFETIME": timedelta(hours=env_positive_int("JWT_REFRESH_TOKEN_HOURS", 24)), "ROTATE_REFRESH_TOKENS": False, "BLACKLIST_AFTER_ROTATION": False, "UPDATE_LAST_LOGIN": False, "ALGORITHM": "HS256", "AUTH_HEADER_TYPES": ("Bearer",)}`. **Não** definir `SIGNING_KEY` (o padrão do simplejwt usa o `settings.SECRET_KEY` final, inclusive o de `production.py`). Depende de T003 e T011.
  - Cobre: FR-003, FR-005, FR-006. Verificação: suíte verde (o health continua 200 porque mantém `authentication_classes = []`).
  - Commit: `build(config): autenticação JWT como padrão do DRF`
- [X] T013 [US1] Criar `apps/core/autenticacao.py` ([R3](research.md#r3-ajustes-sobre-o-simplejwt), [contracts/autenticacao.md](contracts/autenticacao.md)) e ligar as rotas:
  - `ObterTokenSerializer(TokenObtainPairSerializer)`: no `__init__`, depois do `super()`, `self.fields["username"] = SanitizedCharField(max_length=150, write_only=True)` e `self.fields["password"] = PasswordField(max_length=128, trim_whitespace=False)` (senha fora da regra de texto, FR-017).
  - `RenovarTokenSerializer(TokenRefreshSerializer)`: `validate` chama `super().validate` e converte `ObjectDoesNotExist` em `AuthenticationFailed()` (armadilha 1; conta apagada → 401 `authentication_failed`, como a inativa).
  - `ObterTokenView(TokenObtainPairView)` e `RenovarTokenView(TokenRefreshView)` com `serializer_class` próprios; herdam `authentication_classes = ()` e `permission_classes = ()` (sem `AllowAny` novo). Limites entram em T018.
  - `apps/core/urls.py`: `path("auth/token/", ObterTokenView.as_view(), name="token_obter")` e `path("auth/token/refresh/", RenovarTokenView.as_view(), name="token_renovar")`.
  - `apps/core/exceptions.py`: `MENSAGENS["token_not_valid"] = "Token inválido ou expirado."`. O envelope continua sem o `detail` da biblioteca (`details: null`).
  - Testes em `apps/core/tests/test_autenticacao.py` (`APITestCase` + `EnvelopeAssertionsMixin`; conta criada com `User.objects.create_user`): `test_obter_token_com_credenciais_corretas_retorna_access_e_refresh` (US1-AS1), `test_obter_token_sem_estar_autenticado_funciona`, `test_credenciais_invalidas_retornam_401_com_mesmo_codigo_e_mensagem` (subTest usuário inexistente, senha errada, conta inativa; código `authentication_failed` e mensagem iguais nos três; US1-AS5, FR-004), `test_obter_token_sem_campos_retorna_400_validation_error`, `test_obter_token_corpo_nao_json_retorna_400_parse_error`, `test_obter_token_username_com_html_retorna_400`, `test_obter_token_username_acima_de_150_retorna_400`, `test_obter_token_senha_acima_de_128_retorna_400`, `test_senha_com_espacos_e_sinais_nao_e_alterada` (senha `"  <b>a&lt; "` funciona), `test_senha_com_caractere_nulo_retorna_400` (documenta a recusa padrão do DRF ao `\x00`, que não é a regra de texto; [contracts/texto.md](contracts/texto.md)), `test_renovar_com_refresh_valido_retorna_so_novo_access` (sem `refresh` na resposta; US1-AS4, FR-003), `test_renovar_sem_refresh_retorna_400`, `test_renovar_com_token_expirado_adulterado_ou_de_acesso_retorna_401_token_not_valid` (subTest; expirado gerado com `RefreshToken.for_user` e `set_exp` no passado; US1-AS7), `test_renovar_de_conta_inativa_retorna_401_authentication_failed`, `test_renovar_de_conta_apagada_retorna_401_e_nao_500`, `test_rotas_de_token_com_get_retornam_405` (subTest), `test_rota_vizinha_inexistente_retorna_404` (`/api/v1/auth/nao-existe/`), `test_validade_dos_tokens_e_15_min_e_24_h` (claims `exp - iat`), `test_token_nao_contem_nome_nem_email` (payload só com `token_type`, `exp`, `iat`, `jti`, `user_id`).
  - Cobre: FR-001 a FR-004, FR-006 (renovação), FR-017, US1-AS1, AS4, AS5, AS7; P2 (200, 400, 404, 405; "sem autenticação" vira credencial errada → 401; 409 N/A).
  - Commit: `feat(core): obter e renovar token JWT com envelope de erro`
- [X] T014 [US1] Registrar falhas de autenticação em `apps/core/exceptions.py`: em `api_exception_handler`, quando a resposta for 401, `logging.getLogger("api.auth").warning("Falha de autenticação. código=%s", code)` com o código do envelope; nada de usuário, token ou cabeçalho. Testes em `apps/core/tests/test_autenticacao.py`: `test_falha_de_autenticacao_gera_aviso_em_api_auth_com_codigo` (subTest `authentication_failed` e `token_not_valid`), `test_aviso_de_autenticacao_nao_contem_usuario_senha_nem_token` (com `CapturaJson` de T009), `test_login_bem_sucedido_nao_gera_aviso`.
  - Cobre: FR-023.
  - Commit: `feat(core): aviso em api.auth para toda falha de autenticação`
- [ ] T015 [US1] Rota protegida só de teste ([R5](research.md#r5-rota-protegida-para-os-testes)): criar `apps/core/tests/urls_protegidas.py` com `path("api/v1/", include("apps.core.urls"))` e `path("api/v1/protegida/", RotaProtegida.as_view())` (`APIView` com a autenticação e a permissão padrão, `get`/`post` devolvem `{"ok": true}`), reexportando `handler400/403/404/500` de `config.urls` como `urls_falha.py`. Testes em `apps/core/tests/test_autenticacao.py` com `@override_settings(ROOT_URLCONF="apps.core.tests.urls_protegidas")`:
  - `test_rota_protegida_com_access_valido_responde_200` (US1-AS2), `test_fluxo_completo_obter_usar_renovar_e_usar_novo_access` (Independent Test)
  - `test_rota_protegida_sem_credencial_retorna_401_not_authenticated` (US1-AS3; **antes 403**) e `test_esquema_basic_retorna_401_not_authenticated`, ambos com `WWW-Authenticate: Bearer realm="api"`
  - `test_bearer_sem_token_ou_com_dois_valores_retorna_401_authentication_failed`
  - `test_access_expirado_adulterado_malformado_ou_refresh_retorna_401_token_not_valid` (subTest; US1-AS6, FR-006)
  - `test_conta_desativada_ou_apagada_apos_emissao_retorna_401` (subTest)
  - `test_health_com_token_invalido_continua_200` (armadilha 5) e `test_rota_inexistente_com_ou_sem_credencial_retorna_404`
  - `test_apenas_tres_rotas_sao_publicas` (SC-002): percorre recursivamente `get_resolver("config.urls").url_patterns` (`URLResolver` → desce em `url_patterns`; `URLPattern` → `callback.cls` das views DRF). Uma rota é **pública** quando a classe da view não exige autenticação: `IsAuthenticated` não está em `permission_classes` (ex.: `AllowAny` no health, `()` nas views de token). O conjunto de nomes públicos (`pattern.name`) DEVE ser exatamente `{"health", "token_obter", "token_renovar"}`; toda rota sem `callback.cls` (view que não é DRF) falha o teste, para nenhuma rota escapar da verificação. Uma rota nova sem autenticação quebra o teste.
  - Cobre: FR-005, FR-006, SC-002, US1-AS2, AS3, AS6; edge cases de esquema errado, conta desativada e rota inexistente.
  - Commit: `test(core): rotas protegidas exigem JWT e respondem 401 no envelope`
- [ ] T016 [US2] Testes de logs do pedido de token em `apps/core/tests/test_logs.py` (depende de T013; fica aqui porque precisa das rotas de token): `test_pedido_de_token_nao_registra_senha_usuario_tokens_nem_corpo` (captura `api`, `django`, `django.request`; busca a senha, o nome de usuário, os dois tokens emitidos e o corpo JSON nas linhas) e `test_authorization_nao_aparece_em_nenhum_registro` (chamada à rota protegida com `Bearer <access>` válido e com um inválido).
  - Cobre: US2-AS2, US2-AS3, FR-021, SC-003.
  - Commit: `test(core): pedido de token e Authorization ausentes dos logs`

**Checkpoint**: MVP — autenticação completa, registrada sem dados pessoais.

---

## Phase 6: User Story 3 - Limitar abuso com resposta 429 previsível (Priority: P2)

**Goal**: limites por IP no token (5/min), anônimo (60/hora) e por conta (1000/hora); health sem
limite.

**Independent Test**: com taxas baixas no teste, exceder o limite do token e de uma rota protegida
→ 429 `throttled` com `Retry-After`.

- [ ] T017 [compartilhado] Settings de limite ([R8](research.md#r8-limite-de-requisições-adr), [contracts/limites.md](contracts/limites.md)):
  - `config/settings/base.py`: `CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "limites"}}`; em `REST_FRAMEWORK`: `"DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle", "rest_framework.throttling.UserRateThrottle"]`, `"DEFAULT_THROTTLE_RATES": {"anon": env_rate("THROTTLE_RATE_ANON", "60/hour"), "user": env_rate("THROTTLE_RATE_USER", "1000/hour"), "auth_token": env_rate("THROTTLE_RATE_TOKEN", "5/min")}`, `"NUM_PROXIES": env_positive_int("THROTTLE_NUM_PROXIES", 0, minimo=0)` (com comentário: sem isso o DRF usa o `X-Forwarded-For` inteiro e o limite é burlado).
  - `config/settings/test.py`: `CACHES = {"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}`, com comentário explicando as armadilhas 2 e 3 (o limite nunca dispara fora de `test_limites.py`).
  - Depende de T003. Cobre: FR-008, FR-010. Verificação: suíte verde.
  - Commit: `build(config): limites de requisição nativos do DRF com contagem em memória`
- [ ] T018 [US3] Aplicar os limites nas views e testar:
  - `apps/core/autenticacao.py`: `ObterTokenView` com `throttle_classes = [ScopedRateThrottle]` e `throttle_scope = "auth_token"` (substitui o padrão; conta antes de validar a senha). `RenovarTokenView` fica com o padrão global.
  - `apps/core/views.py`: `HealthView.throttle_classes = []` (FR-011), mantendo `authentication_classes = []`; docstring cita os dois.
  - Testes em `apps/core/tests/test_limites.py`, com `@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "testes-limites"}})` na classe, `cache.clear()` no `setUp` e `mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", {"anon": "3/min", "user": "3/min", "auth_token": "2/min"})` (armadilha 2; nunca `override_settings` para as taxas): `test_pedido_de_token_acima_do_limite_retorna_429_throttled_com_retry_after` (`Retry-After` inteiro > 0; US3-AS1), `test_limite_do_token_vale_mesmo_com_credenciais_corretas` (SC-005), `test_credenciais_erradas_contam_no_limite_do_token`, `test_renovacao_usa_limite_anonimo`, `test_pessoa_autenticada_acima_do_limite_recebe_429` (rota de `urls_protegidas`; US3-AS2), `test_limite_autenticado_e_por_conta_e_nao_por_ip` (duas contas, mesmo IP), `test_limite_libera_depois_da_janela` (avança o relógio com `mock.patch.object(SimpleRateThrottle, "timer", ...)`; US3-AS3), `test_health_nunca_e_limitado` (50 chamadas), `test_rota_protegida_sem_credencial_responde_401_e_nao_conta_no_limite`, `test_trocar_x_forwarded_for_nao_burla_o_limite` (`NUM_PROXIES` 0), `test_com_um_proxy_usa_o_ultimo_endereco_do_x_forwarded_for` (`override_settings(REST_FRAMEWORK={**settings.REST_FRAMEWORK, "NUM_PROXIES": 1})`).
  - Cobre: FR-008, FR-009, FR-011, SC-005, US3-AS1 a AS3; edge cases de força bruta e autenticada × anônima no mesmo IP.
  - Commit: `feat(core): limite no pedido de token e health sem limite`

**Checkpoint**: abuso limitado com 429 no envelope.

---

## Phase 7: User Story 4 - Aceitar navegadores só de origens autorizadas (Priority: P2)

**Goal**: CORS só para `CORS_ALLOWED_ORIGINS`, preflight sem autenticação, `X-Request-ID` legível.

**Independent Test**: preflight e chamada de origem listada recebem `Access-Control-Allow-Origin`;
origem não listada não recebe; `*` impede a inicialização.

- [ ] T019 [compartilhado] Em `config/settings/base.py` ([R7](research.md#r7-cors-adr), [contracts/cors.md](contracts/cors.md)): `INSTALLED_APPS` + `"corsheaders"`; `MIDDLEWARE` com `"corsheaders.middleware.CorsMiddleware"` entre `SecurityMiddleware` e `CommonMiddleware`; `CORS_ALLOWED_ORIGINS = env_origins()`; `CORS_ALLOW_CREDENTIALS = False`; `CORS_ALLOW_HEADERS = (*corsheaders.defaults.default_headers, "x-request-id")`; `CORS_EXPOSE_HEADERS = ["X-Request-ID"]`. Nunca `CORS_ALLOW_ALL_ORIGINS` nem `CORS_ALLOWED_ORIGIN_REGEXES`. Depende de T003.
  - Cobre: FR-012 a FR-015. Verificação: suíte verde e `poetry run python manage.py check` sem erro de `corsheaders`.
  - Commit: `build(config): CORS só para as origens configuradas`
- [ ] T020 [US4] Testes em `apps/core/tests/test_cors.py` com `@override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:3000"])`: `test_origem_listada_recebe_allow_origin_e_expose_request_id` (US4-AS1), `test_origem_nao_listada_nao_recebe_cabecalhos_cors_e_status_nao_muda` (US4-AS2, SC-007), `test_preflight_de_origem_listada_em_rota_protegida_sem_credencial_responde_200` (`ROOT_URLCONF` de `urls_protegidas`; `Access-Control-Allow-Headers` contém `authorization`, `content-type` e `x-request-id`; US4-AS3, FR-014), `test_preflight_de_origem_nao_listada_nao_autoriza`, `test_preflight_responde_sem_corpo` ([erros.md](contracts/erros.md#respostas-sem-corpo)), `test_nunca_envia_allow_origin_asterisco_nem_allow_credentials`, `test_lista_vazia_nao_autoriza_nenhuma_origem` (`CORS_ALLOWED_ORIGINS=[]`), `test_preflight_gera_registro_de_acesso`, `test_settings_com_asterisco_impedem_inicializacao` (importa `config.settings.base` em ambiente controlado com `CORS_ALLOWED_ORIGINS=*`, padrão de `test_configuracao.py` com restauração de `sys.modules`; `ImproperlyConfigured` com a mensagem do contrato; US4-AS4, FR-013).
  - Cobre: FR-012 a FR-015, SC-007, US4-AS1 a AS4; edge cases de lista vazia e formato inválido (este em T004).
  - Commit: `test(core): CORS com origens listadas, preflight e recusa de '*'`

**Checkpoint**: CORS restrito e testado.

---

## Phase 8: User Story 6 - Produção endurecida e verificada a cada alteração (Priority: P3)

**Goal**: `check --deploy --fail-level WARNING` sem alertas com as settings de produção, rodando
na CI; HTTPS obrigatório em produção, exceto health.

**Independent Test**: checagem local com 0 alertas; em configuração de produção, HTTP → 301 para
HTTPS (health responde 200); HSTS só por HTTPS; em desenvolvimento, nada disso.

- [ ] T021 [US6] Em `apps/core/exceptions.py`, criar `csrf_failure(request: HttpRequest, reason: str = "") -> JsonResponse` que responde 403 `permission_denied` no envelope (via `_resposta_django`), sem repetir `reason`. Teste em `apps/core/tests/test_erros.py`: `test_falha_de_csrf_responde_403_permission_denied_no_envelope` (chamada direta com `RequestFactory`).
  - Cobre: P4 (CSRF no envelope), contrato erros.md.
  - Commit: `feat(core): falha de CSRF no envelope de erro`
- [ ] T022 [compartilhado] Em `config/settings/base.py`: `MIDDLEWARE` final na ordem de [contracts/configuracao.md](contracts/configuracao.md#ordem-dos-middlewares) (acrescenta `django.middleware.csrf.CsrfViewMiddleware` e `django.middleware.clickjacking.XFrameOptionsMiddleware` depois do `CommonMiddleware`) e `CSRF_FAILURE_VIEW = "apps.core.exceptions.csrf_failure"`. Depende de T021.
  - Cobre: FR-024 (W002, W003). Verificação: suíte verde (as views do DRF são isentas de CSRF; o cliente de teste não aplica CSRF por padrão).
  - Commit: `build(config): middlewares de CSRF e X-Frame-Options`
- [ ] T023 [compartilhado] Em `config/settings/production.py`, depois das validações existentes ([R11](research.md#r11-endurecimento-de-produção-e-check---deploy-adr)): `SECURE_SSL_REDIRECT = True`, `SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]`, `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, `SECURE_HSTS_SECONDS = env_positive_int("DJANGO_SECURE_HSTS_SECONDS", 31536000)`, `SECURE_HSTS_INCLUDE_SUBDOMAINS = True`, `SECURE_HSTS_PRELOAD = True`, `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`, com um comentário por grupo. Nada em `SILENCED_SYSTEM_CHECKS`. Depende de T003 e T022.
  - Cobre: FR-024, FR-026, FR-027. Verificação (armadilha 4): o comando completo de [contracts/configuracao.md](contracts/configuracao.md#checagem-de-segurança-de-implantação), com `--fail-level WARNING` e uma chave de 50+ caracteres gerada na hora, termina com `System check identified no issues (0 silenced).` e código 0. Prova de reprovação (SC-006): comentar `SECURE_SSL_REDIRECT` → o mesmo comando sai com código 1 e `security.W008`; desfazer antes do commit.
  - Commit: `build(config): HTTPS, HSTS e cookies seguros em produção`
- [ ] T024 [US6] Testes em `apps/core/tests/test_seguranca_producao.py` (se o helper de importar `config.settings.production` com ambiente controlado estiver só em `test_configuracao.py`, movê-lo para `apps/core/tests/utils.py` e reutilizar nos dois):
  - `test_producao_define_redirect_hsts_proxy_e_cookies_seguros` (valores do contrato), `test_producao_hsts_padrao_de_um_ano`, `test_producao_hsts_pela_variavel`, `test_producao_recusa_hsts_zero_ou_invalido` (subTest `0`, `abc`)
  - Com `override_settings` nos valores de produção (`SECURE_SSL_REDIRECT`, `SECURE_REDIRECT_EXEMPT`, `SECURE_PROXY_SSL_HEADER`, `SECURE_HSTS_*`): `test_http_redireciona_301_para_https_no_mesmo_caminho` (US6-AS3; corpo vazio, [erros.md](contracts/erros.md#respostas-sem-corpo)), `test_health_por_http_nao_redireciona` (US6-AS3, FR-026), `test_https_via_proxy_nao_redireciona_e_envia_hsts` (`HTTP_X_FORWARDED_PROTO="https"`; `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`; US6-AS4), `test_redirecionamento_gera_registro_de_acesso`
  - Com as settings de teste: `test_desenvolvimento_atende_http_sem_redirecionar_nem_hsts` (US6-AS5, FR-027), `test_respostas_trazem_x_frame_options_deny`, `test_falha_de_csrf_ponta_a_ponta_responde_no_envelope` (`APIClient(enforce_csrf_checks=True)`, POST em `/falha-django/` de `urls_falha`)
  - Cobre: FR-024, FR-026, FR-027, US6-AS3 a AS5.
  - Commit: `test(core): endurecimento de produção e redirecionamento com exceção do health`
- [ ] T025 [compartilhado] Em `.github/workflows/ci.yml`, job `lint`, depois de "Ruff (formatação)" ([contracts/ci.md](contracts/ci.md)): passo "Gerar DJANGO_SECRET_KEY descartável" (igual ao do job `test`, com `::add-mask::`) e passo "Checagem de segurança de produção" com `run: poetry run python manage.py check --deploy --fail-level WARNING` e `env:` `DJANGO_SETTINGS_MODULE: config.settings.production`, `APP_ENV: production`, `DJANGO_ALLOWED_HOSTS: api.exemplo.org`, `POSTGRES_DB/USER/PASSWORD/HOST` fictícios (comentário: a checagem não conecta ao banco). **`--fail-level WARNING` obrigatório** (armadilha 4, comentário no YAML).
  - Cobre: FR-025, SC-006, US6-AS1, AS2. Verificação: rodar localmente o mesmo comando com as mesmas variáveis (código 0); conferir a indentação do YAML lendo o arquivo (sem dependência nova para validar YAML); o passo aparece verde no PR (T035).
  - Commit: `ci: checagem de segurança de produção sem alertas no job lint`

**Checkpoint**: produção endurecida e verificada a cada push.

---

## Phase 9: Polish (documentação, validação e entrega)

**Purpose**: P7 (documentação viva), quickstart e PR.

- [ ] T026 [P] [compartilhado] Atualizar `.env.example` com as 8 variáveis de [contracts/configuracao.md](contracts/configuracao.md#variáveis-novas), cada uma com uma linha de comentário e o valor do contrato: `CORS_ALLOWED_ORIGINS=http://localhost:3000`, `JWT_ACCESS_TOKEN_MINUTES=15`, `JWT_REFRESH_TOKEN_HOURS=24`, `THROTTLE_RATE_TOKEN=5/min`, `THROTTLE_RATE_ANON=60/hour`, `THROTTLE_RATE_USER=1000/hour`, `THROTTLE_NUM_PROXIES=0` (explicando o `X-Forwarded-For`) e `# DJANGO_SECURE_HSTS_SECONDS=31536000` comentada ("só produção"). Os valores precisam funcionar localmente sem edição.
  - Cobre: FR-028.
  - Commit: `chore(config): variáveis de autenticação, limites, CORS e HSTS no .env.example`
- [ ] T027 [P] Atualizar `README.md`: "O que esta versão entrega" com a spec 002; nova seção "Autenticação" com criar conta (`docker compose exec web python manage.py createsuperuser`), obter token, renovar token e chamar rota protegida com `Authorization: Bearer` (exemplos de curl do [quickstart.md](quickstart.md); avisar que as primeiras rotas protegidas de domínio chegam na 003 e que sem credencial a resposta é 401); tabela de variáveis com as 8 novas; seções curtas de limites (429, `Retry-After`), CORS, formato dos logs (exemplo de linha JSON e o que nunca aparece) e checagem de produção (comando com `--fail-level WARNING`); "O que a CI verifica" com o passo novo; códigos de erro novos (`token_not_valid`; 401 em vez de 403).
  - Cobre: FR-029, SC-001, P7.
  - Commit: `docs(readme): autenticação, limites, CORS, logs e checagem de produção`
- [ ] T028 Conferir `AGENTS.md` contra o que foi implementado (stack da 002 e comando de checagem já entraram em `2d1e6d4`): se algum comando ou caminho mudou, atualizar; senão, nenhuma mudança e nenhum commit.
  - Cobre: coordenação entre agentes (AGENTS.md é fonte de verdade de stack).
  - Commit (se houver mudança): `docs(agents): ajustes da spec 002`
- [ ] T029 [P] Escrever `docs/adr/0010-autenticacao-jwt-sem-rotacao-nem-revogacao.md` (R1–R4: simplejwt, 15 min/24 h, sem rotação, sem blacklist, `UPDATE_LAST_LOGIN` desligado, correção do 500 da conta apagada; "Do que abrimos mão": logout e revogação, M-001) e `docs/adr/0011-regra-de-texto-com-senha-isenta.md` (R6: recusar em vez de remover, HTML codificado, `Cc` e não `Cf`, expressão sem `\s*`; **senha fora da regra de texto**: exceção prevista na P3 desde a constituição 1.2.0, com a justificativa das Clarifications e o histórico do achado D1 do analyze; registrar que a recusa do `\x00` é o padrão do DRF e do Django para todo campo de texto, não a regra de texto). Modelo `docs/adr/0000-modelo.md`, uma página cada; linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7, FR-017 (ADR da exceção da senha).
  - Commit: `docs(adr): 0010 autenticação JWT e 0011 regra de texto`
- [ ] T030 [P] Escrever `docs/adr/0012-cors-com-origens-validadas-na-inicializacao.md` (R7; preflight responde sem corpo, ver [erros.md](contracts/erros.md#respostas-sem-corpo)) e `docs/adr/0013-limites-nativos-com-contagem-em-memoria.md` (R8: escopos e padrões, `NUM_PROXIES`, `DummyCache` nos testes; "Do que abrimos mão": limite multiplicado pelo número de workers e zerado ao reiniciar; quando revisitar: mais de uma instância, na 005). Linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7.
  - Commit: `docs(adr): 0012 CORS e 0013 limites de requisição`
- [ ] T031 [P] Escrever `docs/adr/0014-logs-json-com-excecao-sem-mensagem.md` (R9, R10: formatter próprio, lista fechada, exceção sem mensagem, log de acesso da aplicação, nenhuma identificação da conta; mensagens dos loggers do Django passam como estão, ex.: `DisallowedHost` cita o `Host`; "Do que abrimos mão": mensagem da exceção ajuda a depurar, linhas do gunicorn em texto) e `docs/adr/0015-endurecimento-de-producao-e-check-deploy-na-ci.md` (R11: HTTPS com exceção do health, HSTS de 1 ano com preload, CSRF/X-Frame-Options, `--fail-level WARNING`, nada silenciado, 301 sem corpo). Acrescentar ao `docs/adr/0008-gunicorn-e-imagem-em-dois-estagios.md` uma nota: o log de acesso agora vem da aplicação (ADR 0014). Linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7.
  - Commit: `docs(adr): 0014 logs em JSON e 0015 endurecimento de produção`
- [ ] T032 Atualizar `docs/DECISOES_E_ERROS.md`: "Dependências adicionadas" com `djangorestframework-simplejwt ~5.5.1` e `django-cors-headers ~4.9.0` (para quê, spec 002); M-006 marcada como resolvida na 002 (formatter de T005, ADR 0014); erros encontrados nesta spec (pelo menos: 500 do simplejwt ao renovar token de conta apagada; `check --deploy` saindo com 0 sem `--fail-level WARNING`; taxas de limite fixadas na importação; expressão de HTML de R6 que recusaria `a < b`; mudança de 403 para 401 em rota protegida sem credencial; e qualquer outro achado durante a implementação); melhorias novas (cache compartilhado para os limites e `THROTTLE_NUM_PROXIES` da plataforma na 005; retirar a exceção do health no redirecionamento na 005; schema OpenAPI das rotas de token e dos 401/429 na 005).
  - Cobre: P7, P8 (dependências justificadas).
  - Commit: `docs(decisoes): dependências, erros e melhorias da spec 002; M-006 resolvida`
- [ ] T033 Validar pelo [quickstart.md](quickstart.md), passos 1 a 8, com `cp .env.example .env` (se o `.env` local já existir, acrescentar só as variáveis novas, sem sobrescrever) e `docker compose up --build`. Registrar no handoff o resultado de cada passo (inclusive a cobertura total, SC-008 ≥ 70%). Se algum passo falhar, corrigir na tarefa responsável com commit próprio ou registrar como erro em `docs/DECISOES_E_ERROS.md`. Não rodar `docker compose down -v`.
  - Cobre: SC-001 a SC-008 (validação manual), quickstart.
  - Commit: nenhum, salvo correções.
- [ ] T034 Rodar `/speckit-converge` para conferir o código contra spec, plan e contratos; implementar as tarefas que ele acrescentar antes de seguir.
  - Cobre: fluxo do CLAUDE.md (converge antes do PR).
- [ ] T035 Atualizar `docs/ROADMAP.md` (002 "em revisão", coluna "Branch / PR" com o link do PR), fazer rebase na `main`, push da branch e abrir o PR para `main` com: o que mudou, como testar (curl do quickstart), checklist da Definição de Pronto e a mudança de 403 para 401. CI verde, inclusive o passo de checagem de produção.
  - Cobre: P6, regra do ROADMAP ("em revisão" ao abrir o PR), CLAUDE.md ("Ao terminar uma spec").
  - Commit: `docs(roadmap): spec 002 em revisão`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (T001–T002)**: sem dependências.
- **Foundational (T003–T004)**: depende de T002 só pela suíte; bloqueia T012, T017, T019, T023.
- **US2 (T005–T009)**: depois da fase 2. T005 → T006; T007 → T008 → T009.
- **US5 (T010)**: depois da fase 1; independente de US2 ([P]).
- **US1 (T011–T016)**: depende de T003 (helpers), T010 (campo do username) e T009 (`CapturaJson`, usado em T014 e T016). T011 → T012 → T013 → T014 → T015 → T016.
- **US3 (T017–T018)**: depende de T013 (views de token) e T015 (`urls_protegidas.py`).
- **US4 (T019–T020)**: depende de T003 e T015 (preflight em rota protegida).
- **US6 (T021–T025)**: T021 → T022 → T023 → T024; T025 depois de T023.
- **Polish (T026–T035)**: depois de todas as histórias. T026, T027, T029–T031 em qualquer ordem; T032 depois de T029–T031 (mesmo arquivo); T033 depois de T026 e T027; T034 depois de T033; T035 por último.

### User Story Dependencies

- **US2 (P1)**: independente; base de registro para as outras.
- **US5 (P2)**: independente.
- **US1 (P1)**: usa US5 (username) e US2 (captura de logs nos testes).
- **US3 (P2)**: usa US1 (views de token e rota protegida de teste).
- **US4 (P2)**: usa a rota protegida de teste de US1.
- **US6 (P3)**: independente das outras no código; a ordem final dos middlewares considera US2 e US4.

### Parallel Opportunities

Um agente por vez (AGENTS.md), então [P] só indica ordem livre:

- T010 (texto) pode vir antes, durante ou depois de US2.
- T026, T027, T029, T030, T031 entre si.

---

## Parallel Example: Polish

```bash
# Ordem livre entre si (arquivos diferentes):
Task: "T026 .env.example com as 8 variáveis novas"
Task: "T027 README: autenticação, limites, CORS, logs, checagem de produção"
Task: "T029 ADRs 0010 e 0011"
Task: "T030 ADRs 0012 e 0013"
Task: "T031 ADRs 0014 e 0015 + nota no 0008"
```

---

## Implementation Strategy

### MVP (até a fase 5)

1. Setup + Foundational (T001–T004).
2. Logs (T005–T009) e regra de texto (T010).
3. Autenticação (T011–T016).
4. **Parar e validar**: obter, usar e renovar token nos testes; logs sem senha nem token.

### Entrega incremental

Limites (US3) → CORS (US4) → produção e CI (US6) → documentação → quickstart → converge → PR.
Cada fase termina com a suíte verde e pode ser o ponto de passagem do bastão.

---

## Rastreabilidade

### Requisitos funcionais

| Requisito | Tarefas |
| --- | --- |
| FR-001 Obter token | T013, T015 |
| FR-002 Renovar token | T013, T015 |
| FR-003 15 min / 24 h, sem rotação, configurável | T003, T004, T012, T013 |
| FR-004 Mesma resposta para credenciais inválidas | T013 |
| FR-005 Todo o resto exige autenticação (401) | T011, T012, T015 |
| FR-006 Token inválido → 401 sem motivo técnico | T013, T015 |
| FR-007 Contas só pelo comando de administração | T027 (README), T033 |
| FR-008 Limites por escopo | T017, T018 |
| FR-009 429 com `Retry-After` | T018 |
| FR-010 Limites configuráveis e validados | T003, T004, T017, T026 |
| FR-011 Health sem limite | T018 |
| FR-012 CORS só das origens listadas | T019, T020 |
| FR-013 `*` ou formato inválido impedem iniciar | T003, T004, T020 |
| FR-014 Preflight sem autenticação, `X-Request-ID` | T019, T020 |
| FR-015 Sem cookies entre origens | T019, T020 |
| FR-016 Regra única de texto | T010 |
| FR-017 Texto em toda entrada; senha fora da regra (P3 1.2.0 + ADR) | T013, T029 |
| FR-018 HTML codificado ou incompleto | T010 |
| FR-019 Um registro de acesso por requisição | T005–T009 |
| FR-020 Tudo no mesmo formato | T005, T006, T009 |
| FR-021 Nada sensível nos registros | T005, T007, T009, T014, T016 |
| FR-022 Exceção sem mensagem (M-006) | T005, T009, T032 |
| FR-023 Falha de autenticação como aviso | T014 |
| FR-024 `check --deploy` sem alertas | T022, T023, T024 |
| FR-025 Checagem na CI | T025 |
| FR-026 HTTPS, HSTS, cookies seguros; exceção do health | T023, T024 |
| FR-027 Desenvolvimento por HTTP | T024 |
| FR-028 `.env.example` | T026 |
| FR-029 README | T027 |

### Critérios de sucesso

| Critério | Tarefas |
| --- | --- |
| SC-001 Obter e renovar token em < 5 min pelo README; uso do token pelos testes | T015, T027, T033 |
| SC-002 Só 3 rotas públicas | T015 |
| SC-003 0 dados sensíveis nos registros | T005, T009, T016 |
| SC-004 1 registro de acesso por requisição, `request_id` igual | T009 |
| SC-005 429 no token mesmo com credenciais corretas | T018 |
| SC-006 0 alertas e CI reprova alerta | T023, T025 |
| SC-007 0 origens fora da lista autorizadas | T020 |
| SC-008 Cobertura ≥ 70% | T033 |

### Documentação obrigatória

| Item | Tarefa |
| --- | --- |
| Emenda 1.2.0 da P3 (senha) | feita antes do implement (`de7e86b`); conferida em T001 |
| ROADMAP "em implementação" / "em revisão" | T001 / T035 |
| `.env.example` | T026 |
| README | T027 |
| AGENTS.md | T028 |
| ADRs 0010–0011 / 0012–0013 / 0014–0015 + nota no 0008 + índice | T029 / T030 / T031 |
| Dependências, M-006 resolvida, erros e melhorias em `DECISOES_E_ERROS.md` | T032 |
| Quickstart 1–8 | T033 |
| `/speckit-converge` | T034 |
| PR com o que mudou, curl e Definição de Pronto | T035 |

---

## Notes

- Arquivo compartilhado nunca vai no mesmo commit que código de app. Por isso o padrão
  "código + testes → ligação em `config/` → testes ponta a ponta" aparece em US2, US6 e nos
  helpers de `config/env.py` (T003 só fica pronta com T004).
- Ao passar o bastão, parar ao fim de uma tarefa concluída, atualizar
  `specs/002-seguranca-auth-logs/handoff.md` (modelo no AGENTS.md) citando os arquivos
  compartilhados alterados e fazer o commit `chore(handoff): 002 após tarefa TNNN`.
