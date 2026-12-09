# Pesquisa (Fase 0): Fundação do serviço de consultas

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md) · **Data**: 2026-12-08

Cada item segue o formato Decisão / Justificativa / Alternativas. Não restou nenhum
"NEEDS CLARIFICATION" no contexto técnico. Os itens marcados com **(ADR)** viram um ADR em
`docs/adr/` no fim da spec (lista em [plan.md](plan.md#adrs-que-a-spec-vai-gerar)).

---

## R1. Versões da stack

- **Decisão**: Python 3.13; Django 5.2 LTS (5.2.20 na data do plano); Django REST Framework 3.18;
  PostgreSQL 17 (imagem `postgres:17-alpine`); imagem de aplicação `python:3.13-slim`; Poetry 2.0
  com o formato `[project]` (PEP 621) e `package-mode = false`.
- **Justificativa**: Django 5.2 é a versão LTS (suporte de segurança até abril de 2028) exigida no
  AGENTS.md; Python 3.13 é a versão instalada no ambiente de desenvolvimento e suportada pelo 5.2.
  PostgreSQL 17 é suportado pelo Neon, usado no deploy da spec 005, e pelo serviço de contêiner do
  GitHub Actions. `package-mode = false` evita que o Poetry tente empacotar o projeto como
  biblioteca.
- **Alternativas**: Django 6.x (não é LTS e o AGENTS.md fixa 5.2); Python 3.14 (suporte a partir de
  patches tardios do 5.2 e menos imagens testadas); PostgreSQL 16 (sem motivo para ficar uma versão
  atrás).

## R2. Divisão de settings e seleção do módulo **(ADR)**

- **Decisão**: `config/settings/base.py` com tudo o que é comum; `development.py`, `test.py` e
  `production.py` importam de `base` e mudam só o necessário.
  - `manage.py` usa `config.settings.development` por padrão e troca para `config.settings.test`
    quando o subcomando é `test`, para que `poetry run python manage.py test` e
    `coverage run manage.py test` (comandos do AGENTS.md) funcionem sem variável extra.
    `DJANGO_SETTINGS_MODULE` definido no ambiente sempre prevalece.
  - `config/wsgi.py` usa `config.settings.production` por padrão (o caminho mais seguro se a
    variável faltar); o `docker-compose.yml` define `config.settings.development`.
- **Justificativa**: o AGENTS.md já fixa essa estrutura; a troca automática no `manage.py` evita o
  erro comum de rodar testes com as settings de desenvolvimento.
- **Alternativas**: arquivo único com `if` por ambiente (mistura regras de produção e de teste);
  `django-environ`/`django-configurations` (dependência nova sem ganho real, P8).

## R3. `DEBUG` desligado por padrão em todos os ambientes **(ADR, junto com R2)**

- **Decisão**: `DEBUG` vem de `DJANGO_DEBUG` (padrão `False`) em development; é `False` fixo em
  production; o executor de testes do Django já força `False`. O `.env.example` traz
  `DJANGO_DEBUG=False`.
- **Justificativa**: com `DEBUG=True`, o Django ignora `handler404`/`handler500` e devolve as
  páginas HTML técnicas (com stack trace e caminhos), o que quebra FR-012 e FR-015 justamente no
  ambiente que a pessoa avaliadora sobe com `docker compose up`. Desligado por padrão, o contrato
  JSON vale em todo lugar; quem quiser a página de depuração liga conscientemente.
- **Alternativas**: `DEBUG=True` em development (HTML nos erros fora do DRF); middleware que
  converte qualquer HTML em JSON (mais código e esconde problemas).

## R4. Configuração por variáveis de ambiente, sem dependência nova **(ADR)**

- **Decisão**: módulo próprio `config/env.py` (cerca de 40 linhas, com testes) com:
  - `load_env_file(path)`: lê `.env` (linhas `CHAVE=valor`, ignora vazias e `#`) **sem**
    sobrescrever variáveis já definidas. Chamado só no `manage.py`, para comandos locais
    (`runserver`, `test`, `migrate`). No contêiner o `.env` não entra na imagem
    (`.dockerignore`); as variáveis vêm do `env_file` do compose ou da plataforma.
  - `env_str`, `env_bool`, `env_int`, `env_list` com valor padrão.
  - `require_env(*nomes)`: confere todas as variáveis de uma vez e, se faltar alguma, levanta
    `ImproperlyConfigured("Variáveis de ambiente obrigatórias ausentes: A, B")`, só com os nomes
    (em ordem alfabética), nunca com valores. Variável definida com valor vazio conta como
    ausente.
- **Justificativa**: P8 manda preferir o nativo; Django e DRF não leem `.env`, mas a necessidade é
  pequena (chave=valor) e os helpers de variável obrigatória seriam escritos de qualquer jeito
  para cumprir FR-005.
- **Alternativas**: `python-dotenv` (dependência só para ler um arquivo de texto);
  `django-environ` (resolve mais do que precisamos, inclusive URL de banco que não usamos);
  valores padrão de banco escritos no código (senha no código, viola P3 e a regra S105 do Ruff).

## R5. Variáveis obrigatórias em produção (FR-005, FR-006)

- **Decisão**: `production.py` chama `require_env` para `DJANGO_SECRET_KEY`,
  `DJANGO_ALLOWED_HOSTS`, `APP_ENV`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` e
  `POSTGRES_HOST`. Faltando qualquer uma, a importação das settings falha com
  `ImproperlyConfigured` e o processo (gunicorn ou `manage.py`) sai com código diferente de zero,
  listando os nomes ausentes. `DEBUG = False` fixo; `ALLOWED_HOSTS` vem só da variável (sem
  padrão). `APP_ENV` em produção só aceita `staging` ou `production`.
- **Justificativa**: falhar na importação das settings é o ponto mais cedo possível, antes de
  aceitar tráfego; listar todas de uma vez evita o ciclo "corrige uma, descobre a próxima".
- **Fora desta spec**: `manage.py check --deploy`, HSTS, redirecionamento HTTPS e cookies seguros
  (spec 002, conforme Clarifications).

## R6. Códigos de `environment` e `version` **(ADR)**

- **Decisão**: variável `APP_ENV` com exatamente três valores: `development`, `staging`
  (homologação) e `production`. Padrão `development` nas settings de development e test; valor
  fora da lista falha na inicialização com mensagem que lista os valores aceitos. `version` vem de
  `APP_VERSION`, definida no build pelo `ARG APP_VERSION=dev` do Dockerfile (a CI passa o SHA do
  commit com `--build-arg`); sem a variável, vale `"dev"`.
- **Justificativa**: segue a convenção da spec (códigos em inglês, mensagens em português).
  `APP_ENV` é separado do módulo de settings porque homologação e produção usam o mesmo
  `production.py` e só diferem no nome do ambiente.
- **Alternativas**: derivar o ambiente do nome do módulo de settings (não distingue homologação de
  produção); nomes em português (`homologacao`) quebram a convenção de códigos em inglês; `test`
  como quarto valor (a spec só prevê três ambientes; testes usam `development`).

## R7. Endpoint de saúde

- **Decisão**:
  - `GET /api/v1/health/` numa `APIView` do DRF em `apps/core/views.py`, com
    `authentication_classes = []`, `permission_classes = [AllowAny]` (exceção permitida por P3) e
    `http_method_names = ["get"]`: HEAD, OPTIONS, POST, PUT, PATCH e DELETE dão 405 no envelope,
    com cabeçalho `Allow: GET`.
  - A verificação do banco fica em `apps/core/health.py` (`banco_disponivel() -> bool`) e usa
    `connection.ensure_connection()` seguido de `connection.is_usable()`, capturando
    `django.db.Error`. Nenhum SQL escrito no nosso código (P3 proíbe `cursor()`); a consulta de
    teste fica dentro do próprio Django.
  - O limite de 3 s vem de `OPTIONS = {"connect_timeout": 3}` na configuração do banco
    (parâmetro da libpq). Com `CONN_MAX_AGE = 0` (padrão), cada requisição abre conexão nova, então
    o limite de conexão cobre o caso de banco fora do ar ou inalcançável.
  - Resposta 200 ou 503 com as quatro chaves exatas; em 503 o corpo é o de saúde, não o envelope
    de erro (exceção única ao envelope prevista em P4 pela constituição 1.1.0).
- **Risco aceito**: um servidor que aceita a conexão mas não responde ao `SELECT 1` interno do
  `is_usable()` não é coberto pelo `connect_timeout`. Mitigação: registrado no ADR do health;
  revisitar se aparecer em produção (opção: `statement_timeout` por conexão).
- **Alternativas**: `SELECT 1` com `cursor()` (proibido por P3); consulta ORM a uma tabela
  (depende de migrations e é mais lenta); executar a verificação numa thread com tempo-limite
  (deixa conexões penduradas); `django-health-check` (dependência nova, P8).
- **Por que só GET**: a decisão do clarify diz "só GET". HEAD fica de fora de propósito; os
  orquestradores previstos (Docker e Render, na 005) usam GET.

## R8. Envelope de erro e handlers **(ADR)**

- **Decisão**: `apps/core/exceptions.py` concentra:
  - `api_exception_handler(exc, context)`, configurado em `REST_FRAMEWORK["EXCEPTION_HANDLER"]`.
    Converte `APIException`, `Http404` e `PermissionDenied` do Django no envelope. O `code` vem do
    `default_code` do DRF (`not_found`, `method_not_allowed`, `not_authenticated`,
    `authentication_failed`, `permission_denied`, `parse_error`, `unsupported_media_type`,
    `not_acceptable`, `throttled`), com uma exceção: `ValidationError` (`invalid`) vira
    `validation_error` e leva os erros de campo em `details`. Exceção inesperada dentro do DRF é
    registrada no logger `api.errors` com `exc_info` e vira `internal_error` (500), para que a
    camada de API nunca dependa de `DEBUG`.
  - Views `bad_request`, `permission_denied`, `page_not_found` e `server_error` usadas em
    `handler400`, `handler403`, `handler404` e `handler500` de `config/urls.py`, para erros fora
    do DRF (roteamento, `DisallowedHost`, middleware). Devolvem `JsonResponse` com o mesmo
    envelope.
  - Uma tabela única de mensagens em português com linguagem neutra por código (ex.:
    `not_found` → "Recurso não encontrado.", `internal_error` → "Ocorreu um erro interno. Tente
    novamente mais tarde."). Não usamos as mensagens traduzidas do DRF, para garantir a linguagem
    neutra e não vazar detalhe técnico.
  - `request_id` do envelope vem do contexto do middleware (R9).
- **Barra final**: `APPEND_SLASH = False`. Com `True`, `/api/v1/health` (sem barra) gera um
  redirecionamento 301 com corpo HTML vazio, fora do contrato "toda resposta é JSON"; com `False`
  vira 404 no envelope. O AGENTS.md já exige rotas com barra final.
- **Alternativas**: `drf-standardized-errors` (dependência nova, P8, e formato diferente do da
  constituição); middleware que captura tudo (duplica o que os handlers do Django já fazem).

## R9. Identificador da requisição **(ADR)**

- **Decisão**: `apps/core/request_id.py` guarda uma `ContextVar` com o identificador atual, a
  validação (`re.fullmatch(r"[A-Za-z0-9._-]{1,128}", valor)`, só ASCII) e a geração
  (`str(uuid.uuid4())`, 36 caracteres, dentro da regra aceita). `RequestIdMiddleware`, em
  `apps/core/middleware.py`, é o **primeiro** item de `MIDDLEWARE`: lê `X-Request-ID`, reaproveita
  se válido ou gera um novo, grava em `request.request_id` e na `ContextVar`, escreve o cabeçalho
  `X-Request-ID` em toda resposta e restaura a `ContextVar` no fim (`reset` em `finally`).
  `RequestIdFilter`, em `apps/core/logging.py`, injeta `request_id` em todo registro de log
  (`"-"` fora de requisição).
- **Justificativa**: UUID4 tem 122 bits aleatórios (colisão desprezível), é nativo do Python e
  aparece em qualquer ferramenta de log. Ser o primeiro middleware garante o cabeçalho até em
  respostas de erro geradas por outros middlewares. Descartar valor inválido evita injeção de
  quebra de linha ou texto arbitrário nos logs.
- **Alternativas**: ULID/UUID7 (ordenáveis, mas exigem dependência ou Python 3.14);
  `django-guid`/`django-request-id` (dependências novas, P8); `threading.local` (não acompanha
  código assíncrono; `ContextVar` cobre os dois casos).

## R10. Logging

- **Decisão**: `LOGGING` em `base.py` com um handler de console (stdout) e formato texto
  `%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s`, com o
  `RequestIdFilter` no handler. Loggers: `api` (INFO) para o nosso código (`api.errors`,
  `api.health`, `api.startup`), `django` (INFO) e `django.request` (ERROR, registra falhas 500 com
  o mesmo `request_id`). Nenhum registro de corpo, cabeçalho `Authorization` ou dados pessoais.
- **Fora desta spec**: log de acesso e formato JSON estruturado (spec 002). Por isso o log de
  acesso do gunicorn fica desligado.

## R11. Espera pelo banco **(ADR)**

- **Decisão**: comando de gerenciamento `python manage.py wait_for_db` em
  `apps/core/management/commands/wait_for_db.py`. Tenta `connection.ensure_connection()` a cada
  1 s (`--interval`, padrão 1) até `DB_WAIT_TIMEOUT` segundos (`--timeout`, padrão 60). A cada
  falha fecha a conexão e registra uma linha curta (sem senha nem host). Ao esgotar, levanta
  `CommandError("O banco de dados não respondeu em 60 s.")`, e o Django sai com código 1.
  `docker/entrypoint.sh` (POSIX `sh`, `set -eu`) roda `wait_for_db`, depois
  `migrate --noinput`, depois `exec "$@"` (o `CMD` da imagem). O compose também usa
  `depends_on: condition: service_healthy` com `pg_isready` no serviço `db`.
- **Justificativa**: sem dependência nova; o comando é testável com `APITestCase` simulando
  falhas; o mesmo entrypoint funciona fora do compose (Render, na 005), onde `depends_on` não
  existe. O `depends_on` só reduz as tentativas no caso comum.
- **Alternativas**: `wait-for-it.sh`/`dockerize` (script ou binário de terceiros); só
  `depends_on` (não vale fora do compose); `restart: on-failure` sem espera (a subida falha
  algumas vezes antes de funcionar, o que confunde quem avalia).
- **Migrations no entrypoint**: aceito para a 001 (só há migrations de `auth` e
  `contenttypes`). Revisitar na 005, quando houver deploy com mais de uma instância.

## R12. Servidor de aplicação e imagem **(ADR)**

- **Decisão**: gunicorn com workers síncronos: `gunicorn config.wsgi:application --bind
  0.0.0.0:8000 --timeout 30`, sem log de acesso (R10), com `CMD` em forma exec. O número de
  workers vem de `WEB_CONCURRENCY`, que o gunicorn lê sozinho do ambiente, então não há
  `--workers` nem `sh -c`; o Dockerfile define `ENV WEB_CONCURRENCY=2` para que o padrão seja 2
  mesmo sem a variável (sem ela, o gunicorn usaria 1). Dockerfile
  em dois estágios a partir de `python:3.13-slim`: o estágio de build instala o Poetry (versão
  fixa 2.0.1) e as dependências de produção num `.venv` (`poetry install --only main --no-root`);
  o estágio final copia só o `.venv` e o código, roda com usuário sem privilégios (`app`, UID
  1000). Caminhos: `WORKDIR /app` nos dois estágios; `ENV POETRY_VIRTUALENVS_IN_PROJECT=true` no
  build, para o venv nascer em `/app/.venv`; o estágio final copia `/app/.venv` para o **mesmo**
  caminho `/app/.venv`, porque os scripts do venv (`gunicorn`, `python`) guardam caminho
  absoluto; `ENV PATH="/app/.venv/bin:$PATH"` no final, para `python` e `gunicorn` do `CMD` e do
  entrypoint virem do venv; o código fica em `/app`. A imagem final também define
  `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `ARG/ENV APP_VERSION=dev` e `EXPOSE 8000`. `.dockerignore` exclui `.env`, `.git`, `specs/`, `docs/`, caches e testes de
  cobertura.
- **Justificativa**: `runserver` não é feito para produção; gunicorn é o servidor WSGI mais usado
  com Django e tem uma dependência só. Dois estágios deixam o Poetry fora da imagem final.
  `psycopg[binary]` dispensa compilar a libpq na imagem.
- **Alternativas**: uvicorn/ASGI (não há código assíncrono; P8); uWSGI (configuração maior,
  manutenção reduzida); imagem Alpine para Python (wheels musl e builds mais lentos).
- **Compose**: o serviço `web` usa a mesma imagem e o mesmo `CMD` da produção, com
  `DJANGO_SETTINGS_MODULE=config.settings.development` e `POSTGRES_HOST=db` sobrescritos no
  `environment`. As portas publicadas ficam presas a `127.0.0.1` e são configuráveis
  (`WEB_HOST_PORT`, padrão 8000; `POSTGRES_HOST_PORT`, padrão 5432), para não colidir com um
  PostgreSQL local nem expor o banco na rede.

## R13. Banco nos testes e CI **(ADR)**

- **Decisão**: `test.py` usa o mesmo PostgreSQL configurado por variáveis (o Django cria o banco
  `test_<POSTGRES_DB>`). Localmente: `docker compose up -d db` e o `.env`. Na CI:
  `services: postgres` com a imagem `postgres:17-alpine`, `--health-cmd pg_isready` e porta 5432;
  as variáveis `POSTGRES_*`, `DJANGO_SECRET_KEY` (valor descartável gerado na própria CI) e
  `APP_ENV=development` vêm do `env` do job.
- **Justificativa**: P2 e o AGENTS.md proíbem SQLite, inclusive em testes.

## R14. CI no GitHub Actions

- **Decisão**: `.github/workflows/ci.yml`, disparado em `push` (todas as branches) e
  `pull_request`. `permissions: contents: read`; `concurrency` por branch cancelando execuções
  antigas. Três jobs:
  1. `lint`: `ruff check .` e `ruff format --check .`.
  2. `test`: serviço PostgreSQL 17, Python 3.13, `poetry install`,
     `coverage run manage.py test` e `coverage report` (falha abaixo de `fail_under = 70`,
     definido em `pyproject.toml`).
  3. `build`: `docker build --build-arg APP_VERSION=${{ github.sha }} .`, sem login e sem push.
  As actions (`actions/checkout`, `actions/setup-python`) ficam fixadas na versão maior estável
  vigente no momento da implementação. Cache do Poetry por hash do `poetry.lock`.
- **Fora desta spec**: teste de fumaça da imagem (005), schema OpenAPI (005), `check --deploy`
  (002).

## R15. Ruff e coverage

- **Decisão**: em `pyproject.toml`: `target-version = "py313"`, `line-length = 100`,
  `select = ["E", "F", "I", "B", "UP", "S", "DJ", "SIM"]`, `extend-exclude` para migrations.
  Uma exceção por arquivo prevista: F403/F405 em `config/settings/*.py`, com comentário
  (settings em camadas). `development.py`, `test.py` e `production.py` herdam de `base.py` com
  `from .base import *`, padrão documentado do Django para settings divididas (R2, ADR 0001); o
  import com `*` aciona F403 (import estrela) e F405 (nome possivelmente indefinido), ambos do
  grupo F. É a única exceção do projeto; qualquer outra vai com comentário justificando (P1).
  Coverage: `source = ["apps", "config"]`, `branch = true`, `omit` de migrations e de
  `config/wsgi.py`, `fail_under = 70`, `show_missing = true`. O coverage 7 lê o `pyproject.toml`
  nativamente no Python 3.11+, sem o extra `[toml]`.

## R16. INSTALLED_APPS e middlewares mínimos

- **Decisão**: `django.contrib.contenttypes`, `django.contrib.auth` (o DRF usa `AnonymousUser` e a
  spec 002 vai precisar de usuários), `rest_framework` e `apps.core`. Sem `admin`, `sessions`,
  `messages` e `staticfiles`, porque nada nesta spec os usa. `MIDDLEWARE`:
  `RequestIdMiddleware`, `SecurityMiddleware`, `CommonMiddleware`. DRF: só `JSONRenderer` e
  `JSONParser` (sem a API navegável em HTML), `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]`
  (nega por padrão; a única view desta spec declara `AllowAny`) e
  `DEFAULT_AUTHENTICATION_CLASSES = []` até a spec 002 configurar o JWT.
- **Justificativa**: menos apps, menos superfície e nenhuma consulta ao banco fora do health
  (o middleware de sessão consultaria o banco e afetaria o health em 503).
- **Observação**: `DEFAULT_AUTHENTICATION_CLASSES = []` não "desliga" a autenticação global: hoje
  não existe nenhum mecanismo de login, e a permissão padrão continua negando acesso.
- `LANGUAGE_CODE = "pt-br"`, `TIME_ZONE = "America/Sao_Paulo"`, `USE_TZ = True`,
  `DEFAULT_AUTO_FIELD` não se aplica (PK UUID será declarada nos modelos das specs 003+).

## R17. Testes da fundação (P2)

- **Decisão**: `APITestCase` em `apps/core/tests/`:
  - health: 200 sem credenciais com as quatro chaves exatas; 503 com o banco simulado como
    indisponível (`unittest.mock` em `banco_disponivel`); `version` "dev" sem `APP_VERSION`;
    `environment` "staging" com `override_settings`; 405 em POST/PUT/PATCH/DELETE/HEAD/OPTIONS;
    `connect_timeout` igual a 3.
  - erros: 404 em rota inexistente (sem credenciais, não 401); 405; 500 por uma URLconf só de
    teste (`apps/core/tests/urls_falha.py` com `@override_settings(ROOT_URLCONF=...)` e
    `client.raise_request_exception = False`), conferindo ausência de "Traceback", "File \"",
    SQL e caminhos; 400 por `DisallowedHost`; o mesmo `request_id` no corpo, no cabeçalho e no
    log (`assertLogs`).
  - request id: valor válido reaproveitado; ausente, vazio, com 129 caracteres ou com caracteres
    proibidos (espaço, quebra de linha) gera UUID4 novo.
  - `wait_for_db`: sucesso imediato; sucesso após N falhas; esgota o prazo e levanta
    `CommandError` com a mensagem esperada (com `time.sleep`/relógio simulados, teste em menos de
    1 s).
  - `config/env.py`: leitura do `.env` sem sobrescrever; `require_env` lista todos os nomes
    ausentes sem valores; `APP_ENV` inválido falha; settings de produção sem variáveis falham.
- **Casos de P2 que não se aplicam ao health** (decisão da pessoa responsável, 2026-12-08):
  400 (não recebe entrada) e 409 (sem regra de negócio) ficam N/A. O caso 401 é substituído por
  "sem credenciais responde 200", porque o endpoint é público por P3. O 404 é coberto pela rota
  inexistente.
