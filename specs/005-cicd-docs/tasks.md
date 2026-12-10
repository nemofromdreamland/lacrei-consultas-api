---

description: "Lista de tarefas da spec 005-cicd-docs"
---

# Tasks: Entrega contínua, deploy e documentação da API

**Input**: documentos de design em `specs/005-cicd-docs/` (spec.md, plan.md, research.md,
data-model.md, contracts/, quickstart.md)

**Prerequisites**: constituição 1.2.0 e `/speckit-analyze` sem achados CRITICAL (constituição,
Fluxo de Desenvolvimento). Banco no ar (`docker compose up -d db`). Suíte verde na branch antes da
T001 (437 testes em 2026-12-10).

**Tests**: obrigatórios (constituição P2). Testes novos em `apps/core/tests/`, com `APITestCase`,
um teste por comportamento, nome que descreve o comportamento, sempre contra PostgreSQL. Arquivos
previstos no plan: `test_schema.py`, `test_documentacao.py`, `test_database_url.py`,
`test_configuracao.py` (versão e cache de produção), `test_conferir_banco.py` e
`test_entrypoint.py`.

**Organization**: segue a "Ordem sugerida de implementação" do [plan.md](plan.md), etapas 1 a 14.
As fases agrupam as etapas pela história que elas entregam: documentação (US2, etapas 2 a 5)
vem antes da configuração de produção (US1, etapas 6 a 8 e 10) e do deploy (US3, etapas 9 e 11),
porque é a ordem do plan e porque a US2 já é verificável localmente. Rollback (US4) e README (US5)
são a etapa 12. A etapa 13 é uma **parada para ações externas**; a 14 é a documentação final.

| Etapa do plan | Tarefas |
| --- | --- |
| 1. `poetry add` e compatibilidade com o DRF 3.18 | T001 (e T002, status do roadmap) |
| 2. Settings do drf-spectacular, `TEMPLATES`, rotas, `test_documentacao.py` | T003–T006 |
| 3. `schema.py`, health e token, `test_schema.py` | T007–T009 |
| 4. Profissionais e consultas até `--fail-on-warn` passar | T010–T011 |
| 5. Passo do schema na CI | T012 |
| 6. `DATABASE_URL`, `check --deploy` da CI, `.env.example` | T013–T018 |
| 7. Versão com `RENDER_GIT_COMMIT` e `ARG APP_VERSION=` | T019–T021 |
| 8. Cache em banco em produção | T022–T024 |
| 9. Entrypoint sem `migrate` por padrão e compose | T026–T027 |
| 10. Comando `conferir_banco` | T025 |
| 11. Job `deploy` e concorrência | T028 |
| 12. `docs/ROLLBACK.md`, README, `.env.example` final, quickstart A | T029–T032 |
| 13. **Parada**: quickstart B e C, valores medidos | T033–T037 |
| 14. ADRs, notas, `DECISOES_E_ERROS.md`, AGENTS.md, ROADMAP, PR | T038–T045 |

A etapa 10 (T025) vem antes da 9 (T026–T027) só para fechar a fase da US1 antes da US3; as duas
não dependem uma da outra.

## Formato: `[ID] [P?] [Story] [compartilhado?] Descrição`

- **[P]**: não depende de nenhuma tarefa incompleta e **não toca nenhum arquivo que outra tarefa
  aberta toca** (nem índice, nem README). Só um agente implementa por vez (AGENTS.md); o [P] só
  indica ordem livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[compartilhado]**: edita arquivo compartilhado. Nesta spec, **só** os da tabela "Arquivos
  compartilhados que esta spec cria ou edita" do plan.md: `pyproject.toml`, `poetry.lock`,
  `config/env.py`, `config/settings/base.py`, `config/settings/production.py`, `config/urls.py`,
  `Dockerfile`, `docker/entrypoint.sh`, `docker-compose.yml`, `.github/workflows/ci.yml`,
  `.env.example`. Sempre em commit separado do código de app e citado no handoff.
  `config/settings/development.py`, `config/settings/test.py` e `config/wsgi.py` **não** mudam;
  qualquer outro arquivo compartilhado exige confirmação.

## Regras que valem para todas as tarefas

- **Uma tarefa = um assunto = um commit** em Conventional Commits com escopo, usando a mensagem
  sugerida, com o rodapé `Co-Authored-By` do agente. Marque a tarefa como `[X]` neste arquivo no
  mesmo commit.
- **Antes de cada commit**: `poetry run ruff check .`, `poetry run ruff format --check .` e os
  testes da app alterada (`poetry run python manage.py test apps.core --noinput`; quando tocar
  profissionais ou consultas, também `apps.profissionais` ou `apps.consultas`), com o banco no ar.
  **Todo commit deixa a suíte inteira verde**; rode a suíte inteira ao fim de cada fase.
- **Dependência**: só `drf-spectacular (>=0.30.0,<0.31.0)`, na T001, **com confirmação**.
  Recusadas no plan: `drf-spectacular-sidecar`, `whitenoise`, `dj-database-url`, Redis. Qualquer
  outro pacote exige confirmação.
- **Ações externas** (criar serviço no Render, projeto no Neon, ambiente `producao` e segredos no
  GitHub, publicar a branch, abrir PR, chamar o gancho de deploy, trocar senha no Neon): **nunca**
  sem confirmação explícita da pessoa responsável, uma a uma. Ficam todas nas tarefas marcadas
  **PARADA** e na T045.
- **Segredos**: a URL do gancho do Render, a conexão do Neon (`DATABASE_URL` de produção), a
  `DJANGO_SECRET_KEY` de produção e chaves da Asaas nunca vão para arquivo versionado, commit,
  log, mensagem de commit, `handoff.md` ou saída de comando colada em documento. Nos documentos,
  só nomes de variáveis e exemplos fictícios (`exemplo.org`, `senha-de-exemplo`).
- **Fora de escopo** (não implementar): Asaas (006), página estática de CORS (007), domínio
  próprio, homologação, revogação de token (M-001), `statement_timeout` (M-003, salvo se a medição
  do 503 mostrar necessidade, e aí com confirmação), retenção de dados (M-012, M-015), restrição
  de sobreposição no banco (M-014), sidecar da Swagger UI (vira M-022), limitador atômico (vira
  M-023), pooler do Neon (vira M-024), separar "viva" de "pronta" no health (vira M-025). Nenhuma
  rota, regra, mensagem ou formato de resposta das specs 001 a 004 muda (FR-034).
- **Proibido**: `raw()`, `extra()`, `cursor()`, SQL em string no código (a conferência da collation
  usa `Collate` do ORM); `AllowAny` fora das rotas de documentação (que usam o `SERVE_PERMISSIONS`
  do drf-spectacular); `CORS_ALLOW_ALL_ORIGINS`; `# noqa` sem justificativa; logar a
  `DATABASE_URL`, o gancho, IP ou corpo; mensagem de erro que repita o valor de uma variável;
  versionar `schema.json` gerado; `docker compose down -v`; push na `main`.
- Descrições do schema em português do Brasil com linguagem neutra ("pessoa profissional",
  "pessoa atendida"); exemplos fictícios, sem token válido (`"<token de acesso>"`). Mensagens dos
  exemplos de erro **importadas das constantes** dos serviços e de `apps/core/exceptions.py`, nunca
  redigitadas.

## Armadilhas conhecidas

1. **E-016, CRLF no Windows**: arquivos novos ou gerados (`entrypoint.sh`,
   `ci.yml`, ADRs, testes) precisam de LF. Conferir com `grep -c "$(printf '\r')" <arquivo>` no Git
   Bash: esperado `0`. **O `grep` sai com código 1 quando conta zero**: não encadeie com `&&`
   (rode separado ou com `;`). Um `entrypoint.sh` com CRLF quebra o `sh` do contêiner.
2. **E-013, corpo com acento pelo `curl` do Git Bash**: JSON com acento vai por arquivo UTF-8 com
   `--data-binary @arquivo.json`, nunca `-d '...'` (quickstart A e C).
3. **E-008, taxas de limite lidas na importação do DRF**: `override_settings(REST_FRAMEWORK=...)`
   não muda as taxas. Nos testes de limite, siga `apps/core/tests/test_limites.py`:
   `mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", ...)` e `override_settings(CACHES=...)`
   na classe (as settings de teste usam `DummyCache`, que nunca conta).
4. **Duas execuções de teste ao mesmo tempo colidem no banco de teste** (`test_lacrei_consultas`).
   Nunca rode a suíte em segundo plano enquanto roda outra, nem a de uma app junto com a inteira.
5. **O health no Render conta 3xx como saudável** (R7). Por isso a exceção do health no
   redirecionamento HTTPS **fica** (`SECURE_REDIRECT_EXEMPT`): sem ela, uma versão sem banco
   responderia 301 à verificação e entraria no tráfego. Não retirar a exceção "para limpar".
6. **A página da Swagger UI renderiza erros em HTML**: `SpectacularSwaggerView` usa
   `TemplateHTMLRenderer`, que, numa exceção (405, 429), procura o template `405.html` e, sem ele,
   devolve o texto `405 Method Not Allowed` em HTML, fora do envelope (contracts/openapi.md exige o
   envelope). Por isso as rotas de documentação usam subclasses próprias que trocam o renderizador
   pelo `JSONRenderer` só quando há exceção (T004). Achado ao escrever as tarefas e levado ao plan e
   ao contracts/openapi.md pelo analyze (I1).
7. **`check --deploy` gera o schema** (`ENABLE_DJANGO_DEPLOY_CHECK`, padrão `True`). Da T003 até a
   T011, o `check --deploy --fail-level WARNING` com settings de produção **falha** com os avisos
   `drf_spectacular.W00x` do schema ainda incompleto. É esperado: a branch só é publicada na T045, e
   a T011 só termina com `spectacular --fail-on-warn` e `check --deploy` sem alertas. Não desligue
   `ENABLE_DJANGO_DEPLOY_CHECK`.
8. **Collation inexistente aborta a transação**: no PostgreSQL, a consulta com
   `Collate(..., "nao-existe")` falha na análise, mesmo com a tabela vazia, e invalida a transação
   em curso. O `conferir_banco` faz a consulta dentro de `transaction.atomic()` (ponto de
   salvamento), para o teste (que roda dentro de uma transação) continuar usando o banco.
9. **`DATABASE_URL` com senha**: toda mensagem de erro do leitor (T013) e das settings cita só o
   nome da variável. Os testes conferem que a senha fictícia não aparece na mensagem. O erro do
   psycopg num `migrate` com falha pode mostrar o host do Neon (não é segredo), nunca a senha.
