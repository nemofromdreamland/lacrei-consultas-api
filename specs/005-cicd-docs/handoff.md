# Handoff da spec 005-cicd-docs

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (oitava sessão: C24 e C14 pelo PR
  de ensaio #7, T036 concluída, T037 e PR de acompanhamento; a sétima fez C15 a C25 menos o C24,
  E-027 e E-028; a sexta, o merge do PR #6, o E-026, a T035 e o começo da T036; a quinta, a
  revisão do PR #6; as anteriores, T001 a T034 e a fase 7).
- **Branch e último commit:** `005-cicd-docs`, `chore(handoff): medições da spec 005 em produção`
  (commit deste arquivo). Os commits até `4f5e277` foram publicados e entraram na `main` pelo PR
  de ensaio #7 (merge `f75633a`, oitava sessão). `origin/main` = `f75633a`.
- **Concluído (IDs de tasks.md):** T001 a T036, T038 a T048 (T035 na sexta sessão, depois do
  merge, junto do E-026 em `f2d30e8`; T036 na oitava). **Aberta: T037** (antes: T035 a T037), de
  propósito (opção (b): o primeiro deploy é o job `deploy` da `main` depois do merge). A parte
  externa da T045 foi feita na quarta sessão: branch publicada, PR #6 aberto, CI verde (lint,
  test, build; deploy pulado), ROADMAP "concluída" em `27eb796`.

  | Tarefa | Commit |
  | --- | --- |
  | T001 | `435a704` build(deps): adiciona drf-spectacular 0.30 |
  | T002 | `a559965` docs(roadmap): spec 005 em implementação |
  | T003 | `5f04252` build(config): drf-spectacular, templates e settings do schema |
  | T004 | `593dec3` feat(core): views do schema e da documentação com erros no envelope JSON |
  | T005 | `7f5c93b` build(config): rotas schema/ e docs/ em /api/v1/ |
  | T006 | `26beb13` test(core): rotas de documentação públicas com erros no envelope |
  | T007 | `f142cf8` feat(core): AutoSchema com envelope de erro e schema do health e do token |
  | T008 | `0756da5` build(config): AutoSchemaLacrei como gerador do schema |
  | T009 | `c0fad96` test(core): cobertura do schema, envelope, health e token |
  | T010 | `783d8be` feat(profissionais): schema OpenAPI com filtros, 400 repetido e motivos do 409 |
  | (antes da T011) | `cf4e698` build(config): nomes dos enums do schema |
  | T011 | `87d2673` feat(consultas): schema OpenAPI com filtros, 400 repetido e motivos do 409 |
  | T012 | `7628751` ci(cicd): schema OpenAPI validado sem avisos no job lint |
  | (handoff) | `bb29292` chore(handoff): 005 após tarefa T012 |
  | T013 | `a7591aa` build(config): leitor de DATABASE_URL com TLS opcional |
  | T014 | `4bde297` test(core): leitura da DATABASE_URL e exigência de TLS |
  | T015 | `e1303a4` build(config): DATABASE_URL nas settings, obrigatória com TLS em produção |
  | T016 | `544a130` test(core): DATABASE_URL nas settings de cada ambiente |
  | T017 | `1e1f146` ci(cicd): checagem de produção com DATABASE_URL fictícia |
  | T018 | `fd78cc3` build(config): DATABASE_URL documentada no .env.example |
  | T019 | `97bac2d` build(config): versão do health pelo RENDER_GIT_COMMIT sem APP_VERSION |
  | T020 | `bacaf78` build(docker): APP_VERSION vazia por padrão na imagem |
  | T021 | `9ba6aca` test(core): ordem de leitura da versão do health |
  | T022 | `e847c1e` build(config): limites de requisição contados em cache no banco em produção |
  | T023 | `0288efb` docs(config): motivo da exceção do health no redirecionamento HTTPS |
  | T024 | `ad05ab9` test(core): cache em banco dos limites de requisição em produção |
  | T025 | `9c975a9` feat(core): comando conferir_banco para a collation pt-BR-x-icu |
  | T026 | `80e777e` build(docker): migrations na subida só com RUN_MIGRATIONS_ON_START |
  | T027 | `39d6fde` test(core): entrypoint migra só com a variável e compose a liga |
  | T028 | `1c4f76f` ci(cicd): job deploy na main com migrations, conferência do banco, gancho e fumaça |
  | T029 | `7bc3cd6` docs(rollback): procedimento de rollback de código, migration e banco |
  | T030 | `c0fd878` docs(readme): produção, documentação da API, deploy, variáveis e primeira conta |
  | T031 | `8d5f7cf` build(config): RUN_MIGRATIONS_ON_START e versão no .env.example |
  | T032 (correção) | `f3bba02` fix(core): conferir_banco não acusa falha de conexão como collation ausente (E-023) |
  | T032 | marcada em `8608e2a` chore(handoff): 005 após tarefa T032 (a tarefa não tem commit próprio) |
  | T033 | marcada em `303ba7c` chore(handoff): 005 após tarefa T033 (ação externa no Neon) |
  | T034 | marcada em `0370af1` chore(handoff): 005 após tarefa T034 (ação externa no Render e no GitHub) |
  | T038 | `c0b2490` docs(adr): 0026 deploy pela CI e 0027 conexão por DATABASE_URL |
  | T039 | `371a6c7` docs(adr): 0028 limites em cache no banco e 0029 health no Render |
  | T040 | `5662706` docs(adr): 0030 versão pelo commit, 0031 schema OpenAPI e 0032 Swagger UI |
  | T041 | `4471765` docs(adr): notas de encerramento das pendências da 005 nos ADRs 0003 a 0019 |
  | T042 | `fa09237` docs(decisoes): ADRs 0026 a 0032, melhorias resolvidas e novas da spec 005 |
  | T043 | `61c56a9` docs(agents): estrutura e comandos da spec 005 |
  | (T044, converge) | `eaa85fb` docs(tasks): tarefas da convergência da spec 005 (T046 a T048) |
  | T046 | `74f5dc8` docs(cicd): valores de produção marcados para o primeiro deploy pela main |
  | T047 | `6ff6b83` docs(readme): número de testes e cobertura ao fim da spec 005 |
  | T048 | `b9efd17` build(config): aviso da DATABASE_URL com localhost no compose no .env.example |
  | T044 | `ec808a7` docs(tasks): converge da spec 005 concluído com T046 a T048 |
  | T045 | `d722d40` docs(roadmap): spec 005 em revisão; `27eb796` docs(roadmap): spec 005 concluída |
  | revisão | `558441f` fix(core): conferir_banco só acusa collation ausente com SQLSTATE 42704 (E-024) |
  | revisão | `78ad907` docs(agents): workflows com o job deploy no ci.yml, sem deploy.yml (E-025) |
  | revisão | `5a06a55` docs(adr): 0028 cita a dependência do banco nas rotas com limite |
  | revisão | `d47662c` docs(decisoes): melhorias M-026 a M-029 da revisão do PR #6 |
  | revisão | `0d618a4` docs(core): comentários do conferir_banco sobre a mensagem do banco e o teste do sqlstate |
  | revisão | `68ab40c` docs(readme): 494 testes depois da revisão do PR #6 |

