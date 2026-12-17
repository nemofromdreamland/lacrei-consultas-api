# Handoff · 007-entrega

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-14 (implementação) e 2026-12-17
  (revisão, merge e esta atualização)
- **Branch e último commit:** `007-entrega` · último commit `f910e3f` (`docs(entrega): handoff
  com a revisão do PR #11 e a nota da T019`).
  [PR #11](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/11) **mesclado** na
  `main` em 17/12/2026 pelo agente, com autorização da pessoa responsável só para este PR: merge
  commit `4b1a08d`. A branch `007-entrega` foi mantida. Esta atualização vem da branch
  `007-entrega-pos-merge`, porque a `main` não recebe commit direto.
- **Concluído (IDs de tasks.md):** T001 a T021; T015 marcada por pedido da pessoa responsável,
  com as respostas dela (abaixo).
  - T001 `875dc93` ROADMAP "em implementação"; T002 `063a178` testes; T003 `f115697` rollback;
    T004 `504aa49` decisões técnicas; T005 `984bfc6` rascunho de IA; T006 `a136a1a` DECISOES →
    README; T007 `9f4846a` handoff; T008 `53d1f76` ADR 0040; T009 `1cee29c` índice e M-045;
    T010 `af4fc9d` Ambientes; T011 `213eb4b` 0040 em Decisões técnicas; T012 `0119496` LGPD;
    T013 `44abfef` `docs/ARQUITETURA.md`; T014 `219fca6` links na seção Documentação; revisão
    da seção de IA `40e9aaa`, `30132f4`, `68f881c` e `4ffc164`; T016 `01d9b5b`; T017 `2f32df9`
    bloco "Para quem avalia"; T018 `3871aed` conferências; T019 este commit (fechamento).
  - Fechamento (T019): o `README.md` tem todas as seções do contrato; `docs/DECISOES_E_ERROS.md`
    tem o 0040 no índice, a M-045 e a seção "Uso de IA" apontando para o README; o `AGENTS.md`
    cita a 007 em "Stack e versões" e o `docs/ARQUITETURA.md` em "Estrutura". No fechamento,
    nenhum erro novo; depois vieram o **E-033** (T021, converge) e o **E-034** (revisão do PR #11,
    abaixo).
  - T021 (converge): E-033, "Seis rotas" em `docs/ARQUITETURA.md`.
- **Em andamento (o que ficou pela metade e onde):** nada pela metade.
- **Revisão da seção "Uso de IA e Refatoração" (T015, FR-006, R10): feita em 14/12/2026.** A
  pessoa responsável respondeu os pontos ao agente e mandou aprovar; o agente aplicou as respostas
  e marcou a T015 por pedido dela. Respostas:
  1. onde decidiu diferente da IA: só os casos registrados, que já estavam no texto (PR #9:
     corrigir só os achados 1 e 3, e 2, 4, 5 e 6 viraram melhorias; M-039 documentada sem mudar
     código). O marcador `<!-- REVISÃO ... -->` foi removido;
  2. Codex: não foi usado fora do repositório. A frase passou de "não há sessão dele registrada
     no repositório" para "não foi usado nesta versão";
  3. confirmou a frase "Nenhum dado pessoal real foi exposto, e nenhuma chave, token ou senha
     exposta continua valendo";
  4. confirmou o E-029 como o caso de tipagem.
  Decisões anteriores da mesma revisão, no mesmo dia: frase da parte 4 trocada (commit
  `40e9aaa`), porque a anterior ("nenhuma senha em uso ficou exposta") contradizia o relato do
  E-028; e a seção **não cita o E-028** (commits `30132f4` e `68f881c`: o relato saiu do README,
  e o FR-007, o cenário 3 da US1, o caso-limite, o contrato, o plan, o quickstart e a T005 foram
  ajustados). O registro E-028 continua em `docs/DECISOES_E_ERROS.md` e no handoff da 005 (o
  cabeçalho do arquivo manda nunca apagar, e o texto já está na `main` desde o PR #7); o
  histórico do Git não foi reescrito. As Clarifications e o research da 007 guardam a decisão
  anterior como histórico.
- **T016 (14/12/2026):** conferido no `README.md` (commit `4ffc164`): marcador `<!-- REVISÃO ... -->`
  ausente; seção "Uso de IA e Refatoração" com 40 linhas e as 4 partes, sem citar o E-028.
- **Conferências do quickstart (T018, 14/12/2026)**, sobre `2f32df9`:
  1. Escopo do diff contra `origin/main`: só `README.md`, `AGENTS.md`, `docs/ARQUITETURA.md`,
     `docs/DECISOES_E_ERROS.md`, `docs/ROADMAP.md`, o ADR 0040 e `specs/007-entrega/**`. A `main`
     não andou desde `8db0cf2` (PR #10).
  2. Links: 140 links relativos em 47 arquivos (`README.md` e `docs/**/*.md`), com as âncoras
     calculadas pela regra do GitHub (inclusive as com acento e as 7 do bloco "Para quem
     avalia"): zero quebrados visíveis. O único é o já conhecido `adr/0001-autenticacao-jwt.md`
     dentro do comentário HTML de exemplo de `docs/DECISOES_E_ERROS.md` (não aparece no GitHub;
     não virou E-033). Script no scratchpad, rodado com `python -I`.
  3. Segredos: `test_transversal` OK (7 testes); o `grep` de `postgres://`, `token=` e `senha=`
     nos acréscimos não achou nada; nenhum host `*.asaas.com` nos acréscimos nem em `README.md`,
     `AGENTS.md`, `docs/ARQUITETURA.md` e no ADR 0040.
  4. `ruff check` e `ruff format --check` limpos; suíte inteira com cobertura: 722 testes, OK,
     `exit=0`, cobertura total 99%.
  5. Conteúdo item por item: os 7 itens batem com os contratos; `docs/ARQUITETURA.md` tem as 4
     apps de `apps/` e os 7 middlewares na ordem de `config/settings/base.py`.
  6. Leitura como quem avalia: feita pelo agente, não por uma pessoa sem contexto. O bloco "Para
     quem avalia" está na linha 18 do README, e cada um dos 4 itens obrigatórios fica a um clique;
     as 4 seções somam cerca de 120 linhas. A leitura cronometrada por uma pessoa fica para o
     README no GitHub, depois do push (T020).
  7. Fatos conferidos na fonte: 40 ADRs em `docs/adr/` (sem o 0000); 338 commits fora os de merge
     na `origin/main`, 337 com coautoria do Claude Code e nenhum citando o Codex; Spec Kit 1.0.6
     (`.specify/init-options.json`); E-014, E-018, E-029 e E-032 com origem no Claude Code e
     correções como no README; 0,7% (E-032); PR #9 achados 1 e 3 corrigidos, 2, 4, 5 e 6 como
     melhorias (handoff da 006); M-039 "documentar sem mudar código"; M-012 e M-015 (retenção);
     ROLLBACK: 2 deploys, 6 h, 44 s e 104 chamadas todas 200; ADR 0010 (15 min e 24 h), 0028 (2
     workers), 0033 (10 s), 0037 (teste que varre os arquivos versionados), 0040 (1 a 2 dias);
     `fail_under = 70`; princípio II da constituição. Nenhuma divergência.
  As âncoras do bloco "Para quem avalia" ainda são conferidas no GitHub depois do push (T020).
- **`/speckit-converge` (14/12/2026):** 1 achado, LOW `partial` (FR-019, SC-008):
  `docs/ARQUITETURA.md` dizia "Quatro rotas não exigem token" e listava seis. Virou a T021
  (Phase 10: Convergence), feita antes da T020: texto corrigido para "Seis rotas" e o erro
  registrado como **E-033** em `docs/DECISOES_E_ERROS.md`. FR-003, FR-006, SC-003, SC-006 e
  SC-007 dependem da T020, que já está no `tasks.md`.
- **T020 (14/12/2026):** a `main` não andou (sem rebase); push; PR #11; ROADMAP "em revisão"
  (`b5d3af4`) e depois "concluída" (este commit). No GitHub, na branch do PR: as 6 âncoras do
  bloco "Para quem avalia" e as 51 âncoras internas do README existem no HTML gerado, as 4
  âncoras de E-0xx em `docs/DECISOES_E_ERROS.md` também, e o `docs/ARQUITETURA.md` aparece com
  os diagramas Mermaid. CI do PR verde em `b5d3af4` (push e pull_request): lint, build, test com
  722 testes OK e cobertura de 99%; `deploy` pulado fora da `main`.
- **Revisão do PR #11 (17/12/2026, Claude Code, Opus 5.5):** `/code-review high 11`, pedida pela
  pessoa responsável, que autorizou nesta sessão o merge do PR #11 (exceção à regra "o merge é da
  pessoa responsável", só para este PR). A `main` não tinha andado; o escopo do diff estava dentro
  do permitido. 10 achados, todos de documentação, conferidos no código e corrigidos (registro:
  **E-034**):
  - `9778842` arquitetura: a `core` sem models/services; dependências entre apps pelos imports
    reais (inclusive `conferir_banco` → `Profissional`);
  - `252497e` arquitetura: 401 sem token vem da `IsAuthenticated`, não da autenticação;
  - `ce41833` arquitetura: prazo de 10 s conferido por chamada (M-039), remoção da órfã e o
    resultado `conflito` do webhook (E-030);
  - `d56f402` readme: os 44 s do ensaio de rollback separados das 104 chamadas do monitor;
  - `dccb8e1` readme: `APITestCase` simula a requisição sem servidor; 401 só nas rotas com token;
  - `cef0733` readme e arquitetura: exclusão recusada por consulta agendada que ainda não
    terminou (não só futura);
  - `d9ea5d9` readme: LGPD com a branch `_old_` do Neon e os clientes na Asaas (M-036). Na
    conferência, o nome enviado à Asaas é o nome social da pessoa atendida, não o de quem paga;
  - `1db1ddf` decisoes: E-034;
  - `f910e3f` entrega: este registro e a nota da T019 que dizia "sem E-033".
  Nenhum achado tocou código, teste, config, CI ou dependência, nem as decisões sobre o E-028.
  Antes de cada commit: `ruff check`, `ruff format --check` e `test_transversal` (7 testes OK).
- **Merge e deploy (17/12/2026), passo 1 de "Depois da 007-entrega" do `docs/ROADMAP.md`:**
  - antes do merge, CI do PR verde em `f910e3f` (push e pull_request): lint, build e test com
    "Ran 722 tests", OK e TOTAL 99%; `deploy` pulado; PR `OPEN` e `MERGEABLE`; a `main` não
    tinha andado;
  - `gh pr merge 11 --merge` → merge commit `4b1a08d7e3d2837192cb177f8ac3c410c4d8505c`;
  - run 50160285941 do `ci.yml` na `main`: lint, test, build e **deploy verdes**;
  - `GET https://lacrei-consultas-api.onrender.com/api/v1/health/` →
    `{"status": "ok", "database": "ok", "environment": "production", "version":
    "4b1a08d7e3d2837192cb177f8ac3c410c4d8505c"}`;
  - marcado no corpo do PR #11 o item "Depois do merge: job `deploy` verde e health com o SHA do
    merge".
- **Verificação como quem avalia (17/12/2026, Claude Code), passo 2 de "Depois da 007-entrega":**
  sobre a `main` em `88a2437`, num clone anônimo (`git clone` sem credenciais; repositório
  público) numa pasta nova. A pasta foi chamada `lacrei-avaliacao` para o `docker compose` não
  reusar os contêineres e o volume do projeto de trabalho (sem `name:` no compose, o nome do
  projeto vem da pasta).
  1. `cp .env.example .env` → `docker compose up --build`: health 200 em 16 s, sem editar o
     `.env` (camadas de build já em cache nesta máquina; o README cita 43 s).
  2. Usuário: `createsuperuser --noinput` com a senha em variável (o agente não digita no prompt
     interativo do README); token e renovação 200; rota protegida sem token → 401
     `not_authenticated`.
  3. CRUDs seguindo os exemplos do README: profissionais (POST, GET lista com filtro, GET, PATCH,
     PUT, 409 duplicado, DELETE 204 e depois 404), consultas (POST 50 min, busca por
     profissional, GET, 409 sobreposta, PATCH remarca, PUT, DELETE cancela e continua visível),
     exclusão de profissional com consulta agendada → 409, contas de recebimento (POST, GET
     lista, GET, PATCH), cobranças no mock (POST 201 com 79.99/20.00 e sem o CPF na resposta, GET,
     lista filtrada, DELETE 204). O exemplo literal com `-d` e acentos deu 400 `parse_error` no
     Git Bash, como o README avisa logo acima (E-013); com `--data-binary`, 201 e acentos certos
     no banco.
  4. **Achado (E-035):** o exemplo do webhook respondeu 401, porque o `.env.example` não define
     `ASAAS_WEBHOOK_TOKEN`. Com o token gerado e `docker compose up -d web`: 200, cobrança `paga`
     com `data_pagamento`, evento repetido 200. Corrigido no README (branch
     `007-verificacao-avaliacao`).
  5. Testes no clone (`poetry install` e `coverage run manage.py test`): 722 testes, OK,
     TOTAL 99%; `ruff check` e `ruff format --check` limpos.
  6. Histórico do Git (394 commits, todas as refs): o único arquivo `.env*` versionado é o
     `.env.example`; nenhum `.pem`, `.key` ou dump. Chaves `$aact_` só fictícias
     (`$aact_ficticia…`, `CHAVE_FICTICIA` de teste); URLs `postgres://` só de exemplo
     (`usuario:senha…@db.exemplo.org`, `lacrei:senha…@localhost`, `checagem:…@checagem` da CI);
     `neon.tech` só como domínio solto; nenhum token do GitHub, JWT, chave privada nem URL do
     gancho do Render. `api.asaas.com` aparece só em `specs/006-asaas-mock/` (research e tasks),
     para dizer que a produção da Asaas está fora do escopo.
  7. Produção: `/api/v1/docs/` 200 (Swagger UI 5.33.1 da jsDelivr, os 3 arquivos 200) e
     `/api/v1/schema/` 200, OpenAPI 3.0.3 com 12 rotas. Sem navegador: conferido pelo HTML.
  8. Links: 144 links relativos em 47 arquivos (`README.md` e `docs/**/*.md`, fora comentários
     HTML e blocos de código), conferidos contra os arquivos do clone e as âncoras do HTML que o
     GitHub gera (`gh api` com `application/vnd.github.html`): zero quebrados.
  9. Contagens do README (722 testes, 99%) iguais às do job `test` do run 50163012879 na `main`.
  Ficaram no computador o clone (pasta temporária da sessão) e o volume Docker
  `lacrei-avaliacao_postgres_data`, com os contêineres parados; apagar depende da pessoa
  responsável.
- **Próxima tarefa:** nenhuma na 007. Falta o merge do PR da branch `007-verificacao-avaliacao`
  (E-035) e, depois, os passos 3 e 4 de "Depois da 007-entrega" do `docs/ROADMAP.md`: acesso de
  quem avalia à produção e o e-mail até 18/12/2026, 23h59 (Brasília).
- **Estado de testes e lint:** `ruff check` e `ruff format --check` limpos; suíte inteira com
  cobertura na T018: 722 testes OK, 99%.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma (a da spec é o ADR 0040, já escrito).
- **Problemas abertos e armadilhas:**
  - **Divergências entre o research e as fontes** (valeu a fonte):
    - R2 fala em 342 commits com coautoria de agente; na `origin/main` são 337 dos 338 commits
      fora os de merge (o que falta é o `Initial commit`). O README usa 337/338 "até a spec
      006".
    - R1/T002: nem todo teste usa `APITestCase`. 31 classes usam `TestCase` ou `SimpleTestCase`
      do Django para regras isoladas; o README diz que os testes **de endpoint** usam
      `APITestCase`.
    - R4 diz "39 ADRs"; com o 0040 são 40, e o README diz 40.
  - Escolhas entre os candidatos do research: modelagem pelo E-014 (não o E-019); testes pelo
    E-032 (não o E-021, cuja causa foi o `tasks.md` e um `grep` que escondeu o código de saída).
  - Na seção LGPD, os subtítulos viraram `### O que a API faz` e `### O que ainda não faz`
    (o linter de Markdown reclamava de negrito usado como título). Isso cria âncoras novas, mas
    nenhuma é usada pelo bloco "Para quem avalia".
  - Conferência rápida de links (script no scratchpad, `python -I`): zero links quebrados nos
    textos novos. O único aviso é `adr/0001-autenticacao-jwt.md`, dentro do comentário HTML de
    exemplo do índice de `docs/DECISOES_E_ERROS.md` (não aparece no GitHub; antigo). A T018 deve
    registrar isso e decidir se vale um E-033 (não vale, a meu ver: não é link visível).
  - As âncoras com acento (por exemplo, `#e-018--consulta-podia-ser-cancelada-ou-remarcada-depois-de-começar-...`,
    `#uso-de-ia-e-refatoração`) seguem a regra do GitHub, mas só são conferidas no GitHub depois
    do push (T020).
  - Escopo do diff contra `origin/main`: só `README.md`, `AGENTS.md`, `docs/**` e
    `specs/007-entrega/**`.
- **Comandos para retomar:**
  ```bash
  git status && git log --oneline -20
  docker compose up -d db
  poetry run python manage.py test apps.pagamentos.tests.test_transversal
  grep -n "T015" specs/007-entrega/tasks.md   # só seguir para a T016 se estiver [X]
  ```
