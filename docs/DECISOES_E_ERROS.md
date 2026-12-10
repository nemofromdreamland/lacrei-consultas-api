# Decisões, erros e melhorias

Registro vivo do desafio. Uma entrada por decisão, erro relevante ou melhoria. IDs sequenciais por tipo: ADR-NNNN para decisões (arquivos em docs/adr/), E- para erros, M- para melhorias. Entradas novas no fim de cada seção; nunca apagar, só marcar como "Substituída por ADR-NNNN".

## Decisões (ADRs)

Cada decisão tem um arquivo próprio em `docs/adr/`. Esta tabela é o índice.

| ADR | Decisão | Do que abrimos mão (resumo) | Spec | Status |
| --- | --- | --- | --- | --- |
| [0001](adr/0001-settings-por-ambiente-e-debug-desligado.md) | Settings divididas por ambiente e `DEBUG` desligado por padrão | Exceção F403/F405 do Ruff em `config/settings/*.py`; sem página de depuração por padrão | 001 | aceita |
| [0002](adr/0002-variaveis-de-ambiente-com-leitor-proprio.md) | Configuração por variáveis de ambiente com leitor próprio de `.env` | Formato de `.env` simplificado (sem aspas, `export` ou interpolação); código próprio a manter | 001 | aceita |
| [0003](adr/0003-codigos-de-ambiente-e-versao-no-build.md) | Códigos de ambiente (`APP_ENV`) e versão definida no build | Sem valor `test`; versão sempre `dev` fora da imagem | 001 | aceita |
| [0004](adr/0004-envelope-de-erro-unico.md) | Envelope de erro único para DRF e Django | Mensagens genéricas; URL sem barra final não é redirecionada | 001 | aceita |
| [0005](adr/0005-identificador-da-requisicao-uuid4.md) | Identificador da requisição com `X-Request-ID` e UUID4 | Valor do cliente pode se repetir; inválido descartado em silêncio | 001 | aceita |
| [0006](adr/0006-health-sem-sql-proprio-e-503-com-corpo-de-saude.md) | Health check sem SQL próprio e 503 com corpo de saúde | Banco que aceita conexão e não responde não é limitado a 3 s; `connect_timeout` por endereço | 001 | aceita |
| [0007](adr/0007-espera-pelo-banco-e-migrations-no-entrypoint.md) | Espera pelo banco com comando próprio e migrations no entrypoint | Migrations a cada subida; risco com mais de uma instância (revisitar na 005) | 001 | aceita |
| [0008](adr/0008-gunicorn-e-imagem-em-dois-estagios.md) | Gunicorn e imagem em dois estágios no contêiner | Workers síncronos; sem log de acesso até a 002 | 001 | aceita |
| [0009](adr/0009-postgresql-17-em-todos-os-ambientes.md) | PostgreSQL 17 em todos os ambientes, inclusive testes e CI | Testes dependem do Docker e são mais lentos que em SQLite | 001 | aceita |
| [0010](adr/0010-autenticacao-jwt-sem-rotacao-nem-revogacao.md) | Autenticação JWT com simplejwt (15 min / 24 h), sem rotação nem revogação | Sem logout nem revogação (M-001); 403 vira 401 em rota protegida sem credencial | 002 | aceita |
| [0011](adr/0011-regra-de-texto-com-senha-isenta.md) | Regra única de texto que recusa HTML e caracteres de controle, com senha isenta (P3 1.2.0) | Recusa em vez de limpeza; falsos positivos como `<a`; caracteres `Cf` passam | 002 | aceita |
| [0012](adr/0012-cors-com-origens-validadas-na-inicializacao.md) | CORS com django-cors-headers e origens validadas na inicialização | Dependência nova; sem curingas de subdomínio; preflight sem corpo | 002 | aceita |
| [0013](adr/0013-limites-nativos-com-contagem-em-memoria.md) | Limites nativos do DRF com contagem em memória e proxies declarados | Limite multiplicado pelo número de workers e zerado ao reiniciar | 002 | aceita |
| [0014](adr/0014-logs-json-com-excecao-sem-mensagem.md) | Logs em JSON com formatter próprio, lista fechada de chaves e exceções sem mensagem | Mensagem da exceção não ajuda a depurar; linhas do gunicorn em texto | 002 | aceita |
| [0015](adr/0015-endurecimento-de-producao-e-check-deploy-na-ci.md) | Endurecimento de produção (HTTPS, HSTS de 1 ano, cookies seguros) e `check --deploy --fail-level WARNING` na CI | HSTS longo difícil de desfazer; health isento do redirecionamento | 002 | aceita |