- **Revisão do PR #6 (quinta sessão, `/code-review high`, duas rodadas; cada decisão tomada pela
  pessoa responsável antes de corrigir):**
  - Rodada 1, 9 achados, todos menores. Aplicados: `conferir_banco` acusava collation ausente
    para qualquer `ProgrammingError` (permissão negada, tabela ausente) → só SQLSTATE `42704`,
    com teste que falhava no código antigo (**E-024**); `AGENTS.md` citava um `deploy.yml`
    inexistente (**E-025**, só documentação). Documentado: com o banco fora do ar, toda rota com
    limite responde 500, inclusive a documentação (o health não tem limite e mantém o 503), no
    "Do que abrimos mão" do ADR 0028. Melhorias: **M-026** (conferências de entrada do job
    `deploy`: barra final da `PRODUCAO_URL` e segredo do gancho antes de migrar), **M-027**
    (`DATABASE_URL` exportada alcançando `test`/`migrate` por engano), **M-028** (limites da
    descrição do schema lidos das settings), **M-029** (`test_entrypoint.py` sem o PyYAML
    transitivo). Descartado: arquivos compartilhados no mesmo commit que testes (T005 e T015, as
    duas exceções já autorizadas).
  - Rodada 2 (sobre `27eb796..HEAD`): nenhum bug. Aplicados dois comentários no `conferir_banco`
    e no teste novo. Descartado: host do Neon e nome do papel podem aparecer no log público do job
    numa falha de conexão (nunca a senha); risco já aceito na armadilha 9 do `tasks.md`.
  - Job `deploy` conferido sem achado: ordem dos passos, segredos só no `env` dos passos que os
    usam, nada impresso, concorrência na `main` sem cancelamento. Nenhuma rota, regra ou resposta
    das specs 001 a 004 mudou (FR-034). Próximos números livres: **E-026**, **M-030**.

- **Resultado da T033 (Neon, feito pela pessoa responsável no console em 2026-12-10, conferido
  pelo agente com prints e texto das consultas; nenhum segredo registrado):**
  - projeto `lacrei-prod`, plano **Free**, branch `production` (padrão e única), banco `neondb`;
  - região **AWS US East 1 (N. Virginia)** (`aws-us-east-1`). O Render Free não tem São Paulo; o
    serviço do Render vai na região **Virginia (US East)**, a mesma do banco (T034);
  - `SHOW server_version;` → **`17.12`** (ADR 0009 atendido);
  - `SELECT collname FROM pg_collation WHERE collname = 'pt-BR-x-icu';` → **1 linha,
    `pt-BR-x-icu`**. O plano B da R4 (`CreateCollation`) **não é necessário**;
  - `SELECT count(*) FROM pg_tables WHERE schemaname = 'public';` → **0** (banco vazio; o
    primeiro `migrate` do job `deploy` parte do zero);
  - conexão **direta** (sem `-pooler`) guardada só pela pessoa responsável, para T034 e T035;
  - a conta do Neon tem um segundo projeto, `lacrei-staging` (mesma região, criado em
    2026-12-08 junto do `lacrei-prod`), **fora da spec**: não entra no deploy nem nos segredos, e
    o agente não o usa nem o apaga. O contrato `deploy.md` fala em "Free (1 projeto)"; o plano
    Free do Neon aceita mais de um projeto, então isso não muda nada no deploy.