10. **Cache em banco nos testes**: a tabela de cache não existe no banco de teste. O teste cria a
    sua com `call_command("createcachetable")` dentro do próprio teste, com `override_settings`
    apontando para um `LOCATION` só do teste (R13). A conferência de que a contagem está no banco
    usa uma **instância nova** de `DatabaseCache`, não SQL.
11. **`ARG APP_VERSION=` vazio vira `APP_VERSION=""` no ambiente** da imagem (o `ENV` repete o
    argumento). As settings tratam vazio como ausente (`env_str(...) or ...`), e aí vale o
    `RENDER_GIT_COMMIT`.

---

## Phase 1: Setup (etapa 1)

**Purpose**: dependência nova instalada e compatibilidade com o DRF 3.18.3 conferida; status do
roadmap.

- [X] T001 [compartilhado] **PARADA PARA CONFIRMAÇÃO**: pedir à pessoa responsável autorização para rodar `poetry add "drf-spectacular>=0.30.0,<0.31.0"` (dependência prevista no plan, risco registrado: a lista oficial do 0.30.0 vai até DRF 3.17). Só depois da confirmação:
  1. Rodar o comando. Conferir com `git diff pyproject.toml` que só entrou a linha `drf-spectacular = ">=0.30.0,<0.31.0"` (ou o equivalente que o Poetry 2 gravar) e com `poetry show django djangorestframework drf-spectacular` que Django continua 5.2.x, DRF continua **3.18.3** e drf-spectacular é 0.30.x. Se o Poetry quiser mudar a versão do Django ou do DRF, **PARAR e perguntar** (nada de commit).
  2. **Conferência de compatibilidade sem mudar settings versionadas**: criar, **fora do repositório** (pasta temporária), um módulo `settings_compat.py` com `from config.settings.development import *`, `INSTALLED_APPS = [*INSTALLED_APPS, "drf_spectacular"]` e `REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema"}`; rodar `PYTHONPATH=<pasta temporária> DJANGO_SETTINGS_MODULE=settings_compat poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file <pasta temporária>/schema.json`. Anotar o código de saída e a lista de avisos.
  3. Interpretar: **avisos** do gerador (ex.: "unable to guess serializer" no health, parâmetros sem tipo) são o ponto de partida esperado e saem nas T007 a T011; o código de saída 1 só por avisos **não** é incompatibilidade. **Incompatibilidade** é: exceção com traceback vindo do drf-spectacular ou do DRF, erro de validação do schema contra o OpenAPI 3.0 (`--validate`), ou rota ausente do resultado. Nesse caso, **PARAR e perguntar**, sem commit (deixar a mudança no `pyproject.toml`/`poetry.lock` sem commit e descrever o erro; a pessoa decide entre fixar outra versão, `git stash` ou outro caminho).
  4. Sem incompatibilidade: apagar a pasta temporária, registrar no `handoff` (T045) a lista de pacotes transitivos que entraram no `poetry.lock` (para a tabela de dependências da T042) e o número de avisos do ponto de partida. Suíte inteira verde (o pacote instalado não muda nada sem `INSTALLED_APPS`).
  - Cobre: plan.md (Dependências, risco do DRF 3.18), P8.
  - Commit: `build(deps): adiciona drf-spectacular 0.30`
- [X] T002 Atualizar `docs/ROADMAP.md`: linha `005-cicd-docs` com status "em implementação" (coluna "Branch / PR" continua `` `005-cicd-docs` ``). Antes, confirmar que o `/speckit-analyze` rodou sem achados CRITICAL; se não, PARAR e avisar.
  - Cobre: regra do `docs/ROADMAP.md` ("em implementação" ao começar o `/speckit-implement`).
  - Commit: `docs(roadmap): spec 005 em implementação`

**Checkpoint**: pacote instalado, compatibilidade conferida, nada mudou no comportamento da API.

---

## Phase 2: User Story 2 - Ler e experimentar a API pela documentação (Priority: P1) (etapas 2 a 5)

**Goal**: `GET /api/v1/schema/` (OpenAPI 3.0.3 em JSON) e `GET /api/v1/docs/` (Swagger UI) públicos,
com todas as rotas e respostas de erro no envelope; a CI reprova aviso do gerador.

**Independent Test**: abrir `/api/v1/docs/` sem token, conferir cada rota com seus erros, obter um
token pela própria página, autorizar e criar uma consulta; gerar o schema com
`spectacular --validate --fail-on-warn` sem aviso (quickstart A2 e A4).

- [X] T003 [US2] [compartilhado] Em `config/settings/base.py` (R10, R11):
  - `"drf_spectacular"` ao fim de `INSTALLED_APPS`.
  - `TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True, "OPTIONS": {}}]`, com comentário: só a página da Swagger UI usa template (R11). Se a página exigir algum *context processor*, acrescentar só o necessário e anotar no handoff.
  - No `REST_FRAMEWORK`: `"DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema"` (troca para a classe própria na T008, para este commit não depender de código que ainda não existe).
  - `SPECTACULAR_SETTINGS` com: `TITLE = "API de Consultas · Lacrei Saúde"`; `DESCRIPTION` em pt-BR com linguagem neutra (o que a API faz; autenticação Bearer com o token de `/api/v1/auth/token/`; formato do envelope de erro; **o 405 `method_not_allowed` no envelope para métodos que a rota não aceita**, R10; limites de requisição e 429; paginação); `VERSION = "v1"` (versão das rotas, não o commit; o commit fica no health); `SERVE_INCLUDE_SCHEMA = False` (as rotas `schema/` e `docs/` não entram no próprio schema); `SERVE_PERMISSIONS = ["rest_framework.permissions.AllowAny"]` (exceção "documentação da API" da P3, explícita); `SERVE_AUTHENTICATION = []` (token inválido no cabeçalho é ignorado); `COMPONENT_SPLIT_REQUEST = True`; `SWAGGER_UI_DIST = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.33.1"`; `SWAGGER_UI_FAVICON_HREF = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.33.1/favicon-32x32.png"`; `SWAGGER_UI_SETTINGS = {"persistAuthorization": False}` (o token não fica no `localStorage`).
  - Verificação: `poetry run python manage.py check` sem problemas; suíte inteira verde. O `check --deploy` falha com avisos do schema até a T011 (armadilha 7).
  - Cobre: FR-020, FR-027 (título e descrição), FR-029 (sem origem nova), R10, R11.
  - Commit: `build(config): drf-spectacular, templates e settings do schema`
- [X] T004 [US2] Em `apps/core/views.py`, criar as views das rotas de documentação (armadilha 6):
  - `ErrosEmJsonMixin`: sobrescreve `handle_exception(self, exc)`: chama o `super()` e, na resposta de erro, define `self.request.accepted_renderer = JSONRenderer()` e `self.request.accepted_media_type = "application/json"`, para 405, 429 e qualquer outro erro saírem no envelope JSON (o handler de exceções já monta o envelope). Docstring explicando por quê.
  - `SchemaView(ErrosEmJsonMixin, SpectacularJSONAPIView)` e `DocumentacaoView(ErrosEmJsonMixin, SpectacularSwaggerView)`, ambas com `http_method_names = ["get"]` (como o health) e docstring citando a exceção "documentação da API" da P3. Sem `permission_classes` nem `authentication_classes` próprios (vêm de `SERVE_PERMISSIONS` e `SERVE_AUTHENTICATION`).
  - **T004 só fica pronta junto com T005** (a rota precisa estar ligada para os testes HTTP da T006); a verificação desta tarefa é `manage.py check` e a suíte verde (mesmo padrão da T007/T008 da spec 004).
  - Cobre: FR-020 (erros no envelope JSON), P4, contracts/openapi.md (405 no envelope).
  - Commit: `feat(core): views do schema e da documentação com erros no envelope JSON`
- [X] T005 [US2] [compartilhado] Em `config/urls.py`, acrescentar, antes dos includes das apps: `path("api/v1/schema/", SchemaView.as_view(), name="schema")` e `path("api/v1/docs/", DocumentacaoView.as_view(url_name="schema"), name="docs")`, importando de `apps.core.views`. Nada mais.
  - Verificação: com `runserver`, `curl -i http://localhost:8000/api/v1/schema/` → 200 em JSON; suíte verde.
  - Cobre: FR-020, plan.md (Arquivos compartilhados).
  - Commit: `build(config): rotas schema/ e docs/ em /api/v1/`
- [X] T006 [US2] Testes em `apps/core/tests/test_documentacao.py` (`APITestCase`, `EnvelopeAssertionsMixin` de `apps/core/tests/utils.py`):
  - `test_schema_responde_200_em_openapi_json_sem_token` (`Content-Type` começa com `application/vnd.oai.openapi+json`; `openapi` começa com `3.0`; `/api/v1/health/` em `paths`);
  - `test_documentacao_responde_200_em_html_sem_token` (`text/html`; o HTML cita `swagger-ui-dist@5.33.1` e `/api/v1/schema/`);
  - `test_token_invalido_no_cabecalho_e_ignorado_nas_rotas_de_documentacao` (subTest nas duas rotas, `Authorization: Bearer invalido` → 200, não 401);
  - `test_outros_metodos_retornam_405_no_envelope_json` (subTest `POST`, `PUT`, `PATCH`, `DELETE` nas duas rotas; `assertEnvelope(..., 405, "method_not_allowed")` e `Content-Type` `application/json`);
  - `test_rotas_de_documentacao_sem_barra_final_retornam_404_no_envelope` (subTest);
  - `test_limite_anonimo_nas_rotas_de_documentacao_responde_429_no_envelope_json` (armadilha 3: `override_settings(CACHES=LocMemCache)` e `THROTTLE_RATES` com `anon` baixo por `mock.patch.object`; o pedido acima do limite → `assertEnvelope(..., 429, "throttled")` com `Content-Type` `application/json` na página `docs/`);
  - `test_documentacao_nao_guarda_o_token_no_navegador` (o HTML não contém `"persistAuthorization": true`);
  - `test_documentacao_nao_libera_origem_no_cors` (pedido com `Origin: https://outra.exemplo.org` → sem `Access-Control-Allow-Origin`);
  - `test_rotas_de_dados_continuam_exigindo_token` (subTest `GET /api/v1/profissionais/` e `GET /api/v1/consultas/` sem token → 401: nenhuma rota nova pública além das duas);
  - `test_parametros_lang_e_version_nao_sao_refletidos_sem_escape` (subTest nas duas rotas com `?lang=<script>alert(1)</script>` e `?version=<script>alert(1)</script>`: resposta diferente de 500 e, na página, o texto `<script>alert(1)</script>` não aparece cru no HTML). As views do drf-spectacular leem esses parâmetros da query string sem serializer (P3, achado C1 do analyze). Se o teste falhar, a view própria da T004 descarta os dois parâmetros antes de chamar o `super()`, e o desvio vai para a T042.
  - Ajustar código só se algum teste revelar defeito.
  - Cobre: US2-AS1; FR-020, FR-029 (CORS); P2 (200, 405, 404, 401 ausente, 429); P3 (entrada da query string nas rotas públicas).
  - Commit: `test(core): rotas de documentação públicas com erros no envelope`
