# Pesquisa (Fase 0): Segurança, autenticação e logs

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md) · **Data**: 2026-12-09

Cada item segue o formato Decisão / Justificativa / Alternativas. Não restou nenhum
"NEEDS CLARIFICATION" no contexto técnico. Os itens marcados com **(ADR)** viram um ADR em
`docs/adr/` no fim da spec (lista em [plan.md](plan.md#adrs-que-a-spec-vai-gerar)).

Fatos medidos antes de decidir (2026-12-09):

- `manage.py check --deploy --fail-level WARNING` com `config.settings.production` e variáveis
  válidas termina com **4 alertas** e código de saída 1: `security.W002` (sem
  `XFrameOptionsMiddleware`), `security.W003` (sem `CsrfViewMiddleware`), `security.W004`
  (`SECURE_HSTS_SECONDS` não definido) e `security.W008` (`SECURE_SSL_REDIRECT` desligado). Ao
  definir HSTS, o Django passa a cobrar também `W005` (`SECURE_HSTS_INCLUDE_SUBDOMAINS`) e `W021`
  (`SECURE_HSTS_PRELOAD`).
- Sem `--fail-level WARNING`, o `check --deploy` sai com código 0 mesmo com alertas: na CI, a
  opção é obrigatória.
- PyPI: `djangorestframework-simplejwt` 5.5.1 (declara Django 4.2 a 5.2 e DRF ≥ 3.14; traz
  `pyjwt` como dependência) e `django-cors-headers` 4.9.0 (declara Django 4.2 a 6.0).
- Código do simplejwt 5.5.1 (lido no pacote): conta inativa é recusada na autenticação
  (`CHECK_USER_IS_ACTIVE = True`) e na renovação (`USER_AUTHENTICATION_RULE`); mas a renovação usa
  `User.objects.get(...)` sem tratar `DoesNotExist`, então **renovar o token de uma conta apagada
  levantaria uma exceção não tratada (500)**. Ver R3.
- Com `DEFAULT_AUTHENTICATION_CLASSES = []` (estado da 001), o DRF responde **403** a rotas
  protegidas sem credencial, porque não há esquema para o cabeçalho `WWW-Authenticate`; com a
  autenticação JWT configurada, passa a responder 401, como a spec exige.

---

## R1. Biblioteca de JWT **(ADR)**

- **Decisão**: `djangorestframework-simplejwt ~5.5.1`, com HS256 assinado pela `SECRET_KEY`,
  cabeçalho `Authorization: Bearer <token>`, acesso de 15 min e renovação de 24 h
  (Clarifications), sem rotação (`ROTATE_REFRESH_TOKENS = False`), sem o app de blacklist e com
  `UPDATE_LAST_LOGIN = False`.
- **Justificativa**: a descrição da spec nomeia a biblioteca; é a mais usada com DRF e mantém o
  token sem estado (não cria tabela). Sem rotação porque, sem blacklist, o token antigo
  continuaria válido e a rotação não traria proteção (M-001 fica para depois).
  `UPDATE_LAST_LOGIN = False` evita uma escrita no banco a cada pedido de token.
- **Alternativas**: `TokenAuthentication` nativo do DRF (token sem expiração, guardado em tabela,
  contraria a duração definida na spec); `dj-rest-auth`/`djoser` (cadastro, recuperação de senha
  e e-mail, tudo fora de escopo, P8); JWT próprio com `pyjwt` (código de segurança a manter).

## R2. Rotas e nomes dos campos de autenticação

- **Decisão**: `POST /api/v1/auth/token/` (obter) e `POST /api/v1/auth/token/refresh/`
  (renovar). Os campos ficam como na biblioteca: `username`, `password`, `access` e `refresh`.
- **Justificativa**: autenticação é infraestrutura, não domínio, e o AGENTS.md permite inglês
  nesse caso. Manter os nomes da biblioteca evita serializers só para traduzir campos e deixa a
  API reconhecível para clientes que já usam o simplejwt.
- **Alternativas**: `/api/v1/token/` sem o prefixo `auth/` (mistura com rotas de domínio);
  campos em português (`usuario`, `senha`) com tradução manual (mais código e sem ganho para a
  pessoa cliente).

## R3. Ajustes sobre o simplejwt

- **Decisão**: em `apps/core/autenticacao.py`:
  - `ObterTokenSerializer(TokenObtainPairSerializer)`: troca o campo de nome de usuário por
    `SanitizedCharField(max_length=150)` (o limite de `User.username`) e a senha por
    `PasswordField(max_length=128, trim_whitespace=False)`. A senha não passa pela regra de texto
    (Clarifications; ADR de R6).
  - `RenovarTokenSerializer(TokenRefreshSerializer)`: trata conta apagada (`DoesNotExist`) como
    `AuthenticationFailed`, o mesmo 401 da conta inativa. Corrige o 500 medido acima.
  - `ObterTokenView` e `RenovarTokenView`: herdam das views do simplejwt (que já usam
    `authentication_classes = ()` e `permission_classes = ()`) e definem os limites (R8).
  - Mensagem nova na tabela do envelope: `token_not_valid` → "Token inválido ou expirado.". É o
    `default_code` do `InvalidToken` da biblioteca, que hoje cairia na mensagem genérica. Os
    demais casos (credenciais erradas, conta inativa ou apagada, cabeçalho malformado) já saem
    como `authentication_failed`, que tem mensagem; sem credencial, sai `not_authenticated`.
- **Justificativa**: o envelope usa só `code` e a mensagem da tabela, nunca o `detail` da
  biblioteca (que viria em inglês e com o motivo técnico; FR-006). Assim os três casos do FR-004
  saem com o mesmo código e a mesma mensagem.
- **Alternativas**: corrigir o `DoesNotExist` no handler de exceções (esconderia outros
  `DoesNotExist` reais como 401); manter o `detail` da biblioteca em `details` (vaza o motivo
  técnico e mistura idiomas).

## R4. Autenticação padrão e rotas públicas

- **Decisão**: `DEFAULT_AUTHENTICATION_CLASSES = [JWTAuthentication]` e
  `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` (já existente). Rotas públicas: health (já
  com `authentication_classes = []`) e as duas de token. Nenhum `AllowAny` novo.
- **Justificativa**: o padrão continua negando. O health precisa manter
  `authentication_classes = []`: com autenticação global, um token inválido enviado ao health
  causaria 401, já que o DRF autentica antes de checar a permissão.
- **Alternativas**: `SessionAuthentication` em paralelo (traz CSRF e cookies para uma API sem
  navegador, contra o FR-015).

## R5. Rota protegida para os testes

- **Decisão**: `apps/core/tests/urls_protegidas.py`, uma URLconf só de teste com uma view
  `IsAuthenticated` (permissão padrão) que devolve `{"ok": true}`, usada com
  `@override_settings(ROOT_URLCONF=...)`, como o `urls_falha.py` da 001. Os handlers de erro são
  reexportados de `config.urls`.
- **Justificativa**: ainda não existe rota de domínio e a spec proíbe criar uma rota pública nova
  só para testes (Assumptions).
- **Alternativas**: `GET /api/v1/auth/me/` (endpoint especulativo, P8).

## R6. Regra de texto: `SanitizedCharField` **(ADR)**

- **Decisão**: `apps/core/sanitizers.py` com funções puras e `apps/core/fields.py` com
  `SanitizedCharField(serializers.CharField)`:
  - `max_length` obrigatório (erro de programação se faltar); `trim_whitespace=True` (padrão do
    DRF); `multilinha=False` por padrão.
  - Recusa caracteres de controle Unicode da categoria `Cc`, exceto `\n`, `\r` e `\t` quando
    `multilinha=True`. O caractere nulo já é recusado pelo `CharField` do DRF.
  - Recusa marcação HTML: o texto é decodificado com `html.unescape` até ficar estável (no
    máximo 3 vezes, para cobrir `&amp;lt;`) e então procurado pela expressão
    `<[A-Za-z!/?]` (sem espaço entre `<` e a letra, que é o que o navegador reconhece como
    início de tag), que pega tags abertas, fechadas, incompletas (`<script` sem `>`),
    comentários e declarações. `a < b` e `<3` passam. (Corrigido depois do `/speckit-analyze`,
    achado I1: a versão anterior, `<\s*[A-Za-z!/?]`, recusava `a < b`.)
  - Mensagens em português, no `details` do envelope: "Este campo não pode conter HTML." e "Este
    campo não pode conter caracteres de controle."; o limite usa a mensagem do DRF em pt-BR, que
    já cita o número de caracteres.
  - A senha fica fora da regra (Clarifications): só `max_length=128`, sem remover espaços.
    Exceção prevista na P3 desde a constituição 1.2.0; o ADR explica a decisão.
- **Justificativa**: recusar (Clarifications) é previsível e não altera dado de saúde em silêncio.
  Sem dependência, só com `html` e `unicodedata` da biblioteca padrão (P8). O teste é a regra
  única que as specs 003 e 004 vão reutilizar.
- **Alternativas**: `bleach` (descontinuado) ou `nh3` (dependência nova para remover HTML, mas a
  decisão foi recusar); recusar qualquer `<` (bloquearia "a < b" em observações); recusar também a
  categoria `Cf` (quebraria emojis compostos com ZWJ em nomes).

## R7. CORS **(ADR)**

- **Decisão**: `django-cors-headers ~4.9.0`, com:
  - `CORS_ALLOWED_ORIGINS` lido da variável de mesmo nome (lista separada por vírgula, padrão
    vazio) e validado na carga das settings por `env_origins()` em `config/env.py`: recusa `*`,
    valor sem esquema `http`/`https`, com caminho, barra final, query ou fragmento, levantando
    `ImproperlyConfigured` com o valor problemático (FR-013). Lista vazia = nenhuma origem.
  - `CORS_ALLOW_CREDENTIALS = False` (FR-015); `CORS_ALLOW_HEADERS` = padrão da biblioteca (já
    inclui `authorization` e `content-type`) mais `x-request-id`; `CORS_EXPOSE_HEADERS =
    ["X-Request-ID"]` (FR-014).
  - `CORS_ALLOW_ALL_ORIGINS` e `CORS_ALLOWED_ORIGIN_REGEXES` não são definidos (P3).
  - `CorsMiddleware` antes do `CommonMiddleware`, como a biblioteca exige. A biblioteca responde
    o preflight (`OPTIONS` com `Access-Control-Request-Method`) antes de chegar ao DRF, por isso
    não exige autenticação (FR-014).
- **Justificativa**: o plano da 001 já previa essa dependência. Um CORS próprio precisaria tratar
  preflight, `Vary: Origin` e cabeçalhos de resposta, que são exatamente o que a biblioteca faz e
  testa. A validação na carga das settings é necessária porque as checagens de sistema da
  biblioteca (`corsheaders.E013`) não rodam quando o gunicorn sobe, só nos comandos do
  `manage.py`.
- **Alternativas**: middleware próprio (mais código de segurança a manter); confiar só na
  checagem de sistema da biblioteca (o serviço subiria com configuração inválida).

## R8. Limite de requisições **(ADR)**

- **Decisão**: classes nativas do DRF, contagem no cache em memória do processo
  (`LocMemCache`, declarado em `CACHES`):
  - Padrão global: `AnonRateThrottle` (por IP) e `UserRateThrottle` (por conta).
  - `ObterTokenView`: só `ScopedRateThrottle` com escopo `auth_token` (por IP), substituindo o
    padrão global. A checagem roda antes da validação das credenciais, então pedidos com senha
    errada também contam.
  - `RenovarTokenView`: padrão global (anônimo).
  - Health: `throttle_classes = []` (FR-011).
  - Padrões: `auth_token` 5/min, `anon` 60/hora, `user` 1000/hora, nas variáveis
    `THROTTLE_RATE_TOKEN`, `THROTTLE_RATE_ANON` e `THROTTLE_RATE_USER`, validadas na carga
    (`env_rate()`: `<número>/<s|min|hour|day>`), porque um valor inválido só falharia no DRF na
    primeira requisição, com 500.
  - `NUM_PROXIES` vem de `THROTTLE_NUM_PROXIES` (padrão `0`, que usa o IP da conexão). **Sem
    isso, o DRF usa o `X-Forwarded-For` inteiro como identidade, e qualquer cliente burla o limite
    trocando o cabeçalho.** A spec 005 define o valor da plataforma (provavelmente `1`).
  - 429 já sai no envelope com `Retry-After` desde a 001 (código `throttled`).
- **Justificativa**: nativo (P8). Por ordem do DRF, autenticação e permissão vêm antes do limite,
  então uma rota protegida sem credencial responde 401 sem contar no limite anônimo; esse 401 não
  consulta o banco, e o limite anônimo protege a renovação. Com 2 workers do gunicorn, o limite
  efetivo pode chegar ao dobro (Assumptions da spec).
- **Testes**: as taxas do DRF são lidas na importação das classes (`THROTTLE_RATES`), e
  `override_settings` não as altera. Os testes usam `mock.patch.object(<classe>,
  "THROTTLE_RATES", {...})` e `cache.clear()` no `setUp`. Com o limite global ligado, a contagem
  no `LocMemCache` se acumularia entre todos os testes da suíte e passaria de 60/hora; por isso
  `config/settings/test.py` usa `DummyCache` (o limite nunca dispara) e só `test_limites.py` liga
  o `LocMemCache` com `override_settings(CACHES=...)` (achado I3 do `/speckit-analyze`).
- **Alternativas**: Redis como cache compartilhado (serviço novo, fica para quando houver mais de
  uma instância, na 005); `django-ratelimit` (dependência nova para o que o DRF já faz).

## R9. Logs estruturados em JSON **(ADR)**

- **Decisão**: `apps/core/logging.py` ganha `JsonFormatter(logging.Formatter)`, sem dependência:
  - Uma linha JSON por registro, `ensure_ascii=False`, com chaves fixas: `timestamp` (ISO 8601 em
    UTC, milissegundos), `level`, `logger`, `message` e `request_id`.
  - Campos extras só de uma **lista permitida** (`method`, `path`, `status`, `duration_ms`):
    qualquer outro `extra=` é ignorado, para um campo novo não vazar por acidente.
  - Exceções (M-006): em vez do traceback textual, a chave `exception` traz `type` (nome
    qualificado da classe), `stack` (lista de `arquivo:linha em função`, de
    `traceback.extract_tb`, sem o texto da linha de código nem valores de variáveis) e `causes`
    (tipos das exceções encadeadas em `__cause__`/`__context__`). A mensagem da exceção nunca
    aparece. Vale para todo logger que usa o formatter, inclusive `django.request`.
  - `stack_info` também é descartado.
  - O handler `console` em `base.py` passa a usar o formatter; `test.py` mantém o
    `NullHandler`.
- **Justificativa**: a biblioteca padrão resolve em cerca de 60 linhas, testáveis. A lista
  permitida e a exceção sem mensagem tornam a regra "sem dados pessoais" uma propriedade do
  formatter, e não só disciplina de quem chama o log.
- **Alternativas**: `python-json-logger` (dependência nova; serializa qualquer `extra` e o
  traceback inteiro com a mensagem); `structlog` (troca a forma de logar no projeto inteiro, P8);
  manter o traceback e mascarar e-mails por expressão regular (não cobre outros dados pessoais).

## R10. Log de acesso

- **Decisão**: `AccessLogMiddleware` em `apps/core/middleware.py`, logo depois do
  `RequestIdMiddleware` (antes de segurança e CORS, para registrar também o redirecionamento para
  HTTPS e o preflight). Mede com `time.perf_counter()` e registra no logger `api.access`, com
  mensagem fixa "Requisição atendida." e os extras `method`, `path` (`request.path`, sem query
  string, cortado em 512 caracteres), `status` e `duration_ms` (inteiro). Nível pelo status:
  `INFO` abaixo de 400, `WARNING` de 400 a 499 e `ERROR` a partir de 500.
- Falhas de autenticação (FR-023): o handler de exceções registra em `api.auth`, nível
  `WARNING`, "Falha de autenticação." com o código (`not_authenticated`, `authentication_failed`
  ou `token_not_valid`), sem nome de usuário nem token.
- Nenhuma identificação da conta (Clarifications).
- O gunicorn continua sem log de acesso próprio (o padrão dele, ADR 0008), para haver um único
  registro por requisição. As poucas linhas de início e parada dos workers do gunicorn continuam
  em texto: não trazem dados de requisição, e mudar o formato delas exigiria configuração de
  logging do gunicorn, fora do escopo.
- **Justificativa**: o Django converte em resposta toda exceção abaixo de cada middleware, então
  o middleware sempre vê um status, inclusive 500 e 404 de roteamento.
- **Alternativas**: log de acesso do gunicorn (`--access-logfile`): o formato não é JSON e o
  `request_id` não está disponível nele; log no `finalize_response` do DRF (não cobre 404 de
  roteamento nem respostas do Django).

## R11. Endurecimento de produção e `check --deploy` **(ADR)**

- **Decisão**: em `config/settings/production.py` (vale para `staging` e `production`):
  - `SECURE_SSL_REDIRECT = True` e `SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]`
    (Clarifications).
  - `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`: atrás do proxy que termina o
    HTTPS, sem isso o redirecionamento entraria em loop. Supõe um proxy que sempre define ou
    sobrescreve o cabeçalho; a 005 confirma isso na plataforma.
  - `SECURE_HSTS_SECONDS` de `DJANGO_SECURE_HSTS_SECONDS` (padrão 31536000, 1 ano; precisa ser
    maior que 0), `SECURE_HSTS_INCLUDE_SUBDOMAINS = True` e `SECURE_HSTS_PRELOAD = True` (W005 e
    W021). O `preload` só autoriza a inclusão na lista dos navegadores, que exige um envio manual
    que não será feito.
  - `SESSION_COOKIE_SECURE = True` e `CSRF_COOKIE_SECURE = True`. Hoje nenhum cookie é emitido;
    as opções garantem o FR-026 se algum surgir.
- Em `base.py`: `CsrfViewMiddleware` e `XFrameOptionsMiddleware` entram no `MIDDLEWARE` (W003 e
  W002) e `CSRF_FAILURE_VIEW` aponta para um handler que responde no envelope (403
  `permission_denied`), para não sair HTML se a checagem de CSRF falhar. As views do DRF são
  isentas de CSRF; o middleware não muda nenhuma resposta atual.
- Nenhum alerta é silenciado com `SILENCED_SYSTEM_CHECKS`.
- **CI**: um passo novo no job `lint` (não precisa de banco) roda
  `python manage.py check --deploy --fail-level WARNING` com `DJANGO_SETTINGS_MODULE` de produção,
  `APP_ENV=production`, hosts e `POSTGRES_*` fictícios e uma `DJANGO_SECRET_KEY` aleatória de 50+
  caracteres gerada no passo (como já faz o job `test`), porque o W009 recusa chaves curtas.
- **Justificativa**: zera os 4 alertas medidos e os 2 que o HSTS faz surgir, sem silenciar
  nenhum. Os dois middlewares custam pouco e deixam a proteção pronta caso uma view do Django
  (fora do DRF) apareça.
- **Alternativas**: silenciar W002, W003 e W021 (a constituição pede "sem alertas"; silenciar
  esconderia o problema); HSTS curto, por exemplo 1 h, no início (exigiria trocar o valor na 005;
  o padrão pode ser reduzido pela variável); job separado na CI (mais um ambiente Poetry para
  instalar, sem ganho).

## R12. Testes da spec (P2)

- **Decisão**: em `apps/core/tests/`: `test_autenticacao.py` (obter, renovar, 401 em todos os
  casos de token, 400 de validação, 405, conta inativa e apagada), `test_limites.py`,
  `test_cors.py`, `test_sanitizacao.py` (funções puras e campo), `test_logs.py` (formatter,
  middleware de acesso, ausência de senha, token, Authorization, query string e mensagem de
  exceção; M-006 com um e-mail na mensagem) e `test_seguranca_producao.py` (valores de
  `production.py` importado com ambiente controlado, redirecionamento com exceção do health
  usando `override_settings`, HSTS só por HTTPS). `test_configuracao.py` ganha os casos de
  `env_origins`, `env_rate` e HSTS inválidos.
- Casos de P2 para as rotas de token: caminho feliz (200), validação (400), recurso inexistente
  (404 numa rota vizinha que não existe), sem autenticação (as rotas são públicas por P3: o caso
  vira "credencial errada responde 401") e 409 é N/A (sem regra de negócio de conflito).
- **Justificativa**: um teste por comportamento, como pede o AGENTS.md; o SC-003 é verificado
  buscando os valores sensíveis no texto dos registros capturados.
- **Alternativas**: um teste de ponta a ponta único (falha sem dizer qual regra quebrou).
