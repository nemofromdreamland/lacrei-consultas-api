# Handoff da spec 005-cicd-docs

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-10, 18h30 (terceira sessão do dia, só
  a T033; a primeira fez T001 a T012 e a segunda, T013 a T032).
- **Branch e último commit:** `005-cicd-docs`, `chore(handoff): 005 após tarefa T033` (commit
  deste arquivo; o anterior é `2884987 chore(handoff): 005 após tarefa T032, fase 6 pela opção
  (b)`). Branch **não publicada** (sem push).
- **Concluído (IDs de tasks.md):** T001 a T033 (fases 1 a 5 inteiras e a T033 da fase 6). T001 a
  T012 na primeira sessão; T013 a T032 na segunda; T033 na terceira.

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
  | T033 | marcada no commit deste handoff (ação externa no Neon, sem commit próprio) |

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

- **Em andamento (o que ficou pela metade e onde):** nada. Árvore limpa depois deste commit.
- **Próxima tarefa:** T034 (fase 6, **PARADA**, feita pela pessoa responsável no Render e no
  GitHub, com a lista preparada pelo agente a partir de `contracts/deploy.md` e
  `contracts/configuracao.md`): Web Service Docker, Free, região Virginia (US East), Auto-Deploy
  Off, Health Check Path `/api/v1/health/`, variáveis do serviço; ambiente `producao` no GitHub
  com regra de branch só `main`, segredos `RENDER_DEPLOY_HOOK_URL` e `DATABASE_URL` e variável
  `PRODUCAO_URL`. Nenhuma ação externa sem confirmação, uma a uma.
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
- **Estado de testes e lint:** suíte inteira verde com **493 testes** (463 ao fim da fase 2;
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
  - esta sessão: `config/env.py` (T013); `config/settings/base.py` (T015, T019, T022);
    `config/settings/production.py` (T015, T022, T023); `.github/workflows/ci.yml` (T017, T028);
    `.env.example` (T018, T031); `Dockerfile` (T020); `docker/entrypoint.sh` e
    `docker-compose.yml` (T026, juntos, como a tarefa pede).
  - Exceções à separação: T005 (teste de rotas públicas junto de `config/urls.py`, autorizado) e
    T015 (`test_configuracao.py` e `test_seguranca_producao.py` junto das settings, autorizado
    pelo tasks.md).
- **Pacotes transitivos do drf-spectacular 0.30.0 (para a tabela da T042):** attrs 26.1.0,
  inflection 0.6.1, jsonschema 4.26.0, jsonschema-specifications 2025.9.1, pyyaml 6.0.4,
  referencing 0.37.0, rpds-py 2026.9.1, uritemplate 4.2.0. Django 5.2.20 e DRF 3.18.3 sem
  mudança. Ponto de partida da T001: 0 avisos e 4 erros do gerador (1 único: `HealthView`
  "unable to guess serializer"), schema válido com as 7 rotas: compatível com o DRF 3.18.3.
  Nenhuma dependência nova nesta sessão.
- **Decisões tomadas que ainda não viraram ADR (para "Desvios" da T042):**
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
  - Próximo erro: **E-024**.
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
  - README: a frase "ao fim da spec 004, são 425 testes e a cobertura total está em 99%"
    (seção "Testes, cobertura e lint") não foi atualizada; atualizar na fase 7 com o número final.
    Os valores "a medir (T037)" e o domínio "a definir" do README e do `docs/ROLLBACK.md` são
    preenchidos na T037.
  - Ferramentas no Windows (Git Bash): `python -c` com várias linhas não chega inteiro ao Python
    (use um arquivo `.py`); um caminho `C:/...` no `PATH` quebra no `:` da unidade (use
    `/c/...`); o `jq` não existe localmente (o `ubuntu-latest` da CI tem).
- **Comandos para retomar:**

  ```bash
  git switch 005-cicd-docs && git status && git log --oneline -3
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 493 testes, OK
  poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json; rm -f schema.json
  ```