- [X] T007 [US2] Criar `apps/core/schema.py` (type hints, docstrings) e as anotações das rotas da 001 e da 002, conforme [contracts/openapi.md](contracts/openapi.md) e R10:
  - `ErroSerializer` (`code = ChoiceField(choices=sorted(MENSAGENS))`, `message = CharField()`, `details = JSONField(allow_null=True)`, `request_id = CharField()`) e `ErroEnvelopeSerializer` (`error = ErroSerializer()`), registrado como componente `ErroEnvelope` (`@extend_schema_serializer` ou `component_name`); só documentação, nunca usado para validar.
  - `SaudeSerializer` (`status` e `database` como `ChoiceField(choices=["ok", "unavailable"])`, `environment = ChoiceField(choices=APP_ENV_CHOICES)`, `version = CharField()`), componente `Saude`.
  - Função `resposta_de_erro(descricao: str, exemplos: list[OpenApiExample] | None = None) -> OpenApiResponse` com o `ErroEnvelopeSerializer`; função `exemplo_de_erro(nome: str, code: str, details: dict | None, status: int) -> OpenApiExample` que monta o envelope com `mensagem_para(code, status)` de `apps/core/exceptions.py` e `request_id` fictício fixo.
  - `AutoSchemaLacrei(AutoSchema)`: sobrescreve `get_operation(...)`: chama o `super()` e acrescenta, **só se a resposta ainda não estiver declarada** (`setdefault`), as respostas de erro com o componente `ErroEnvelope` (registrado pelo `resolve_serializer`), com descrição em pt-BR: `401` se a view tem autenticadores e alguma permissão que não é `AllowAny`; `429` se a view tem classe de limite; `400` se o método tem corpo (`POST`, `PUT`, `PATCH`) ou se é lista com `filter_backends`; `404` se o caminho tem parâmetro (`{id}`) ou a resposta é paginada (página inexistente); `415` se o método tem corpo; `500` sempre. Não acrescenta `405` (vai na descrição geral, T003).
  - `apps/core/views.py`: `@extend_schema` no `HealthView.get` com `summary`/`description` em pt-BR, `auth=[]`, `responses={200: SaudeSerializer, 503: OpenApiResponse(SaudeSerializer, description="Banco indisponível: mesmo corpo de saúde, sem o envelope (P4).", examples=[...database "unavailable"...])}`.
  - `apps/core/autenticacao.py`: `@extend_schema` em `ObterTokenView.post` e `RenovarTokenView.post` (via `extend_schema_view` ou no método) com resumo em pt-BR, `auth=[]`, e as respostas `401` (obter: `authentication_failed`; renovar: `token_not_valid`, e `authentication_failed` para conta inativa ou apagada) e `429` com `resposta_de_erro` e exemplos. Se o suporte do drf-spectacular ao simplejwt não reconhecer os serializers herdados, declarar `request` e `responses[200]` também.
  - Verificação: `manage.py check`; suíte verde. O efeito só aparece com a T008.
  - Cobre: FR-021 a FR-024, FR-027; M-004, M-009; R10.
  - Commit: `feat(core): AutoSchema com envelope de erro e schema do health e do token`
- [X] T008 [US2] [compartilhado] Em `config/settings/base.py`, trocar `"DEFAULT_SCHEMA_CLASS"` para `"apps.core.schema.AutoSchemaLacrei"`. Nada mais.
  - Verificação: `poetry run python manage.py spectacular --validate --format openapi-json --file schema.json` sem erro (avisos de profissionais e consultas ainda podem aparecer; somem na T010 e T011); apagar o `schema.json`; suíte verde.
  - Cobre: FR-022, R10.
  - Commit: `build(config): AutoSchemaLacrei como gerador do schema`
- [X] T009 [US2] Testes em `apps/core/tests/test_schema.py` (`APITestCase`; o schema gerado em memória com `SchemaGenerator` de `drf_spectacular.generators`, uma vez por classe em `setUpClass`; helpers locais para percorrer operações):
  - `test_toda_rota_da_api_aparece_no_schema_com_os_mesmos_metodos` (lê as rotas de `get_resolver()` sob `api/v1/`, exceto `schema/` e `docs/`; para cada uma, os métodos da view — `http_method_names` permitidos e ações do roteador — são exatamente as operações do schema, **sem contar `HEAD` e `OPTIONS`**, que o DRF aceita em toda rota e o schema não lista; uma rota nova sem documentação reprova: FR-028, SC-001);
  - `test_toda_operacao_protegida_declara_401_no_envelope` (operação com `security` não vazia → `401` com `$ref` para `ErroEnvelope`);
  - `test_toda_operacao_declara_500_no_envelope`;
  - `test_toda_resposta_de_erro_usa_o_envelope_exceto_o_503_do_health` (todo status ≥ 400 aponta para `ErroEnvelope`, com a única exceção do `503` de `/api/v1/health/`);
  - `test_codes_do_envelope_sao_exatamente_os_de_mensagens` (enum de `code` do componente = `set(MENSAGENS)`);
  - `test_health_tem_200_e_503_com_o_corpo_de_saude_e_sem_seguranca` (FR-023);
  - `test_rotas_de_token_sem_seguranca_com_400_401_e_429` (FR-024; 401 com os `code` do contrato nos exemplos);
  - `test_rotas_protegidas_usam_o_esquema_bearer_jwt` (componente `securitySchemes.jwtAuth` do tipo `http`, `scheme` `bearer`, `bearerFormat` `JWT`);
  - `test_titulo_e_descricao_em_portugues_citam_o_405_no_envelope`;
  - `test_exemplos_nao_trazem_token_nem_email_real` (percorre todos os `examples`: nenhum texto com formato de JWT — três partes base64 separadas por ponto — e todo e-mail termina em `@exemplo.org`; FR-027).
  - Ajustar `schema.py` só se algum teste revelar defeito. Os testes de profissionais e consultas entram na T010 e T011.
  - Cobre: US2-AS2, AS3, AS4, AS6; FR-021 a FR-024, FR-027, FR-028; SC-001.
  - Commit: `test(core): cobertura do schema, envelope, health e token`
- [X] T010 [US2] Em `apps/profissionais/views.py`, documentar o `ProfissionalViewSet` com `@extend_schema_view` (contracts/openapi.md, [contrato de erros da 003](../003-profissionais/contracts/erros.md), ADR 0025):
  - `list`: `parameters=[FiltrosProfissionaisSerializer]` (de `apps/profissionais/filtros.py`; se o gerador não aceitar o serializer como parâmetros, usar `OpenApiParameter` um a um), e `400` com exemplos de filtro inválido (`MENSAGEM_ORDEM_INVALIDA`) e de parâmetro repetido (`details` com `MENSAGEM_PARAMETRO_REPETIDO` de `apps/core/parametros.py`).
  - `create`, `update`, `partial_update`: `409` com exemplos "e-mail já cadastrado" (`MENSAGEM_EMAIL_EM_USO`) e "registro já cadastrado" (`MENSAGEM_REGISTRO_EM_USO`), com o `details` igual ao do contrato.
  - `destroy`: `204` e `409` com o exemplo de exclusão com consulta que ainda não terminou (`MENSAGEM_EXCLUSAO_COM_CONSULTA` de `apps/consultas/services.py`).
  - `summary` e `description` em pt-BR para cada ação; `ENUM_NAME_OVERRIDES` em `SPECTACULAR_SETTINGS` **não** aqui (arquivo compartilhado): se o gerador avisar colisão de enum (profissão, UF), anotar e resolver na T011 junto das consultas.
  - Testes em `apps/core/tests/test_schema.py`: `test_lista_de_profissionais_descreve_filtros_ordem_e_paginacao` (parâmetros de `FiltrosProfissionaisSerializer`, `page`, `page_size`; resposta paginada com `count`, `next`, `previous`, `results`), `test_lista_de_profissionais_descreve_o_400_de_parametro_repetido`, `test_rotas_de_profissionais_descrevem_os_motivos_do_409` (subTest por operação; o `details` dos exemplos é igual ao das constantes dos serviços).
  - Nenhum comportamento muda: `poetry run python manage.py test apps.profissionais --noinput` verde.
  - Cobre: US2-AS5; FR-025, FR-026; M-011.
  - Commit: `feat(profissionais): schema OpenAPI com filtros, 400 repetido e motivos do 409`
- [X] T011 [US2] Em `apps/consultas/views.py`, documentar o `ConsultaViewSet` do mesmo jeito ([contrato de erros da 004](../004-consultas/contracts/erros.md)):
  - `list`: `parameters=[FiltrosConsultasSerializer]`; `400` com exemplos de período inválido (`MENSAGEM_PERIODO_INVALIDO`), ordem inválida e parâmetro repetido.
  - `create`: `409` horário que cruza outra consulta (`MENSAGEM_HORARIO_OCUPADO`).
  - `update`, `partial_update`: `409` com horário ocupado, consulta já começou (`MENSAGEM_CONSULTA_INICIADA`) e consulta cancelada (`MENSAGEM_CONSULTA_CANCELADA`).
  - `destroy`: `204` (cancelamento lógico, descrito em pt-BR) e `409` com consulta já começou e consulta cancelada.
  - Se houver aviso de colisão de nomes de enum, a correção em `SPECTACULAR_SETTINGS["ENUM_NAME_OVERRIDES"]` vai num **commit separado** `build(config): nomes dos enums do schema` antes do commit desta tarefa.
  - Testes em `apps/core/tests/test_schema.py`: `test_lista_de_consultas_descreve_filtros_ordem_e_paginacao`, `test_lista_de_consultas_descreve_o_400_de_parametro_repetido`, `test_rotas_de_consultas_descrevem_os_motivos_do_409` (subTest por operação, com as constantes).
  - **Fim da etapa 4**: `poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json` com código de saída 0 (apagar o arquivo depois) e o `check --deploy --fail-level WARNING` com as variáveis de produção da [configuração](contracts/configuracao.md) (ainda com as `POSTGRES_*`, que só saem na T015) sem alertas. Suíte inteira verde.
  - Cobre: US2-AS5; FR-015 (local), FR-025, FR-026; M-016; SC-001.
  - Commit: `feat(consultas): schema OpenAPI com filtros, 400 repetido e motivos do 409`