<!-- uma linha por ADR, na ordem de criação; ex.:
| [0001](adr/0001-autenticacao-jwt.md) | Autenticação com JWT (simplejwt) | Sem revogação de token nesta versão | 002 | aceita |
-->

## Erros encontrados

<!-- copie o bloco abaixo para cada erro relevante
### E-NNN — <título curto do problema>
- **Data / spec:** AAAA-MM-DD · NNN
- **Sintoma:** o que apareceu (mensagem, teste falhando, comportamento).
- **Causa raiz:** por que aconteceu.
- **Correção:** o que foi feito (link do commit ou PR).
- **Como evitar:** teste, regra de lint ou mudança no AGENTS.md adicionada.
- **Origem:** humano · Claude Code · Codex · ambiente
-->

### E-001 — Gunicorn 27 sem permissão para criar o socket de controle
- **Data / spec:** 2026-12-08 · 001
- **Sintoma:** na primeira subida com `docker compose up --build`, o health respondia 200, mas o
  log do `web` mostrava `[ERROR] Control server error: [Errno 13] Permission denied: '/home/app'`.
- **Causa raiz:** o gunicorn 27 abre um servidor de controle com socket em
  `~/.gunicorn/gunicorn.ctl`, e o usuário `app` da imagem tinha sido criado com
  `--no-create-home`, então `/home/app` não existia.
- **Correção:** `useradd --create-home` no `Dockerfile` (commit
  `fix(docker): cria home do usuário app para o socket de controle do gunicorn 27`).
- **Como evitar:** ao subir a imagem, conferir o log do `web` além do `curl` no health; o ADR 0008
  registra o motivo do diretório home.
- **Origem:** Claude Code

### E-002 — Verificação da imagem passava pelo entrypoint
- **Data / spec:** 2026-12-08 · 001
- **Sintoma:** o comando de verificação de T021,
  `docker run --rm lacrei-consultas-api:local python -c "import django, ..."`, falhou com
  `ImproperlyConfigured: settings.DATABASES is improperly configured`.
- **Causa raiz:** com `ENTRYPOINT ["sh", "docker/entrypoint.sh"]`, os argumentos do `docker run`
  viram o `CMD`; o entrypoint roda `wait_for_db` antes, sem banco nem variáveis.
- **Correção:** verificar com `docker run --rm --entrypoint python lacrei-consultas-api:local -c
  "..."`. A imagem estava correta.
- **Como evitar:** usar `--entrypoint` em verificações da imagem; registrado no ADR 0008.
- **Origem:** Claude Code (instrução do `tasks.md`)

### E-003 — 503 do health levava 9 s com o banco parado no compose
- **Data / spec:** 2026-12-08 · 001
- **Sintoma:** na validação do quickstart (T031), `docker compose stop db` seguido de `curl` no
  health respondeu 503 em 9,1 s; o SC-002 exige no máximo 4 s. Com `docker compose pause db`, o
  tempo ficou em 3,6 s.
- **Causa raiz:** com o contêiner parado, o nome `db` deixa de existir no DNS interno do Docker,
  que repassa a consulta ao DNS do computador; a resolução só falhava depois de cerca de 8 s
  (medido com `socket.getaddrinfo` dentro do `web`). O `connect_timeout` de 3 s só conta depois
  de o nome ser resolvido. Os testes automatizados não pegam isso porque simulam a falha.