- **Resultado da T034 (Render e GitHub, feitos pela pessoa responsável em 2026-12-10 seguindo a
  lista do agente; nenhum segredo registrado):**
  - Render: Web Service `lacrei-consultas-api`, Docker, Free, repositório e branch `main`,
    endereço **`https://lacrei-consultas-api.onrender.com`** (sem sufixo, então
    `DJANGO_ALLOWED_HOSTS=lacrei-consultas-api.onrender.com` ficou como foi digitado). Conferidos
    pela pessoa: **Auto-Deploy Off** e **Health Check Path `/api/v1/health/`**. Região escolhida:
    Virginia (US East), pela lista; não foi conferida por print;
  - variáveis do serviço: `APP_ENV=production`, `DJANGO_SECRET_KEY` (gerada no terminal da
    pessoa, não guardada), `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL` (conexão direta do Neon, sem
    `-pooler`), `THROTTLE_NUM_PROXIES=1`, `THROTTLE_RATE_TOKEN=5/min`, `THROTTLE_RATE_ANON=60/hour`,
    `THROTTLE_RATE_USER=1000/hour`, `PORT=8000`, `WEB_CONCURRENCY=2`. Não definidas:
    `CORS_ALLOWED_ORIGINS` (ausente vale lista vazia, `env_origins`), `DJANGO_SETTINGS_MODULE`,
    `APP_VERSION`, `RUN_MIGRATIONS_ON_START`, `DJANGO_DEBUG` e **nenhuma `POSTGRES_*`**;
  - GitHub: ambiente **`producao`** com regra de branch só `main`, segredos de ambiente
    `RENDER_DEPLOY_HOOK_URL` e `DATABASE_URL` e variável `PRODUCAO_URL =
    https://lacrei-consultas-api.onrender.com` (conferidos pela pessoa: sim para todos);
  - **Desvio da opção (b) (para "Desvios" da T042):** ao criar o serviço, o Render faz um
    primeiro deploy sozinho ("First Deploy"), mesmo com Auto-Deploy Off. Ele usou a `main` de
    então (`7d0c434`, código da 004) e **falhou como esperado** ("Exited with status 1"): o
    `production.py` da 004 exige as `POSTGRES_*` (`require_env`, linha 10), que não existem no
    Render, e parou antes do `wait_for_db` e do `migrate` do entrypoint antigo. Nenhuma conexão
    com o Neon, nenhuma tabela criada. **Armadilha**: não acrescentar `POSTGRES_*` no Render para
    "consertar" esse deploy; com elas, o entrypoint da 004 rodaria `migrate` no Neon a partir da
    imagem (contra o FR-006). O serviço fica "Deploy failed" até o job `deploy` da `main` publicar
    o merge desta spec. **Não usar "Manual Deploy"** antes do merge.

- **Merge do PR #6 e primeiro deploy pela `main` (sexta sessão, Claude Code, 2026-12-10/11;
  nenhum segredo registrado):**
  - PR #6 mergeado em 2026-12-10 às 23:23:28 UTC, merge
    `db53beb051ea6e524415e7c9c328d6fbf7e9275b`.
  - Execução 48671887068 da `main`, **tentativa 1**: lint, test, build, `migrate`,
    `createcachetable` e `conferir_banco` ok; gancho aceito (HTTP 200) às 23:24:30; fumaça
    **vermelha** às 23:36:36 ("Tempo esgotado (12 min). Última resposta do health: HTTP 000:").
    Causa: **E-026** (a `DATABASE_URL` do Render tinha como valor a descrição da lista da T034).
    No log do Render: `ImproperlyConfigured: DATABASE_URL inválida. Use postgres://...` (sem
    repetir o valor), `KeyError: 'wait_for_db'` antes dele (efeito do mesmo erro: o Django não
    carregou as settings para achar o comando) e "Port scan timeout reached". A pessoa
    responsável corrigiu a variável no painel (só "Save").
  - **Tentativa 2** (rerun do job `deploy`, autorizado), 2026-12-11: "No migrations to apply.",
    collation conferida, gancho aceito às 00:09:53, fumaça **verde** às 00:11:09 ("Produção no
    ar com db53beb..."). Health público: `{"status":"ok","database":"ok",
    "environment":"production","version":"db53beb..."}`.
  - A tentativa 1 **não vale** como medida do SC-002 (falhou por configuração); o tempo do merge
    até a produção é medido num merge normal (o do commit de ensaio do rollback, C24).
- **Resultado da T035 (2026-12-11, conferido pelo agente com o log do Render colado pela pessoa
  responsável):**
  - log do deploy de `db53beb`, em ordem: `==> Deploying...`, `Banco de dados disponível.`
    (`wait_for_db`), `Starting gunicorn 27.0.1`, `Listening at: http://0.0.0.0:8000`,
    `Using worker: sync`, `Booting worker with pid` **duas vezes** (00:10:29). **Nenhuma linha de
    `migrate`** na subida (FR-006) e **2 workers** (`WEB_CONCURRENCY=2`, R1);
  - logs da API em JSON com `request_id` (adianta o C22). `HEAD /` → 301 são as sondas de porta
    do Render por HTTP interno (o health é isento, ADR 0029); o primeiro health levou 5,1 s
    (primeira conexão com o Neon), os seguintes 20 a 50 ms;
  - **primeira conta** criada pela pessoa responsável no próprio terminal (Git Bash), pelo
    procedimento do README (`read -rs`, `createsuperuser`, `unset`, conferido com
    `${DATABASE_URL:-limpa}`). Conferência: `POST /api/v1/auth/token/` em produção com a conta
    nova → **200** (corpo montado de variáveis lidas com `read`, sem senha na linha de comando;
    `unset` depois). Nenhum usuário, senha ou conexão passou pelo agente;
  - armadilha para o README/quickstart: no Windows, os comandos com `read -rs` só funcionam no
    **Git Bash**; no PowerShell, `&&` dá erro de sintaxe (PowerShell 5.1) e nada é definido.