- [X] T012 [US2] [compartilhado] Em `.github/workflows/ci.yml`, job `lint`, novo passo **depois de "Gerar DJANGO_SECRET_KEY descartável"** e antes da checagem de produção (as settings de desenvolvimento leem a chave; não depender de a geração não usá-la): `- name: Schema OpenAPI sem avisos` com `run: poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json` (o arquivo fica no executor e não é versionado). Esse passo usa as settings de desenvolvimento do `manage.py` (sem banco: a geração não conecta). Nada mais.
  - Verificação: YAML válido com `poetry run python -c "import yaml,sys; yaml.safe_load(open(sys.argv[1], encoding='utf-8'))" .github/workflows/ci.yml` (o PyYAML veio com o drf-spectacular); E-016 (`grep -c "$(printf '\r')" .github/workflows/ci.yml` → 0).
  - Cobre: FR-015; US3-AS4; contracts/openapi.md (garantias automáticas).
  - Commit: `ci(cicd): schema OpenAPI validado sem avisos no job lint`

**Checkpoint**: documentação completa e protegida pela CI; nenhuma resposta da API mudou. Suíte
inteira verde.

---

## Phase 3: User Story 1 - Usar a API no ar por HTTPS: configuração de produção (Priority: P1) (etapas 6, 7, 8 e 10)

**Goal**: as settings de produção aceitam a conexão do Neon com TLS obrigatório, mostram o commit
publicado no health, contam os limites no banco e há um comando que confere a collation antes do
tráfego. A publicação em si é provada na fase 6 (PARADA).

**Independent Test** (local): testes de configuração verdes; `check --deploy` sem alertas com
`DATABASE_URL` fictícia (quickstart A3); `DATABASE_URL` local prevalece (A6). Em produção:
quickstart C12 a C15.

- [X] T013 [US1] [compartilhado] Em `config/env.py`, criar `env_database_url(name: str = "DATABASE_URL", *, exigir_tls: bool = False) -> dict[str, Any] | None` (R5, [configuracao.md](contracts/configuracao.md)), com `urllib.parse.urlsplit` e `unquote`:
  - variável ausente ou vazia → `None`;
  - esquema `postgres` ou `postgresql`, host e nome do banco obrigatórios, porta numérica (padrão 5432); senão `ImproperlyConfigured("DATABASE_URL inválida. Use postgres://usuario:senha@host:porta/banco.")`;
  - devolve `{"NAME", "USER", "PASSWORD", "HOST", "PORT", "OPTIONS"}`, com `OPTIONS = {"connect_timeout": 3}` mais **só** `sslmode` e `channel_binding` vindos da URL (outros parâmetros ignorados; `connect_timeout` da URL não substitui o 3, ADR 0006);
  - `exigir_tls=True` e `sslmode` ausente ou fora de `require`, `verify-ca`, `verify-full` → `ImproperlyConfigured("DATABASE_URL precisa de sslmode=require, verify-ca ou verify-full em produção.")`;
  - nenhuma mensagem repete a URL ou parte dela (armadilha 9). Type hints e docstring.
  - Função ainda sem uso; verificação: suíte verde.
  - Cobre: FR-004 (parte), R5.
  - Commit: `build(config): leitor de DATABASE_URL com TLS opcional`
- [X] T014 [US1] Testes da função em `apps/core/tests/test_database_url.py` (`APITestCase`, `mock.patch.dict(os.environ, ...)`):
  - `test_sem_database_url_devolve_none` (ausente e vazia);
  - `test_le_usuario_senha_host_porta_e_banco` (com senha que tem `%40` decodificada para `@`);
  - `test_porta_padrao_e_5432`;
  - `test_aceita_esquemas_postgres_e_postgresql`;
  - `test_url_invalida_falha_sem_repetir_o_valor` (subTest `mysql://u:senha-secreta@h/b`, sem host, sem banco, porta `abc`; mensagem exata do contrato e sem `senha-secreta`);
  - `test_so_sslmode_e_channel_binding_vao_para_options` (`?sslmode=require&channel_binding=require&application_name=x` → `OPTIONS` sem `application_name`);
  - `test_connect_timeout_continua_3_mesmo_com_valor_na_url`;
  - `test_exigir_tls_recusa_sslmode_ausente_ou_fraco` (subTest ausente, `disable`, `allow`, `prefer`; mensagem exata, sem a senha);
  - `test_exigir_tls_aceita_require_verify_ca_e_verify_full`.
  - Cobre: FR-004; contracts/configuracao.md (mensagens).
  - Commit: `test(core): leitura da DATABASE_URL e exigência de TLS`
- [X] T015 [US1] [compartilhado] Ligar a `DATABASE_URL` nas settings (R5, contracts/configuracao.md):
  - `config/settings/base.py`: se `env_database_url()` devolver dados, `DATABASES["default"]` usa esses valores (mantendo `ENGINE` e `CONN_MAX_AGE = 0`); se não, as `POSTGRES_*` de hoje. Comentário: `DATABASE_URL` prevalece.
  - `config/settings/production.py`: na lista de `require_env`, trocar `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` por `DATABASE_URL`; depois das obrigatórias, reler com `env_database_url(exigir_tls=True)` e aplicar em `DATABASES["default"]`.
  - **Ajuste obrigatório em testes existentes no mesmo commit** (única exceção à separação nesta spec, porque sem ele a suíte fica vermelha): em `apps/core/tests/test_configuracao.py` e `apps/core/tests/test_seguranca_producao.py`, `PRODUCAO_COMPLETA` troca as quatro `POSTGRES_*` por `"DATABASE_URL": "postgres://usuario:senha-secreta-de-teste@host-do-banco/banco?sslmode=require"`, e a mensagem esperada em `test_settings_de_producao_sem_variaveis_obrigatorias_falham_so_com_nomes` passa a ser `"Variáveis de ambiente obrigatórias ausentes: APP_ENV, DATABASE_URL, DJANGO_ALLOWED_HOSTS, DJANGO_SECRET_KEY"` (mudança prevista no contrato de configuração). Nenhum teste é apagado. Ajuste previsto no FR-034 (exceção da lista de variáveis obrigatórias de produção). Citar no handoff e nos "Desvios" (T042).
  - Verificação: suíte inteira verde; `check --deploy` com `DATABASE_URL=postgres://checagem:checagem@checagem/checagem?sslmode=require` no lugar das `POSTGRES_*` sem alertas.
  - Cobre: FR-002, FR-003, FR-004; R5.
  - Commit: `build(config): DATABASE_URL nas settings, obrigatória com TLS em produção`
- [X] T016 [US1] Testes das settings em `apps/core/tests/test_database_url.py` (com `importar_settings` de `apps/core/tests/utils.py`):
  - `test_database_url_prevalece_sobre_postgres` (base com as duas: `HOST` e `NAME` vêm da URL);
  - `test_sem_database_url_valem_as_postgres` (desenvolvimento e compose não mudam);
  - `test_producao_exige_database_url` (produção só com `POSTGRES_*` → mensagem cita `DATABASE_URL`);
  - `test_producao_recusa_database_url_sem_tls` (mensagem exata, sem a senha);
  - `test_producao_com_tls_mantem_connect_timeout_e_conn_max_age_zero`.
  - Cobre: FR-004, FR-012 (a `DATABASE_URL` local prevalece, base do procedimento da primeira conta), R9.
  - Commit: `test(core): DATABASE_URL nas settings de cada ambiente`
- [X] T017 [US1] [compartilhado] Em `.github/workflows/ci.yml`, passo "Checagem de segurança de produção" do job `lint`: trocar `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` por `DATABASE_URL: postgres://checagem:checagem@checagem/checagem?sslmode=require`, mantendo o comentário de que são valores fictícios e a checagem não conecta. Nada mais.
  - Verificação: YAML válido e E-016 (como na T012); o mesmo comando local sem alertas.
  - Cobre: FR-002, FR-014; contracts/deploy.md (job `lint`).
  - Commit: `ci(cicd): checagem de produção com DATABASE_URL fictícia`
- [X] T018 [US1] [compartilhado] Em `.env.example`, depois de `POSTGRES_PORT`, acrescentar `DATABASE_URL` **comentada**, com o exemplo `# DATABASE_URL=postgres://lacrei:senha-local-de-exemplo@localhost:5432/lacrei_consultas` e a explicação: opcional fora de produção; se definida, prevalece sobre as `POSTGRES_*`; obrigatória em produção, com `sslmode=require` ou mais forte; é segredo (tem a senha). Nada mais.
  - Verificação: `cp .env.example` não muda o comportamento local (a linha está comentada); E-016.
  - Cobre: FR-003; contracts/configuracao.md (`.env.example`).
  - Commit: `build(config): DATABASE_URL documentada no .env.example`
- [X] T019 [US1] [compartilhado] Em `config/settings/base.py`: `APP_VERSION = env_str("APP_VERSION", "") or env_str("RENDER_GIT_COMMIT", "") or "dev"`, com comentário (R8: a CI define `APP_VERSION` no build; no Render a imagem é construída sem ela e vale o commit que o Render informa). Nada mais.
  - Verificação: suíte verde (o teste da 001 `test_health_version_vale_dev_sem_app_version` continua passando sem `RENDER_GIT_COMMIT` no ambiente local).
  - Cobre: FR-010, R8.
  - Commit: `build(config): versão do health pelo RENDER_GIT_COMMIT sem APP_VERSION`
- [X] T020 [US1] [compartilhado] No `Dockerfile`, estágio `final`: `ARG APP_VERSION=` (vazio, hoje `dev`), com comentário (armadilha 11). Nada mais.
  - Verificação: `docker build -t lacrei:versao .` e `docker run --rm --entrypoint python lacrei:versao -c "import os; print(repr(os.environ['APP_VERSION']))"` → `''`; `docker build --build-arg APP_VERSION=abc123 ...` → `'abc123'`. E-016.
  - Cobre: FR-010, FR-017 (a imagem do Render não fixa `dev`).
  - Commit: `build(docker): APP_VERSION vazia por padrão na imagem`