- **Correção:** `dns_opt: [timeout:1, attempts:1]` no serviço `web` do `docker-compose.yml`
  (commit `fix(docker): limita a resolução de DNS do web para o 503 do health caber em 4 s`). 503
  medido em 1,3 a 1,6 s depois da correção.
- **Como evitar:** o passo 2 do quickstart mede os dois cenários (`stop` e `pause`); o ADR 0006
  registra que o tempo de DNS precisa ser medido de novo na plataforma de deploy (005).
- **Origem:** ambiente (Docker Desktop no Windows), encontrado pelo Claude Code

### E-004 — Requisição malformada dentro do DRF respondia 500
- **Data / spec:** 2026-12-09 · 001
- **Sintoma:** na revisão do PR #2, `GET /api/v1/health/` com mais de 1000 parâmetros na URL
  respondia 500 `internal_error` e registrava um traceback em nível ERROR; o esperado é 400.
- **Causa raiz:** o `EXCEPTION_HANDLER` próprio transformava em 500 toda exceção que não fosse
  `APIException`. O handler padrão do DRF devolve `None` nesses casos, e o Django responde 400
  para a família `SuspiciousOperation` (`TooManyFieldsSent`, `RequestDataTooBig`). Esse
  comportamento se perdeu ao substituir o handler.
- **Correção:** `SuspiciousOperation` vira `bad_request` (400) no envelope, com log de aviso só
  com o tipo (commit `fix(core): requisição malformada dentro do DRF responde 400, não 500`).
  Conferido no compose: 1001 parâmetros respondem 400.
- **Como evitar:** dois testes em `test_erros.py` (handler isolado e ponta a ponta com
  `DATA_UPLOAD_MAX_NUMBER_FIELDS=2`); ADR 0004 atualizado.
- **Origem:** Claude Code, encontrado na revisão com `/code-review`

### E-005 — Entrypoint da imagem rodava com settings diferentes das do gunicorn
- **Data / spec:** 2026-12-09 · 001
- **Sintoma:** na revisão do PR #2, `docker run` da imagem sem variáveis falhava com
  `settings.DATABASES is improperly configured`, em vez de listar as variáveis obrigatórias
  ausentes (FR-005).
- **Causa raiz:** sem `DJANGO_SETTINGS_MODULE`, o `manage.py` (usado pelo entrypoint em
  `wait_for_db` e `migrate`) cai em development, e o `config/wsgi.py` (gunicorn) cai em
  production. O compose esconde a diferença porque define a variável.
- **Correção:** `ENV DJANGO_SETTINGS_MODULE=config.settings.production` no `Dockerfile` (commit
  `fix(docker): entrypoint da imagem usa as mesmas settings do gunicorn`). Agora a mesma execução
  termina com `Variáveis de ambiente obrigatórias ausentes: APP_ENV, DJANGO_ALLOWED_HOSTS, ...`.
- **Como evitar:** ADR 0001 e README registram que a imagem usa produção por padrão; o teste de
  fumaça da imagem na spec 005 deve rodar sem `DJANGO_SETTINGS_MODULE`.
- **Origem:** Claude Code, encontrado na revisão com `/code-review`

Na mesma revisão, dois ajustes menores sem erro observado: `.dockerignore` passou a excluir
qualquer `.env*` (antes só `.env`) e a chave do cache do Poetry na CI passou a incluir a versão
exata do Python.