- **T036 em andamento (quickstart parte C; sexta e sétima sessões, 2026-12-11; nenhum segredo,
  IP ou host do Neon registrado):**
  - **C12** (00:41:06 UTC): health 200, `database: ok`, `environment: production`, `version` =
    `db53beb051ea6e524415e7c9c328d6fbf7e9275b`. OK.
  - **C13**: `http://` → 301 para `https://` (borda do Render); `https://.../api/v1/consultas/`
    → 401 com `www-authenticate: Bearer realm="api"`, sem laço; HSTS
    `max-age=31536000; includeSubDomains; preload`. OK.
  - **C14 (SC-002)**: **2 min 24 s** (meta: 15 min). PR de ensaio #7 mergeado às 12:13:59 UTC
    (merge `f75633a865e92b8a05df9f8de8fadf3f0f9e0bf6`, `gh pr merge 7 --merge`). Execução
    48780423413 da `main`: lint, test e build ok (12:14:04 a 12:14:39); job `deploy` de 12:14:43
    a 12:16:26: "No migrations to apply." às 12:15:02 (o segredo `DATABASE_URL` novo do GitHub,
    trocado no C21/E-028, **funcionou** na primeira vez em que um job o usou), collation
    conferida às 12:15:05, gancho aceito (HTTP 200) às 12:15:06, fumaça verde às 12:16:23
    ("Produção no ar com f75633a..."). A fumaça consulta a cada 15 s, então o tempo real é igual
    ou menor. Log da execução: 0 ocorrências dos padrões de segredo e 26 valores como `***`
    (C25 repetido). A tentativa 1 do deploy do PR #6 não vale (E-026).
  - **C15 (SC-006)**: script da área temporária (urllib, `input`/`getpass`, só OK/FALHOU) rodado
    pela pessoa responsável às 00:54 UTC: **25 de 25 OK**, passos 2 a 12 do quickstart da 004 e
    `GET /api/v1/profissionais/?ordering=nome_social` → 200 (collation `pt-BR-x-icu` no Neon,
    US1-AS4). Ficaram no banco uma pessoa profissional fictícia excluída ("Ana Souza", Santos/SP)
    e duas consultas canceladas.
  - **C16 (M-007, R6)**: **falhou → E-027**. Com `THROTTLE_NUM_PROXIES=1`, 6 pedidos de token
    com senha errada e `X-Forwarded-For: 203.0.113.<n>` diferentes deram 6 × 401; a tabela
    `cache_limites` (consulta só de leitura no console do Neon) mostrou chaves com três endereços
    `10.x` diferentes (intermediários do Render). Com `2` (deploy pelo painel às 01:13 UTC) e `3`
    (01:17 UTC), a 6ª deu 429, mas a chave foi `127.0.0.1` nas duas: um balde só para todos. O
    `X-Forwarded-For` que chega à API não traz o endereço de quem chama. **Valor final no Render:
    `THROTTLE_NUM_PROXIES=1`** (o menor dos males; terceiro deploy pelo painel, ~01:2x UTC). A
    segunda parte do C16 (outra rede) não foi feita (sem rede móvel suficiente) e não é mais
    necessária. Pista para a M-030: as respostas têm `server: cloudflare` e `cf-ray`, ou seja,
    a Cloudflare fica na frente do Render e costuma entregar o endereço real em
    `CF-Connecting-IP`/`True-Client-IP` (não conferido).
  - **C17 (contagem compartilhada)**: **OK por evidência, sem gancho**. As linhas `10.x` de antes
    das 01:13 UTC continuaram na tabela depois de dois deploys (a contagem fica no PostgreSQL), e
    o 429 saiu com 2 workers (contagem compartilhada entre eles). O teste literal (deploy entre o
    3º e o 4º pedido) não serve com 5/min: o deploy pelo painel leva ~50 s e a janela de 1 min se
    esvazia antes. Registrar isso no ADR 0028 (T037).
  - **C18 (FR-029, US2-AS7)**: pela página `/api/v1/docs/` em produção, token, Authorize, pessoa
    profissional fictícia criada (201) e **consulta criada → 201** (01:36 UTC). Um clique anterior
    criou outra consulta às 11:00 de 240 min (o segundo POST no mesmo horário deu 409 de
    sobreposição, regra da 004 funcionando). Limpeza: as duas consultas canceladas (204) e o
    cadastro excluído (204). Nenhuma origem nova no CORS. Armadilha: o Swagger mostra o "Example
    Value" fixo abaixo do "Server response"; quem testa pode confundir os dois.
  - **C19 (primeira chamada depois de parado)**: depois de 6 min sem tráfego, health **200 em
    0,50 s** (o Render chama o health a cada 5 s, então o banco não suspende enquanto o serviço
    está ativo). Segunda chamada (22:56 de Brasília) 200 em 0,54 s, sem intervalo de 16 min
    confirmado. **Serviço suspenso acordando: ~49 s** (medido pelo monitor do C21: primeiro pedido
    às 11:56:19 UTC depois de horas parado, quatro tempos esgotados de 10 s e o primeiro 200 às
    11:57:08).
  - **C20 (SC-004)**: 10 de 10 em até 1 s (0,22 a 0,57 s). OK.
  - **C21 (FR-009, R7)**: `nslookup` **não feito** (pulado a pedido da pessoa; a contagem de
    endereços fica "não medida" no ADR 0029 e sem nota no ADR 0006). Troca de senha do papel no
    Neon às ~11:58 UTC (feita também por causa do E-028), com um monitor do agente chamando o
    health a cada 2 s: **5 respostas 503 em 0,27 a 0,60 s** (meta: até 4 s), a primeira às
    11:58:21; **502 a partir de 11:58:34** (o Render tirou a instância do tráfego 13 s depois);
    `DATABASE_URL` nova no Render ("Save and deploy") e health **200 às 12:01:52**
    (`database: ok`, `db53beb`); segredo `DATABASE_URL` do ambiente `producao` atualizado às
    12:04:08 UTC (`gh secret list --env producao`). O segredo novo do GitHub **ainda não foi
    usado por um job `deploy`**: o próximo merge confirma (se estiver errado, o job falha no
    `migrate`, antes do gancho, e a produção não muda).
  - **C22 (FR-013, US1-AS5)**: o `request_id` `ed91fff2-...` do 401 de 00:41 UTC aparece em duas
    linhas JSON no log do Render: `api.auth` (só `código=not_authenticated`) e `api.access`
    (método, caminho, status 401, 1 ms). Sem corpo, token, e-mail, nome ou IP. OK.
  - **C23 (variável ausente)**: **não feito**, por decisão da pessoa responsável (o
    `DJANGO_SECRET_KEY` do Render não foi guardado; recriar invalidaria os tokens; a mensagem de
    variáveis ausentes tem testes automáticos). Registrar como não feito no README/ADR, se citado.
  - **C24 (ensaio de rollback, SC-003)**: **44 s** (meta: 10 min), caminho 1 do
    `docs/ROLLBACK.md`. Commit de ensaio: o merge `f75633a` do PR #7 (só documentação: E-026 a
    E-028, T035 e handoffs; nenhum código, nenhuma migration). A pessoa responsável fez o único
    clique no painel do Render; o agente fez push, PR, CI, merge e medições. Telas reais do
    Render (decisão 10 conferida): serviço → **Events** → deploy de `db53beb` → botão
    **Rollback** → página do deploy com o quadro **Confirm Rollback** ("No configuration changes
    since this deploy.") e o botão **Rollback to this deploy**. O deploy novo aparece com
    "Trigger: Rolled back by you via Dashboard", "Source: db53beb" e duração de 44,6 s. Horários
    (UTC): rollback iniciado às **12:20:26** (campo "Deployed" do Render; a pessoa anotou 12:20:30
    no relógio dela) e health com `db53beb` às **12:21:10** (monitor do agente a cada 2 s). As
    104 chamadas do monitor (12:16:56 a 12:21:10) deram **200**: a troca não derrubou o
    serviço. O deploy de `db53beb` escolhido foi o das 12:01:03 UTC (o da `DATABASE_URL` nova),
    então nenhuma variável voltou. Produção fica em `db53beb` até o merge do PR de acompanhamento
    (o caminho 4, revert, não se aplica a um ensaio só de documentação).
  - **C25 (SC-007)**: árvore e `git log -p origin/main..HEAD` sem segredo (só falsos positivos
    como `primary_key=` e textos que citam os padrões); logs das duas tentativas da execução
    48671887068 (única da `main` com job `deploy`): 0 ocorrências de `onrender.com/deploy`,
    `neon.tech`, `postgres://` com senha, `key=`, `npg_`, `ep-...` ou `srv-...`; os 26 valores
    sensíveis de cada tentativa aparecem como `***`. Repetir a busca antes de cada push.
  - Deploys de `db53beb` pelo painel nesta sessão (todos "Environment updated by you", mesmo
    commit, sem `migrate`, 2 workers, ~49 s): 01:13 (`THROTTLE_NUM_PROXIES=2`), 01:17 (`3`),
    ~01:2x (`1`) e ~11:59 UTC (`DATABASE_URL` nova).
- **Resultado do converge (T044):** 0 CRITICAL, 0 HIGH, 1 MEDIUM, 2 LOW, todos `partial` e já
  feitos: marcadores "a medir (T037)" do README e do `docs/ROLLBACK.md` trocados por "a medir no
  primeiro deploy pela main" (o `ROLLBACK.md` dizia que o ensaio já tinha sido feito; agora diz
  que será); número de testes do README (493, 99%); aviso no `.env.example` sobre `DATABASE_URL`
  com `localhost` no compose (a armadilha anotada na terceira sessão). O código atende spec e plan.