- [X] T021 [US1] Testes em `apps/core/tests/test_configuracao.py`, nova classe `VersaoTests` (com `importar_settings`):
  - `test_versao_usa_app_version_quando_definida` (com `RENDER_GIT_COMMIT` também definida: vale `APP_VERSION`);
  - `test_versao_usa_render_git_commit_sem_app_version` (subTest ausente e vazia, armadilha 11);
  - `test_versao_e_dev_sem_app_version_nem_render_git_commit`;
  - `test_dockerfile_nao_fixa_versao_dev` (lê o `Dockerfile` da raiz: há `ARG APP_VERSION=` sem valor e nenhuma linha `ARG APP_VERSION=dev`).
  - Cobre: FR-010; R8.
  - Commit: `test(core): ordem de leitura da versão do health`
- [X] T022 [US1] [compartilhado] Cache em banco em produção (R6, contracts/configuracao.md):
  - `config/settings/production.py`: `CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "cache_limites", "OPTIONS": {"MAX_ENTRIES": 10000, "CULL_FREQUENCY": 3}}}`, com comentário: contagem dos limites compartilhada entre processos e preservada nos deploys; tabela criada por `createcachetable` no job de deploy; pedidos simultâneos do mesmo cliente podem passar alguns a mais (FR-007, M-023); `MAX_ENTRIES` acima do padrão 300 para não apagar contagens em andamento.
  - `config/settings/base.py`: atualizar o comentário do `CACHES` (hoje diz "cache compartilhado fica para a 005") para "produção usa cache em banco (production.py)".
  - Verificação: suíte verde; `check --deploy` sem alertas.
  - Cobre: FR-007 (contagem no banco), M-007; R6.
  - Commit: `build(config): limites de requisição contados em cache no banco em produção`
- [X] T023 [US1] [compartilhado] Em `config/settings/production.py`, atualizar só o comentário de `SECURE_REDIRECT_EXEMPT` (M-008, R7, armadilha 5): a exceção fica porque a verificação de saúde do Render conta 3xx como saudável; sem ela, uma versão sem banco responderia 301 e entraria no tráfego; o público não alcança HTTP puro porque a borda do Render redireciona para HTTPS. Valor da setting sem mudança (o teste `test_producao_define_redirect_hsts_proxy_e_cookies_seguros` continua igual).
  - Cobre: FR-008, FR-011; M-008.
  - Commit: `docs(config): motivo da exceção do health no redirecionamento HTTPS`
- [X] T024 [US1] Testes em `apps/core/tests/test_configuracao.py`, nova classe `CacheDeProducaoTests`:
  - `test_producao_usa_cache_em_banco_com_10000_entradas` (`importar_settings` de produção com `PRODUCAO_COMPLETA` → `BACKEND`, `LOCATION`, `MAX_ENTRIES`, `CULL_FREQUENCY`);
  - `test_desenvolvimento_continua_com_cache_em_memoria`;
  - `test_limite_de_token_conta_no_cache_em_banco` (armadilhas 3 e 10: `override_settings(CACHES=DatabaseCache com LOCATION "cache_limites_teste")`, `call_command("createcachetable")` no `setUp`, `THROTTLE_RATES` com `auth_token` `5/min` por `mock.patch.object`; 6 pedidos de token com senha errada → 5 respostas 401 e a 6ª 429 no envelope);
  - `test_contagem_fica_no_banco_e_vale_para_outra_instancia_do_cache` (depois de 3 pedidos, uma instância **nova** de `DatabaseCache("cache_limites_teste", {})` lê a chave do limite com 3 horários: a contagem não está na memória do processo).
  - Cobre: FR-007 (pedidos em sequência contados exatamente); M-007; edge case "mais de uma instância ou processo".
  - Commit: `test(core): cache em banco dos limites de requisição em produção`
- [X] T025 [US1] Criar `apps/core/management/commands/conferir_banco.py` (type hints, docstring) e `apps/core/tests/test_conferir_banco.py` (R3, R4, armadilha 8):
  - `COLLATION_DOS_NOMES = "pt-BR-x-icu"` no módulo (mesma da ordem por nome em `apps/profissionais/filtros.py`); `Command.handle` faz, dentro de `transaction.atomic()`, `list(Profissional.objects.order_by(Collate(F("nome_social"), COLLATION_DOS_NOMES)).values_list("pk", flat=True)[:1])`. Sucesso: imprime `Banco conferido: collation pt-BR-x-icu disponível.` e sai com 0. `DatabaseError`: `CommandError` com `A collation pt-BR-x-icu não existe no banco. A lista de profissionais ordenada por nome falharia. Veja research.md R4 da spec 005.` (sem repetir a mensagem do banco), código 1. Só ORM, sem SQL próprio.
  - Testes (`APITestCase`, `call_command` com `stdout`): `test_conferir_banco_passa_com_a_collation_do_postgresql` (o `postgres:17-alpine` tem ICU); `test_conferir_banco_passa_com_tabela_vazia`; `test_conferir_banco_falha_com_collation_inexistente` (`mock.patch` de `COLLATION_DOS_NOMES` para `"xx-nao-existe-x-icu"` → `CommandError` com a mensagem; depois, uma consulta qualquer pelo ORM ainda funciona no mesmo teste, provando que a transação não ficou abortada).
  - Cobre: FR-005, M-010; edge case "collation ICU ausente no banco" (detectada antes do tráfego, pelo job da T028).
  - Commit: `feat(core): comando conferir_banco para a collation pt-BR-x-icu`

**Checkpoint**: produção configurável por variáveis, sem mudar desenvolvimento, compose nem CI de
testes. Suíte inteira verde; `check --deploy` sem alertas com `DATABASE_URL` fictícia.

---

## Phase 4: User Story 3 - Publicar cada mudança aprovada sem passo manual (Priority: P1) (etapas 9 e 11)

**Goal**: a imagem não migra ao subir; a CI, só em push na `main` e com lint, testes e build verdes,
migra o Neon, cria a tabela de cache, confere a collation, chama o gancho do Render com o commit
exato e espera o health mostrar esse commit.

**Independent Test**: local, quickstart A5 (compose migra; imagem sozinha não). Em produção, o
primeiro merge com o job `deploy` verde (fase 6).

- [X] T026 [US3] [compartilhado] Migrations fora da subida da imagem (R3, M-005, ADR 0007):
  - `docker/entrypoint.sh`: manter `wait_for_db`; trocar o `migrate` incondicional por `if [ "${RUN_MIGRATIONS_ON_START:-false}" = "true" ]; then python manage.py migrate --noinput; fi`; atualizar o comentário do topo (produção migra pelo job de deploy da CI; o compose liga a variável).
  - `docker-compose.yml`, serviço `web`, `environment`: `RUN_MIGRATIONS_ON_START: "true"`.
  - Os dois no mesmo commit (um sem o outro deixaria o compose sem migrar). Conferir LF no `entrypoint.sh` (armadilha 1: CRLF quebra o `sh`).
  - Verificação: `docker compose up --build` → o log do `web` mostra o `migrate`; quickstart A5 (imagem sozinha → sem `migrate`).
  - Cobre: FR-006 (a imagem não migra), M-005; US3-AS5.
  - Commit: `build(docker): migrations na subida só com RUN_MIGRATIONS_ON_START`
- [X] T027 [US3] Testes em `apps/core/tests/test_entrypoint.py` (`APITestCase`, só lendo arquivos, sem Docker):
  - `test_entrypoint_so_migra_com_run_migrations_on_start` (a linha do `migrate` está dentro do `if` que compara `RUN_MIGRATIONS_ON_START` com `true`, e não há `migrate` fora dele);
  - `test_entrypoint_sempre_espera_o_banco_e_entrega_para_o_cmd` (`wait_for_db` fora do `if`; última linha `exec "$@"`);
  - `test_entrypoint_tem_fim_de_linha_lf` (nenhum `\r`, E-016);
  - `test_compose_liga_as_migrations_na_subida_do_web` (o `docker-compose.yml` define `RUN_MIGRATIONS_ON_START: "true"` no `web`; leitura com `yaml.safe_load`).
  - Cobre: FR-006; M-005.
  - Commit: `test(core): entrypoint migra só com a variável e compose a liga`
- [X] T028 [US3] [compartilhado] Em `.github/workflows/ci.yml`, conforme [contracts/deploy.md](contracts/deploy.md) e R2:
  - `concurrency` do workflow: `cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}`, com comentário (cancelar na `main` interromperia migrations).
  - Job novo `deploy`: `needs: [lint, test, build]`; `if: github.event_name == 'push' && github.ref == 'refs/heads/main'`; `environment: producao`; `concurrency: {group: deploy-producao, cancel-in-progress: false}`; `runs-on: ubuntu-latest`; sem `permissions` além do `contents: read` do workflow.
  - Passos: checkout; Python 3.13; cache e instalação do Poetry como nos outros jobs; `poetry install --only main --no-interaction` (o projeto usa `package-mode = false`, então não precisa de `--no-root`); chave descartável `DJANGO_SECRET_KEY` mascarada (como no `lint`); depois, com `env` `DJANGO_SETTINGS_MODULE: config.settings.production`, `APP_ENV: production`, `DATABASE_URL: ${{ secrets.DATABASE_URL }}` e `DJANGO_ALLOWED_HOSTS` derivado de `vars.PRODUCAO_URL` (sem `https://`), três passos separados: `poetry run python manage.py migrate --noinput`, `poetry run python manage.py createcachetable`, `poetry run python manage.py conferir_banco` (qualquer erro encerra o job antes do gancho). Sempre `poetry run`: o Poetry instala no próprio ambiente virtual, e o `python` do executor não tem Django (achado U1 do analyze).
  - Passo do gancho: o segredo entra por `env: RENDER_DEPLOY_HOOK_URL: ${{ secrets.RENDER_DEPLOY_HOOK_URL }}`, nunca no texto do comando; `status=$(curl -sS -o /dev/null -w '%{http_code}' -X POST "${RENDER_DEPLOY_HOOK_URL}&ref=${GITHUB_SHA}")`; 200 e 202 seguem; qualquer outro código imprime só o código e sai com 1. Sem `set -x`, sem `-v`.
  - Passo da conferência de fumaça: laço em bash a cada 15 s, por até 720 s, com `curl -sS --max-time 10 "${PRODUCAO_URL}/api/v1/health/"`; passa quando o JSON tem `version == $GITHUB_SHA` e `environment == "production"` (ler com `jq`, que existe no `ubuntu-latest`); estourou o limite, imprime a última resposta do health (sem segredo) e sai com 1.
  - Comentários em pt-BR explicando cada passo, as duas credenciais (FR-019) e por que não há chave de API do Render (R2).
  - Verificação: YAML válido (como na T012); E-016; revisão manual de que nenhum `run:` contém `secrets.` diretamente. O job só roda de verdade na fase 6.
  - Cobre: FR-005 e FR-006 (antes do gancho), FR-016 a FR-019; US3-AS1, AS2, AS3, AS5; M-005.
  - Commit: `ci(cicd): job deploy na main com migrations, conferência do banco, gancho e fumaça`
  - Conferir antes do commit que os comandos de Django do job usam `poetry run` (U1).