| ID | Melhoria | Motivo | Esforço (P/M/G) | Prioridade |
| --- | --- | --- | --- | --- |
| M-001 | Revogação de refresh token (blacklist) | Logout real e resposta a vazamento | P | Alta |
| M-002 | Duração de consulta com bloqueio de sobreposição | Hoje só o mesmo horário exato é bloqueado | M | Média |
| M-003 | `statement_timeout` por conexão no health | Um banco que aceita a conexão mas não responde não é limitado pelo `connect_timeout` de 3 s e pode prender o health até o `--timeout 30` do gunicorn (risco aceito no ADR 0006) | P | Média |
| M-004 | Schema OpenAPI cobrindo o health e as respostas de erro da 001 | Pendência da spec 005 (constituição P7, seção Vigência); até lá o contrato vive em `specs/001-fundacao/contracts/` | P | Alta (na 005) |
| M-005 | Tirar as migrations do entrypoint do contêiner | Com mais de uma instância subindo junto, duas podem migrar ao mesmo tempo; pendência da 005 (ADR 0007) | P | Alta (na 005) |
| M-006 | Log de erro inesperado sem a mensagem da exceção | O traceback em `api.errors` (e em `django.request`) inclui a mensagem da exceção, que pode trazer valores de linhas do banco (ex.: `IntegrityError` com e-mail). Na 001 não há dado pessoal, mas a regra de logs sem dados pessoais precisa cobrir isso; pendência da 002 (logs) | P | Alta (na 002) |

## Dependências adicionadas

| Pacote | Versão | Para quê | Spec |
| --- | --- | --- | --- |
| `django` | `~5.2.20` | Framework exigido pelo desafio; 5.2 é LTS (suporte até abril de 2028) | 001 |
| `djangorestframework` | `~3.18.3` | Exigido pelo desafio; views, handler de exceções e renderização JSON | 001 |
| `psycopg[binary]` | `~3.3.10` | Driver PostgreSQL recomendado pelo Django 5.2; o pacote binário evita compilar a libpq na imagem | 001 |
| `gunicorn` | `~27.0.1` | Servidor WSGI do contêiner; `runserver` não serve para produção (ADR 0008) | 001 |
| `ruff` (dev) | `0.17.6` | Lint e formatação (P1); versão exata porque versões novas mudam a formatação | 001 |
| `coverage` (dev) | `~7.18.0` | Cobertura com `fail_under = 70` (P2) | 001 |

## Emendas da constituição

Toda mudança em `.specify/memory/constitution.md` ganha uma linha aqui, como exige a seção
Governance da constituição. Versão semântica: MAJOR remove ou redefine princípio; MINOR adiciona
princípio ou seção ou amplia regra; PATCH só esclarece redação.

| Versão | Data | Mudança | Justificativa |
| --- | --- | --- | --- |
| 1.0.0 | 2026-12-08 | Ratificação: princípios P1–P8, Restrições de Produção, Fluxo de Desenvolvimento e Governance. | Ponto de partida do projeto. |
| 1.1.0 | 2026-12-08 | P4: 503 entra na lista de status semânticos, e o endpoint de saúde com o banco indisponível responde 503 com o próprio corpo de saúde (`status`, `database`, `environment`, `version`), única exceção ao envelope de erro. Nova seção Vigência: `check --deploy` sem alertas vale a partir da spec 002; o schema OpenAPI de P7 vale a partir da spec 005, que documenta também o health e os erros da 001. | A spec 001 decidiu que o health responde 503 com o corpo de saúde, o que a 1.0.0 não permitia (achado C1 do `/speckit-analyze`). As duas regras adiadas dependem de CI de segurança (002) e de ambiente de produção (005), que ainda não existem; a vigência explícita substitui o "adiado por decisão" do plano (achado H1). |
| 1.2.0 | 2026-12-09 | P3: exceção única à sanitização para senhas, que passam por serializer com tamanho máximo, mas não são alteradas nem recusadas pela regra de texto (HTML, caracteres de controle, espaços nas pontas); continuam proibidas em exibição, texto guardado e log. | A spec 002 decidiu nas Clarifications que a senha fica fora da regra de texto, porque remover espaços ou recusar `<` impediria a pessoa de usar a própria senha. Registrar a isenção só em ADR contrariaria a Governance ("nunca ignorando o princípio"): achado D1 (CRITICAL) do `/speckit-analyze` da 002. |

## Uso de IA

<!-- o que cada agente fez, onde o humano corrigiu ou decidiu diferente -->