- **Busca de segredos (SC-007, parte do repositório):** `git log -p origin/main..HEAD` e a árvore,
  por `onrender.com/deploy`, `neon.tech`, `postgres://` com senha, `key=`, `npg_` e hosts `ep-...`
  do Neon: só exemplos fictícios (`exemplo.org`, `checagem`, `senha-secreta-de-teste`,
  `senha-local-de-exemplo`) e links da documentação pública do Neon. Os logs dos jobs `deploy`
  (C25) ficam para a T036. O endereço `lacrei-consultas-api.onrender.com` aparece só neste handoff
  (não é segredo); README e `ROLLBACK.md` continuam com `<serviço>` até a pessoa responsável
  confirmar o preenchimento (escopo da T037).
- **Rebase:** `origin/main` (`7d0c434`, merge do PR #5) já é ancestral da branch; o rebase não
  muda nada.
- **Em andamento (o que ficou pela metade e onde):** nada. T036 concluída na oitava sessão (C12
  a C25; C16 falhou e virou E-027/M-030; C23 e o `nslookup` do C21 não feitos por decisão da
  pessoa responsável). Produção em `db53beb` depois do ensaio de rollback. Árvore limpa depois
  deste commit.
- **Próxima tarefa:**
  1. **T037** (autorizada pela pessoa responsável na oitava sessão, inclusive o endereço
     `https://lacrei-consultas-api.onrender.com` no lugar de `<serviço>`): README
     (`THROTTLE_NUM_PROXIES=1` com a ressalva do E-027 e a M-030; tempo do merge até a produção,
     2 min 24 s; 6 min parado → 200 em 0,50 s; serviço suspenso acordando em ~49 s;
     `sslmode=require` com `channel_binding=require`, `verify-full` não testado; nota de que os
     comandos com `read -rs` precisam do Git Bash no Windows), `docs/ROLLBACK.md` (ensaio em
     44 s; nomes reais das telas do Render, ver C24), ADRs 0026 a 0029 (0026: 2 min 24 s; 0027:
     `sslmode`; 0028: E-027, valor 1, C17 por evidência; 0029: 503 em 0,27 a 0,60 s, 502 depois
     de 13 s, endereços não medidos; sem nota no 0006). Commit `docs(cicd): valores medidos em
     produção no README e no rollback`.
  2. PR de acompanhamento: busca de segredos (árvore e `git log -p origin/main..HEAD`), push, PR
     (o que mudou, curl contra produção, Definição de Pronto), CI verde. **Merge só com
     confirmação da pessoa responsável**; depois, acompanhar o job `deploy` (a produção volta
     para a `main`).
- **Decisão da fase 6 (tomada pela pessoa responsável em 2026-12-10): opção (b), primeiro deploy
  depois do merge**, pelo job `deploy` da `main`. Consequências para quem continuar:
  - ordem: T033 (Neon) → T034 (Render e GitHub, com Auto-Deploy Off e o ambiente `producao`) →
    publicar a branch e abrir o PR (T045, só com confirmação) → merge → T035 (primeiro deploy pelo
    job e primeira conta) → T036 (medições) → T037;
  - a T033 vem **antes do merge**: se a collation não existir, o plano B da R4 (migration com
    `CreateCollation`) precisa de decisão e de código nesta branch, antes do PR. **Feita: a
    collation existe, o plano B não entra**;
  - o PR desta spec entra com os valores marcados "a medir (T037)" no README, no
    `docs/ROLLBACK.md` e nos ADRs; as medições voltam num PR de acompanhamento (T037: escrever
    "a medir no primeiro deploy pela main" onde faltar valor e registrar a pendência aqui);
  - o Render aponta para a `main` desde o início, como diz o `contracts/deploy.md`; não há deploy
    pelo painel antes do merge.
- **Estado de testes e lint:** na quinta sessão (revisão), suíte inteira com **494 testes, OK,
  código de saída 0, cobertura 99%** (4895 linhas, 21 sem cobertura); +1 teste
  (`test_outro_erro_de_programacao_nao_e_acusado_como_collation_ausente`). Ruff check e format
  limpos. Antes, na quarta sessão (fase 7, só documentação e `.env.example`),
  suíte conferida ao assumir e de novo com cobertura na T047: **493 testes, OK, código de saída 0,
  cobertura 99%** (4883 linhas, 21 sem cobertura); Ruff check e format limpos a cada commit.
  Histórico: suíte inteira verde com **493 testes** (463 ao fim da fase 2;
  +30 nesta sessão: 14 em `test_database_url.py`, 8 em `test_configuracao.py`, 4 em
  `test_conferir_banco.py`, 4 em `test_entrypoint.py`). **Cobertura total 99%**
  (4883 linhas, 21 sem cobertura; `config/env.py` 98%, `conferir_banco.py` 100%,
  `production.py` 100%). Ruff check e format limpos.
  `spectacular --validate --fail-on-warn` sai com 0. `check --deploy --fail-level WARNING` com
  `DATABASE_URL=postgres://checagem:checagem@checagem/checagem?sslmode=require` sem alertas.
  Na terceira sessão (T033, sem código), suíte conferida ao assumir: 493 testes, OK, código de
  saída 0.
- **Quickstart parte A (T032), resultado:**
  - A1: 493 testes, cobertura 99%, lint limpo.
  - A2: schema sem aviso (código 0).
  - A3: checagem de produção sem alertas.
  - A4: com `docker compose up --build`, `/api/v1/schema/` → 200 `application/vnd.oai.openapi+json`
    com as 7 rotas (health, token, renovação, profissionais e consultas, lista e detalhe) e o
    esquema `jwtAuth`; `/api/v1/docs/` → 200 `text/html` citando `swagger-ui-dist@5.33.1` e
    `/api/v1/schema/`; `POST /api/v1/docs/` → 405 no envelope JSON. **Não feito**: a parte no
    navegador (obter token na página, Authorize, `GET /api/v1/consultas/` → 200; US2 cenário 7),
    que precisa de uma pessoa e de uma conta local. Fica para a pessoa responsável (ou para a
    fase 6, no item C18, em produção).
  - A5: compose mostra o `migrate` na subida; a imagem sozinha (`docker run` com settings de
    desenvolvimento) mostra só `wait_for_db` e o gunicorn, nenhum `migrate`.
  - A6: `DATABASE_URL` local → `check` sem erro; `mysql://...` → mensagem do contrato, sem repetir
    o valor; senha errada só na `DATABASE_URL` → falha de autenticação (prova que a URL prevalece
    sobre as `POSTGRES_*` do `.env`). Foi aqui que apareceu o E-023.
  - SC-005 (seguir só o README e anotar o tempo): **não feito**; depende da pessoa responsável.
- **Arquivos compartilhados alterados (todos previstos no plan.md, cada um em commit separado do
  código de app, exceto as exceções autorizadas):**
  - primeira sessão: `pyproject.toml` e `poetry.lock` (T001); `config/settings/base.py` (T003,
    T008, `cf4e698`); `config/urls.py` (T005); `.github/workflows/ci.yml` (T012);
  - segunda sessão: `config/env.py` (T013); `config/settings/base.py` (T015, T019, T022);
    `config/settings/production.py` (T015, T022, T023); `.github/workflows/ci.yml` (T017, T028);
    `.env.example` (T018, T031); `Dockerfile` (T020); `docker/entrypoint.sh` e
    `docker-compose.yml` (T026, juntos, como a tarefa pede).
  - quarta sessão: `.env.example` (T048, commit próprio `b9efd17`). Nenhum outro arquivo
    compartilhado; nenhuma dependência nova.
  - Exceções à separação: T005 (teste de rotas públicas junto de `config/urls.py`, autorizado) e
    T015 (`test_configuracao.py` e `test_seguranca_producao.py` junto das settings, autorizado
    pelo tasks.md).
- **Pacotes transitivos do drf-spectacular 0.30.0 (para a tabela da T042):** attrs 26.1.0,
  inflection 0.6.1, jsonschema 4.26.0, jsonschema-specifications 2025.9.1, pyyaml 6.0.4,
  referencing 0.37.0, rpds-py 2026.9.1, uritemplate 4.2.0. Django 5.2.20 e DRF 3.18.3 sem
  mudança. Ponto de partida da T001: 0 avisos e 4 erros do gerador (1 único: `HealthView`
  "unable to guess serializer"), schema válido com as 7 rotas: compatível com o DRF 3.18.3.
  Nenhuma dependência nova nesta sessão.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma nova na quarta sessão. As dez abaixo
  foram registradas na seção "Desvios do `tasks.md` na spec 005" de `docs/DECISOES_E_ERROS.md`
  (T042), junto da opção (b) e do deploy automático do Render na criação do serviço. Lista
  original, mantida para referência:
  1. **T005**: o teste de guarda da 002 que lista as rotas públicas
     (`apps/core/tests/test_autenticacao.py`) ganhou `schema` e `docs` em `ROTAS_PUBLICAS` e foi
     renomeado de `test_apenas_tres_rotas_sao_publicas` para
     `test_so_as_rotas_previstas_na_p3_sao_publicas`, **no mesmo commit** de `config/urls.py`
     (amend autorizado pela pessoa responsável; segunda exceção à separação de arquivos
     compartilhados, além da T015).
  2. **T006 (armadilha 6 / achado C1 confirmado)**: `?version=` era refletido no `info.version`
     do schema e no `Content-Disposition`; com quebra de linha no valor, `/api/v1/schema/`
     respondia **500**. Correção: `SemParametrosLangEVersionMixin` em `apps/core/views.py`
     descarta `lang` e `version` nas duas rotas. O teste cobre `<script>` e CRLF.
  3. **T007**: `details` do `ErroEnvelope` é `DictField(allow_null=True)` (o contrato diz "objeto
     ou null"), não o `JSONField` da tarefa. O suporte ao simplejwt do drf-spectacular não
     reconhece subclasses (`match_subclasses = False`), então `request` e `200` das rotas de token
     são declarados com `TokenObtidoSerializer` e `TokenRenovadoSerializer` (`apps/core/schema.py`).
  4. **`cf4e698`**: `ENUM_NAME_OVERRIDES = {"EstadoDaSaudeEnum": ["ok", "unavailable"]}` (os
     campos `status` e `database` do health geravam o aviso de nome duplicado de enum).
  5. Respostas de erro escritas à mão (409, 400 de filtro) declaram também a resposta de sucesso,
     porque `responses` em dicionário substitui todas as respostas da ação; as demais vêm da
     `AutoSchemaLacrei` por `setdefault`.
  6. **T015**: ajuste dos testes existentes da lista de variáveis de produção, previsto no
     tasks.md e no FR-034: `PRODUCAO_COMPLETA` de `test_configuracao.py` e
     `test_seguranca_producao.py` troca as quatro `POSTGRES_*` por
     `DATABASE_URL=postgres://usuario:senha-secreta-de-teste@host-do-banco/banco?sslmode=require`,
     e a mensagem esperada passa a ser `... ausentes: APP_ENV, DATABASE_URL, DJANGO_ALLOWED_HOSTS,
     DJANGO_SECRET_KEY`. Nenhum teste apagado.
  7. **T013**: `env_database_url` também decodifica (`unquote`) o nome do banco, aceita usuário
     ausente (vazio) e devolve as chaves que `DATABASES["default"].update()` substitui; `base.py`
     aplica a URL sem exigir TLS, e `production.py` relê com `exigir_tls=True`. `ValueError` do
     `urlsplit` (porta não numérica ou fora da faixa) vira a mensagem do contrato com `from None`,
     para a mensagem original não ir junto.
  8. **T024**: `importar_settings` só recarrega `base` e `production`; o teste de desenvolvimento
     tira `config.settings.development` do `sys.modules` e o devolve no fim. As constantes de
     senha e chave do teste evitam nomes com "token"/"password" (Ruff S105/S106), como em
     `test_limites.py`.
  9. **T028**: o job `deploy` tem um passo "Host de produção" que deriva `DJANGO_ALLOWED_HOSTS` de
     `vars.PRODUCAO_URL` e falha se a variável faltar; a `DATABASE_URL` entra só no `env` dos três
     passos de Django (não no job inteiro); a fumaça exige **HTTP 200** além de `version` e
     `environment` (o 503 do health tem o mesmo corpo); a chave do cache do Poetry do `deploy` é
     `poetry-main-...`, separada da dos outros jobs, porque ele instala só as dependências de
     execução. Testado localmente: a fumaça contra o health do compose (sucesso, commit diferente,
     ambiente diferente, servidor fora do ar) e o gancho contra uma URL local (405 → "Gancho
     recusado (HTTP 405)", sem imprimir a URL).
  10. **T029**: os nomes das telas do Render e do Neon no `docs/ROLLBACK.md` ("Events", "Settings
      → Deploy Hook", "Restore") vêm da documentação pública; a research R12 fala em "página
      Deploys". Conferir no ensaio (T036, C24) e corrigir o texto se a tela tiver outro nome.
- **Erros encontrados (para a T042):**
  - **E-021**: o tasks.md não previu o teste de guarda das rotas públicas da 002; o commit da
    T005 deixou a suíte vermelha (1 falha) e foi corrigido com amend antes de publicar.
  - **E-022**: reflexo de `?version=` no schema e no cabeçalho, com 500 por quebra de linha
    (decisão 2 acima).
  - **E-023**: `conferir_banco` capturava qualquer `DatabaseError`, como a T025 descrevia. Com a
    senha errada na `DATABASE_URL`, o comando dizia "A collation pt-BR-x-icu não existe no banco",
    o que mandaria quem lê o log do deploy investigar a collation em vez da credencial. Achado no
    quickstart A6. Correção (`f3bba02`): só `ProgrammingError` (collation inexistente) vira essa
    mensagem; `OperationalError` (conexão, senha) sai com o próprio erro e código 1, sem a senha.
    Teste novo: `test_falha_de_conexao_nao_e_acusada_como_collation_ausente`. Desvio do texto da
    T025 ("`DatabaseError`").
  - E-021 a E-023 registrados em `docs/DECISOES_E_ERROS.md` na T042. Próximo erro: **E-029** (E-024 e E-025 vieram da revisão do PR #6; E-026 a E-028, da T036). Próxima melhoria: **M-031**.
- **Problemas abertos e armadilhas:**
  - O DRF acrescenta `head` ao mapa de ações do viewset na primeira requisição à rota; o teste de
    cobertura de rotas (`test_schema.py`) filtra pelos métodos HTTP. Sem isso, o resultado
    depende da ordem dos testes.
  - No mock de `THROTTLE_RATES`, inclua também `user` (o `UserRateThrottle` é global); sem ele o
    teste recebe 500 de `ImproperlyConfigured`.
  - Ao conferir a suíte, use o código de saída do comando de teste. `... | grep` encadeado com
    `&&` mascara falha (foi assim que o E-021 passou para um commit).
  - O schema responde `Content-Disposition` com o título (tem "·" e "ú"): não é erro.
  - **Concorrência na `main`** (para o ADR 0026): com `cancel-in-progress: false`, o GitHub mantém
    só **uma** execução pendente por grupo; se três merges chegarem seguidos, a do meio pode ser
    substituída pela mais nova antes de começar. A produção termina no commit mais novo, mas nem
    todo merge gera um deploy próprio.
  - **`.env` e compose**: o serviço `web` lê o `.env` (`env_file`). Se alguém descomentar a
    `DATABASE_URL` do `.env.example` com `localhost`, o contêiner tenta o banco em `localhost`
    dele mesmo e não sobe, porque a URL prevalece sobre o `POSTGRES_HOST: db` do compose. Fora do
    contêiner funciona. Vale citar no README na fase 7, se a pessoa responsável quiser.
  - README: número de testes atualizado na T047. Os valores "a medir no primeiro deploy pela
    main" do README, do `docs/ROLLBACK.md` e dos ADRs 0026 a 0029 e o endereço `<serviço>` são
    preenchidos na T037 (o endereço, só com confirmação da pessoa responsável).
  - Ferramentas no Windows (Git Bash): `python -c` com várias linhas não chega inteiro ao Python
    (use um arquivo `.py`); um caminho `C:/...` no `PATH` quebra no `:` da unidade (use
    `/c/...`); o `jq` não existe localmente (o `ubuntu-latest` da CI tem).
- **Comandos para retomar:**

  ```bash
  git switch 005-cicd-docs && git status && git log --oneline -3
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 494 testes, OK
  poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json; rm -f schema.json
  ```