**Checkpoint**: entrega contínua pronta no código; nada publicado ainda. Suíte inteira verde.

---

## Phase 5: User Stories 4 e 5 - Rollback e README (Priority: P2) (etapa 12)

**Goal**: procedimento de rollback e README para quem chega sem contexto; validação local
completa. Os valores que só existem depois do deploy ficam marcados como `a medir (T037)`.

**Independent Test**: uma pessoa sem contexto segue só o README e sobe a API localmente e roda os
testes (SC-005, parte local); o `docs/ROLLBACK.md` responde os quatro cenários da US4.

- [X] T029 [P] [US4] Criar `docs/ROLLBACK.md` (R12, FR-030), em pt-BR, passos numerados, para quem não acompanhou o projeto:
  - **Antes de tudo**: como identificar a última versão boa (`version` do health, página Deploys do Render, `git log` da `main`).
  - **Caminho 1, só código** (caso comum): rollback pelo painel do Render (só os 2 deploys anteriores no plano gratuito; reaproveita o build); mais antigo que isso: gancho com `ref=<sha bom>` (reconstrói, mais lento), sem colar a URL do gancho em lugar nenhum; conferir pelo `version` do health.
  - **Caminho 2, com migration já aplicada**: pela regra de compatibilidade do FR-006 (coluna nova com padrão ou opcional; remoção só no deploy seguinte), voltar só o código e corrigir para a frente; reverter a migration (`migrate <app> <anterior>` do computador da pessoa responsável, como na primeira conta) só se ela destruir ou corromper dados, e depois da restauração; como escolher.
  - **Caminho 3, dados corrompidos**: restauração do Neon para um momento anterior (console, página Restore), janela de até 6 h no plano gratuito, o que se perde, a branch de cópia `_old_`; como conferir a integridade (health, contagens pela API).
  - **Caminho 4, impedir a volta do defeito**: `git revert` do merge num PR novo; registrar como E-NNN em `docs/DECISOES_E_ERROS.md`.
  - **Segredo exposto por engano** (edge case): como trocar `DJANGO_SECRET_KEY` (todos os tokens emitidos deixam de valer), a senha do Neon (atualizar `DATABASE_URL` no Render **e** no ambiente `producao` do GitHub) e regenerar o gancho do Render (atualizar o segredo).
  - Seção "Ensaio" com o tempo `a medir (T037)` (FR-031).
  - Cobre: US4-AS1 a AS4; FR-030; edge case "segredo exposto".
  - Commit: `docs(rollback): procedimento de rollback de código, migration e banco`
- [X] T030 [P] [US5] Atualizar `README.md` (FR-032, P7), mantendo o que já existe das specs 001 a 004:
  - o que a API faz (um parágrafo); endereços de produção, da documentação (`/api/v1/docs/`) e do schema (`/api/v1/schema/`), com o domínio `a definir (T037)`;
  - execução local com contêiner e testes (conferir que continua completo sem outro arquivo, US5-AS2), incluindo a página de documentação local;
  - tabela de variáveis de ambiente com nome e propósito, **sem valor secreto**, incluindo `DATABASE_URL`, `RUN_MIGRATIONS_ON_START`, `RENDER_GIT_COMMIT` (lida, não definida) e as do Render de [configuracao.md](contracts/configuracao.md#produção-render) (`PORT=8000`, `WEB_CONCURRENCY=2`, `THROTTLE_NUM_PROXIES` `a medir (T037)`), e CORS de produção vazio até a spec 007;
  - fluxo de CI e deploy (jobs, só na `main`, migrations antes do gancho, conferência de fumaça, deploy automático do Render desligado) e a regra de migration compatível com a versão anterior (FR-006);
  - link para `docs/ROLLBACK.md`; criação da primeira conta em produção (R9, sem shell: `read -rs`, `createsuperuser`, `unset`);
  - plano gratuito: suspensão do serviço (15 min) e do banco (5 min), primeira chamada `a medir (T037)`; com o banco fora por mais de 15 s o Render tira a instância do tráfego (R7);
  - links para `docs/ROADMAP.md`, `docs/DECISOES_E_ERROS.md` e `docs/adr/`.
  - Cobre: US5-AS1 a AS5; FR-003, FR-012 (procedimento), FR-032; edge cases "primeira requisição depois de tempo parado" e "CORS em produção".
  - Commit: `docs(readme): produção, documentação da API, deploy, variáveis e primeira conta`
- [X] T031 [P] [compartilhado] `.env.example` final: acrescentar `RUN_MIGRATIONS_ON_START` **comentada** (`# RUN_MIGRATIONS_ON_START=true`, explicando que o compose já define e que produção nunca migra ao subir); no comentário de `APP_VERSION`, citar que sem ela vale `RENDER_GIT_COMMIT` (Render) e depois `dev`; no comentário de `THROTTLE_NUM_PROXIES`, citar que no Render o valor é o medido no primeiro deploy (README). Nenhum valor ativo muda.
  - Cobre: FR-003; contracts/configuracao.md (`.env.example`).
  - Commit: `build(config): RUN_MIGRATIONS_ON_START e versão no .env.example`
- [X] T032 Validar o [quickstart.md](quickstart.md), **parte A** (passos 1 a 6), com `docker compose up --build` (sem sobrescrever o `.env` local; nunca `docker compose down -v`; armadilhas 2 e 4). Conferir a cobertura total (SC-008: ≥ 70%, meta 85%) e anotar o número de testes. Pedir à pessoa responsável, se quiser, que siga só o README e anote o tempo (SC-005, parte local). Se algum passo falhar, corrigir na tarefa responsável com commit próprio e registrar o erro (E-021 em diante) para a T042.
  - Cobre: FR-034, SC-001, SC-008; US2 (validação local); quickstart A.
  - Commit: nenhum, salvo correções.

**Checkpoint**: tudo o que não depende de conta externa está pronto e validado. Suíte inteira
verde. **Bom ponto para passar o bastão.**

---

## Phase 6: PARADA - Ações externas e medições em produção (etapa 13)

**Purpose**: publicar a API (quickstart partes B e C). **Nenhuma ação externa sem confirmação
explícita da pessoa responsável**, pedida uma a uma; os agentes preparam comandos e conferem
resultados, nunca criam conta, serviço, banco ou segredo, nunca publicam a branch por conta
própria e nunca leem nem colam valores secretos.

**Decisão a tomar com a pessoa responsável no início desta fase** (afeta a ordem das tarefas
T035 a T037 e da T045): o primeiro deploy acontece (a) **antes do merge**, pelo painel do Render,
com `migrate`, `createcachetable` e `conferir_banco` rodados do computador da pessoa responsável
(quickstart passo 10, alternativa), o que permite medir quase tudo e documentar no próprio PR; ou
(b) **depois do merge** deste PR, pelo job `deploy`, com as medições e os valores voltando num PR
de acompanhamento. O tempo do merge até a produção (SC-002) e o job `deploy` verde (FR-016,
FR-018) só podem ser medidos num push real na `main`, em qualquer das duas opções. Publicar a
branch (`git push`) também é ação externa e exige confirmação.

- [X] T033 **PARADA** Neon (quickstart passo 7, feito pela pessoa responsável): projeto no plano Free com **PostgreSQL 17** (o padrão do Neon é 18). No editor SQL do Neon: `SHOW server_version;` → começa com `17`; `SELECT collname FROM pg_collation WHERE collname = 'pt-BR-x-icu';` → **1 linha**. Conexão **direta** (sem `-pooler`) e região anotadas pela pessoa (a URL nunca vem para o agente nem para arquivo).
  - Se a versão não for 17: PARAR (ADR 0009).
  - **Se a collation não existir: PARAR.** O plano B (migration com `CreateCollation("pt-BR-x-icu", provider="icu", locale="pt-BR")`, R4) precisa da decisão da pessoa responsável antes de qualquer código; se aprovado, vira tarefa nova com teste e ADR.
  - Cobre: FR-001 (PostgreSQL 17), FR-005, M-010.
  - Commit: nenhum (resultado anotado no handoff, sem segredo).
- [X] T034 **PARADA** Render e GitHub (quickstart passos 8 e 9, feitos pela pessoa responsável, com a lista preparada pelo agente a partir de [deploy.md](contracts/deploy.md) e [configuracao.md](contracts/configuracao.md#produção-render)): Web Service Docker, Free, Auto-Deploy **Off**, Health Check Path `/api/v1/health/`, região do Neon; variáveis `APP_ENV`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS` vazia, `THROTTLE_NUM_PROXIES=1`, taxas da 002, `PORT=8000`, `WEB_CONCURRENCY=2`. No GitHub: ambiente `producao` com regra de branch só `main`, segredos `RENDER_DEPLOY_HOOK_URL` e `DATABASE_URL`, variável `PRODUCAO_URL`. Tomar aqui a decisão (a) ou (b) do topo da fase.
  - Cobre: FR-001, FR-002, FR-003, FR-011, FR-016 (auto-deploy desligado), FR-019; R1.
  - Commit: nenhum.
- [ ] T035 **PARADA** Primeiro deploy e primeira conta (quickstart passos 10 e 11), na opção escolhida na T034, cada passo com confirmação: deploy (painel ou merge); conferir no log de subida do gunicorn que `WEB_CONCURRENCY` efetivo é 2 (R1) e que **não** houve `migrate`; primeira conta pelo procedimento de [deploy.md](contracts/deploy.md#primeira-conta-da-api-fr-012), digitado pela pessoa responsável no próprio terminal.
  - Cobre: FR-001, FR-006, FR-012, FR-016 a FR-018 (se pela `main`); US1-AS1; US3-AS1, AS5.
  - Commit: nenhum.
- [ ] T036 **PARADA** Validação em produção (quickstart parte C, passos 12 a 25), com a pessoa responsável; cada ação que mexe em conta externa (gancho, troca de senha no Neon, remover variável no Render, commit de ensaio) só com confirmação. Anotar em `specs/005-cicd-docs/handoff.md` (sem segredo, sem IP): SHA e horários; tempo do merge até a produção (C14, SC-002, se pela `main`); resultado do HTTPS (C13: 401 e não 301; se 301 em laço, PARAR); quickstart da 004 contra produção (C15, SC-006, com a lista por nome → 200, US1-AS4); `THROTTLE_NUM_PROXIES` que passou nos dois testes (C16, com redeploy a cada troca); contagem preservada no deploy (C17); documentação em produção criando uma consulta (C18, FR-029, US2-AS7); primeira chamada depois de 6 min e de 16 min parado (C19); 10 chamadas do health (C20, SC-004); `nslookup` do host do Neon (número de endereços) e 5 tempos do 503 com a senha trocada (C21, FR-009); logs em JSON com o `request_id` de um erro (C22, FR-013, US1-AS5); variável ausente mantém a versão anterior (C23, FR-011, US3-AS6); ensaio de rollback seguindo o `docs/ROLLBACK.md` com o tempo (C24, FR-031, SC-003); busca de segredos no repositório, no histórico (`git log -p main..HEAD`) e nos logs dos jobs `deploy` (C25, SC-007). Passo que falhar: PARAR, corrigir em tarefa nova com commit próprio e registrar o erro (E-021 em diante).
  - Cobre: FR-005, FR-007 a FR-011, FR-013, FR-029, FR-031; SC-002 a SC-007; US1-AS1 a AS5; US2-AS7; US3-AS1, AS6; US4 (ensaio).
  - Commit: `chore(handoff): medições da spec 005 em produção` (só o `handoff.md`).
- [ ] T037 Levar os valores medidos para os documentos: `README.md` (endereço de produção, `THROTTLE_NUM_PROXIES`, tempo do merge até a produção, primeira chamada depois de parado, `sslmode` usado, se `verify-full` funcionou, R5) e `docs/ROLLBACK.md` (tempo do ensaio, SC-003). Os valores que vão para ADRs (503 medido, número de endereços, `THROTTLE_NUM_PROXIES`) entram nas T038 a T041. Se a opção (b) da fase deixar algum valor para depois do merge, escrever `a medir no primeiro deploy pela main` e registrar a pendência no handoff.
  - Cobre: FR-031, FR-032; SC-002, SC-003, SC-004 (registro).
  - Commit: `docs(cicd): valores medidos em produção no README e no rollback`

**Checkpoint**: API no ar, documentada e com rollback ensaiado; valores medidos registrados.

---

## Phase 7: Polish - Documentação da spec, converge e PR (etapa 14)

- [X] T038 [P] Escrever `docs/adr/0026-deploy-pela-ci-com-gancho-do-render-no-commit-exato.md` (R2, R3, R4, R9: job `deploy` só na `main` depois de lint, testes e build; migrations, `createcachetable` e `conferir_banco` antes do gancho; `ref=<sha>`; espera pelo health em até 12 min; concorrência; primeira conta do computador da pessoa responsável; fecha M-005 e M-010) e `docs/adr/0027-conexao-por-database-url-com-leitor-proprio-e-tls-obrigatorio.md` (R5: leitor próprio, prevalece sobre `POSTGRES_*`, `sslmode` mínimo em produção, conexão direta sem pooler, `connect_timeout` fixo; `sslmode` usado medido na T036). Modelo `docs/adr/0000-modelo.md`, uma página cada, "Do que abrimos mão" preenchido (0026: falha de build só aparece como tempo esgotado; migrations rodam fora do Render, com a conexão do banco num segundo lugar, o GitHub; 0027: ~25 linhas de leitor próprio em vez de `dj-database-url`; sem pooler, limite de conexões com mais instâncias, M-024). **Só os arquivos dos ADRs** (o índice vai na T042).
  - Cobre: FR-033, P7.
  - Commit: `docs(adr): 0026 deploy pela CI e 0027 conexão por DATABASE_URL`
- [X] T039 [P] Escrever `docs/adr/0028-limites-com-cache-em-banco-e-num-proxies-medido.md` (R6: `DatabaseCache`, `MAX_ENTRIES` 10 000, `THROTTLE_NUM_PROXIES` medido na T036 e como foi medido; fecha M-007; "Do que abrimos mão": pedidos simultâneos do mesmo cliente podem passar alguns a mais, M-023; uma contagem da tabela a cada gravação; a tabela guarda IP até a janela vencer) e `docs/adr/0029-health-isento-do-https-no-render-e-503-medido.md` (R7: 3xx contado como saudável; exceção mantida; tempos do 503 e número de endereços medidos na T036; fecha M-008 e a medição do ADR 0006; "Do que abrimos mão": health por HTTP interno; com o banco fora por mais de 15 s o Render tira a instância e o cliente vê a página do Render, M-025). **Só os arquivos dos ADRs**.
  - Cobre: FR-007, FR-008, FR-009, FR-033.
  - Commit: `docs(adr): 0028 limites em cache no banco e 0029 health no Render`
- [X] T040 [P] Escrever `docs/adr/0030-versao-do-health-pelo-render-git-commit.md` (R8; ajusta o ADR 0003; "Do que abrimos mão": a imagem construída fora da CI e do Render mostra `dev`), `docs/adr/0031-schema-openapi-com-drf-spectacular-e-autoschema-propria.md` (R10: drf-spectacular, `AutoSchemaLacrei`, 409 e 400 escritos à mão com as constantes, teste de cobertura de rotas, `--fail-on-warn` na CI; fecha M-004, M-009, M-011, M-016; "Do que abrimos mão": dependência nova com DRF 3.18 fora da lista oficial; exemplos escritos à mão podem envelhecer onde o teste não alcança; 405 só na descrição geral) e `docs/adr/0032-swagger-ui-publica-de-cdn-com-versao-fixa.md` (R11 e a interpretação da P4 confirmada em 2026-12-10: só o 200 da página é HTML, erros no envelope, inclusive pela subclasse da armadilha 6; "Do que abrimos mão": script de terceiro na nossa origem, M-022; o token colado precisa ser colado de novo a cada recarga). **Só os arquivos dos ADRs**.
  - Cobre: FR-010, FR-020 a FR-028, FR-033.
  - Commit: `docs(adr): 0030 versão pelo commit, 0031 schema OpenAPI e 0032 Swagger UI`
- [X] T041 [P] Notas de encerramento nos ADRs antigos (FR-033), uma linha cada no fim do arquivo, apontando o ADR que fechou a pendência: `docs/adr/0003-...` (versão pelo `RENDER_GIT_COMMIT` → ADR 0030), `0006-...` (503 medido com o Neon → ADR 0029; se o host do Neon resolver para mais de um endereço, o pior caso calculado), `0007-...` (migrations fora do entrypoint → ADR 0026), `0013-...` (cache em banco e `THROTTLE_NUM_PROXIES` → ADR 0028), `0015-...` (exceção do health mantida → ADR 0029), `0019-...` (collation conferida no Neon e a cada deploy → ADR 0026). Não reescrever o conteúdo histórico.
  - Cobre: FR-033.
  - Commit: `docs(adr): notas de encerramento das pendências da 005 nos ADRs 0003 a 0019`
- [X] T042 Atualizar `docs/DECISOES_E_ERROS.md`:
  - índice dos ADRs com as linhas 0026 a 0032;
  - M-004, M-005, M-007, M-008, M-009, M-010, M-011 e M-016 com "**Resolvida na 005**" e o ADR de cada uma;
  - melhorias novas M-022 (Swagger UI servida pela própria API, sem script de terceiro), M-023 (limitador com contagem atômica por `F()`), M-024 (pooler do Neon e `CONN_MAX_AGE` com mais instâncias ou workers), M-025 (separar "viva" de "pronta" no health), com o texto do plan;
  - tabela "Dependências adicionadas": `drf-spectacular` `~0.30.0` (para quê, spec 005, transitivas anotadas na T001) e uma frase sobre o que ficou fora de propósito (sidecar, whitenoise, `dj-database-url`, Redis);
  - erros encontrados a partir de E-021 (se houver);
  - seção "Desvios do `tasks.md` na spec 005" (pelo menos: a opção de deploy escolhida na fase 6 e qualquer tarefa acrescentada ou mudada durante o implement; as views próprias da armadilha 6 e o ajuste dos testes da T015 entraram no plan e na spec pelo analyze, e ficam citados como achados do analyze, não como desvio).
  - Cobre: FR-033, P7, P8.
  - Commit: `docs(decisoes): ADRs 0026 a 0032, melhorias resolvidas e novas da spec 005`
- [X] T043 Conferir `AGENTS.md` contra o que foi implementado: em Estrutura, `apps/core/` ganha `schema.py` (AutoSchema e componentes de documentação), `views.py` com as views de documentação e o comando `conferir_banco`; `docs/ROLLBACK.md` passa a existir; em Comandos, `poetry run python manage.py conferir_banco` e a nota de que `docker/entrypoint.sh` só migra com `RUN_MIGRATIONS_ON_START=true`; o comando da checagem de produção cita `DATABASE_URL` no lugar das `POSTGRES_*`. A linha de stack da 005 já existe (plan); ajustar só se algo mudou.
  - Cobre: coordenação entre agentes.
  - Commit: `docs(agents): estrutura e comandos da spec 005`
- [ ] T044 Rodar `/speckit-converge` para conferir o código contra spec, plan e contratos; implementar as tarefas que ele acrescentar antes de seguir.
  - Cobre: fluxo do CLAUDE.md (converge antes do PR).
- [ ] T045 Atualizar `docs/ROADMAP.md` (005 "em revisão", coluna "Branch / PR" com `` `005-cicd-docs` · [PR #N](link) ``), criar ou completar `specs/005-cicd-docs/handoff.md` pelo modelo do AGENTS.md (com os arquivos compartilhados alterados e as pendências da opção de deploy), busca final de segredos (SC-007: `git log -p main..HEAD` e a árvore, por `onrender.com/deploy`, `neon.tech`, `postgres://` com senha, `key=`), rebase na `origin/main` (conflito: PARAR e avisar). **PEDIR CONFIRMAÇÃO** antes do push da branch e antes de abrir o PR. PR para `main` com `gh`: o que mudou, como testar (curl do quickstart, sem segredo), checklist da Definição de Pronto e o rodapé do Claude Code. Acompanhar a CI até ficar verde (o job `deploy` não roda em PR); falha vira commit próprio e erro em `docs/DECISOES_E_ERROS.md`. Não fazer merge.
  - Cobre: P6, FR-014, SC-007, SC-008 (CI); regra do ROADMAP ("em revisão" ao abrir o PR); CLAUDE.md ("Ao terminar uma spec").
  - Commit: `docs(roadmap): spec 005 em revisão`

---

## Cobertura

### Requisitos funcionais

| Requisito | Tarefas |
| --- | --- |
| FR-001 Publicada por HTTPS no Render com PostgreSQL 17 no Neon | T033, T034, T035, T036 |
| FR-002 `APP_ENV=production`, `DEBUG` desligado, `ALLOWED_HOSTS`, `check --deploy` | T011, T015, T017, T034 |
| FR-003 Configuração por variáveis, sem segredo no Git | T015, T018, T030, T031, T034, T036 (C25), T045 |
| FR-004 TLS obrigatório até o banco | T013, T014, T015, T016 |
| FR-005 Collation `pt-BR-x-icu` conferida antes do tráfego | T025, T028, T033, T036 (C15) |
| FR-006 Migrations uma vez, no job, antes do gancho; imagem sem `migrate` | T026, T027, T028, T029, T030, T035 |
| FR-007 Limites com IP real e contagem no banco | T022, T024, T036 (C16, C17), T039 |
| FR-008 Exceção do health no HTTPS decidida | T023, T039 |
| FR-009 503 em até 4 s medido | T036 (C21), T039, T041 |
| FR-010 `version` = commit publicado | T019, T020, T021, T028, T036 (C12) |
| FR-011 Health decide o tráfego | T023, T034, T036 (C23) |
| FR-012 Primeira conta sem senha em arquivo, log ou CI | T016, T030, T035 |
| FR-013 Logs em JSON consultáveis no painel | T036 (C22) |
| FR-014 CI atual continua | T012, T017, T028, T045 |
| FR-015 CI gera o schema e falha com aviso | T011, T012 |
| FR-016 Deploy só na `main` com CI verde; auto-deploy do Render desligado | T028, T034, T035 |
| FR-017 Versão publicada = commit da CI | T020, T028 |
| FR-018 Conferência de fumaça com limite | T028, T035 |
| FR-019 Duas credenciais no ambiente `producao` | T028, T034 |
| FR-020 Schema e página públicos, schema em JSON, erros no envelope | T003, T004, T005, T006 |
| FR-021 Todas as rotas descritas | T007, T009, T010, T011 |
| FR-022 Erros no envelope por operação | T007, T008, T009 |
| FR-023 Health com 200 e 503 de saúde | T007, T009 |
| FR-024 Token sem autenticação, com 401 e 429 | T007, T009 |
| FR-025 Motivos do 409 | T010, T011 |
| FR-026 Filtros, ordem, paginação e 400 repetido | T010, T011 |
| FR-027 pt-BR, linguagem neutra, exemplos fictícios | T003, T007, T009, T010, T011 |
| FR-028 Teste reprova rota sem documentação | T009 |
| FR-029 Página com HTTPS, HSTS e CORS da 002 | T006, T036 (C18) |
| FR-030 `docs/ROLLBACK.md` | T029 |
| FR-031 Rollback ensaiado e medido | T036 (C24), T037 |
| FR-032 README | T030, T037 |
| FR-033 ADRs, índice, melhorias, notas, dependências | T038, T039, T040, T041, T042 |
| FR-034 Nada muda nas specs 001 a 004; 437 testes passam | todas (suíte verde por commit), T015 (ajuste previsto), T032 |

### Critérios de sucesso

| Critério | Tarefas |
| --- | --- |
| SC-001 100% das rotas no schema, 401 nas protegidas, sem aviso | T009, T011, T012 |
| SC-002 Merge → produção ≤ 15 min | T028, T036 (C14), T037 |
| SC-003 Rollback ≤ 10 min | T029, T036 (C24), T037 |
| SC-004 Health ≤ 1 s em 9 de 10; 503 ≤ 4 s | T036 (C20, C21), T039 |
| SC-005 README: local em 20 min, chamada à produção em 5 min | T030, T032, T036 |
| SC-006 Quickstart da 004 igual em produção | T036 (C15) |
| SC-007 Nenhum segredo no repositório, histórico, imagem ou logs | T036 (C25), T045 |
| SC-008 Testes antigos e novos verdes, cobertura ≥ 70% | todas, T032, T045 |

### Documentação obrigatória

| Item | Tarefa |
| --- | --- |
| ROADMAP "em implementação" / "em revisão" | T002 / T045 |
| README | T030, T037 |
| AGENTS.md | T043 |
| ADRs 0026–0032 | T038, T039, T040 |
| Notas nos ADRs 0003, 0006, 0007, 0013, 0015, 0019 | T041 |
| Índice, M resolvidas, M-022–M-025, dependência, erros, desvios | T042 |
| `docs/ROLLBACK.md` | T029, T037 |
| Quickstart A / B e C | T032 / T033–T036 |
| `/speckit-converge` | T044 |
| Handoff e PR | T036 (medições), T045 |

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (T001–T002)**: T001 primeiro (confirmação); T002 logo depois.
- **US2 (T003–T012)**: em sequência. T003 depende de T001; T004 de T003; T005 de T004 (as views
  precisam existir); T006 de T005; T007 de T003; T008 de T007; T009 de T008; T010 de T009; T011
  de T010 (mesmo `test_schema.py`); T012 de T011 (a CI só pode exigir zero aviso depois dele).
- **US1 (T013–T025)**: depois da fase 2 (o `check --deploy` precisa do schema sem aviso).
  T013 → T014 → T015 → T016 → T017 (o `check --deploy` da CI só muda depois de produção exigir
  `DATABASE_URL`) → T018. T019 → T020 → T021. T022 → T023 → T024 (T022 e T023 tocam o mesmo
  `production.py`; T024 testa T022). T025 só depende da fase 2.
- **US3 (T026–T028)**: T026 → T027; T028 depende de T025 (`conferir_banco`), T022 (tabela de
  cache), T015 (`DATABASE_URL`) e T012/T017 (mesmo `ci.yml`).
- **US4/US5 (T029–T032)**: T029, T030 e T031 em qualquer ordem entre si, depois da fase 4 (descrevem
  o que existe); T032 depois das três.
- **PARADA (T033–T037)**: T033 → T034 → T035 → T036 → T037, cada uma com confirmação.
- **Polish (T038–T045)**: T038, T039, T040 e T041 em qualquer ordem entre si (arquivos diferentes),
  depois de T037 (usam os valores medidos); T042 depois delas (índice com os títulos finais);
  T043 depois de T042; T044 depois de T043; T045 por último.

### User Story Dependencies

- **US2 (P1)**: independente das outras; vem primeiro por ser a ordem do plan e verificável sem
  conta externa.
- **US1 (P1)**: configuração independente da US2 no código, mas o `check --deploy` sem alertas
  depende do schema completo (armadilha 7); a prova em produção depende da US3 e da PARADA.
- **US3 (P1)**: usa `DATABASE_URL`, cache em banco e `conferir_banco` da US1.
- **US4 (P2)** e **US5 (P2)**: descrevem US1 a US3; valores medidos vêm da PARADA.

### Parallel Opportunities

Um agente por vez (AGENTS.md), então [P] só indica ordem livre, e só entre tarefas que não tocam o
mesmo arquivo:

- T029 (`docs/ROLLBACK.md`), T030 (`README.md`) e T031 (`.env.example`).
- T038, T039, T040 (arquivos de ADR novos) e T041 (ADRs antigos).

Nenhuma tarefa de código é [P]: as fases 2 a 4 se encadeiam por `base.py`, `production.py`,
`ci.yml`, `apps/core/views.py`, `test_schema.py` e `test_configuracao.py`.

---

## Parallel Example: Fase 5 e Polish

```bash
# Ordem livre entre si (arquivos diferentes):
Task: "T029 docs/ROLLBACK.md"
Task: "T030 README.md"
Task: "T031 .env.example final"

Task: "T038 ADRs 0026 e 0027"
Task: "T039 ADRs 0028 e 0029"
Task: "T040 ADRs 0030, 0031 e 0032"
Task: "T041 notas nos ADRs 0003, 0006, 0007, 0013, 0015 e 0019"
```

---

## Implementation Strategy

### MVP (até a fase 2)

1. Setup (T001–T002), com a confirmação da dependência e a conferência do DRF 3.18.
2. Documentação da API (T003–T012).
3. **Parar e validar**: `/api/v1/docs/` local sem token, chamada autenticada pela página,
   `spectacular --fail-on-warn` sem aviso. A constituição (P7, Vigência) já fica cumprida.

### Entrega incremental

Configuração de produção (US1) → entrega contínua no código (US3) → rollback e README (US4, US5)
→ quickstart local → **PARADA** para Neon, Render, GitHub, primeiro deploy e medições →
ADRs e documentação → converge → PR. Cada fase termina com a suíte verde e pode ser o ponto de
passagem do bastão; o fim da fase 5 é o último ponto antes de qualquer ação externa.

---

## Notes

- Toda tarefa termina com ruff, testes da app, tarefa marcada e commit (CLAUDE.md).
- Se a sessão chegar perto do limite: parar ao fim da tarefa atual, atualizar
  `specs/005-cicd-docs/handoff.md` pelo modelo do AGENTS.md (com os arquivos compartilhados
  alterados) e fazer o commit `chore(handoff): 005 após tarefa <ID>`.
- Ao assumir depois de outro agente: rotina de assumir do AGENTS.md antes de qualquer código.
- Nas tarefas PARADA, o agente que assumir no meio pergunta à pessoa responsável em que passo
  externo ela está; o handoff registra o que já foi feito fora do repositório (sem segredo).

## Phase 8: Convergence

- [X] T046 Trocar em `README.md` e `docs/ROLLBACK.md` os marcadores "a medir (T037)" e "domínio a definir na T037" por "a medir no primeiro deploy pela main" (o endereço de produção só entra com confirmação da pessoa responsável) per T037 opção (b), FR-031, FR-032 (partial)
- [X] T047 Atualizar em `README.md` (seção "Testes, cobertura e lint") a frase dos 425 testes da spec 004 para o número de testes e a cobertura medidos ao fim da spec 005 per FR-032, SC-008 (partial)
- [X] T048 Avisar no comentário da `DATABASE_URL` do `.env.example` que, no `docker compose`, uma URL com `localhost` impede o serviço `web` de subir, porque prevalece sobre `POSTGRES_HOST: db` per plan R5, ADR 0027 (partial)
