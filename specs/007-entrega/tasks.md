---

description: "Lista de tarefas da spec 007-entrega"
---

# Tasks: Documentação de entrega do desafio

**Input**: documentos de design em `specs/007-entrega/` ([spec.md](spec.md), com as
Clarifications de 2026-12-14; [plan.md](plan.md); [research.md](research.md);
[data-model.md](data-model.md); [contracts/readme.md](contracts/readme.md);
[contracts/docs.md](contracts/docs.md); [quickstart.md](quickstart.md))

**Prerequisites**: `/speckit-analyze` sem achados CRITICAL (CLAUDE.md, Fluxo). Branch
`007-entrega` (não criar outra). Banco no ar (`docker compose up -d db`) para o teste transversal
e a suíte. Suíte verde ao começar (722 testes e cobertura de 99% em 2026-12-14, na `main` depois
do PR #10).

**Prazo**: entrega em **18/12/2026, 23h59 (Brasília)**. Revisão da seção de IA pela pessoa
responsável em **16/12/2026**. PR aberto até **17/12/2026**.

**Tests**: nenhum teste novo. A spec não muda código (FR-001). A validação é a suíte existente,
em especial `apps.pagamentos.tests.test_transversal` (lê todo arquivo versionado atrás de chave e
token), e as conferências do [quickstart.md](quickstart.md).

**Organization**: segue a "Ordem sugerida de implementação" do [plan.md](plan.md):

1. Obrigatórios (P1): testes (FR-011), rollback (FR-009) e decisões técnicas (FR-010), na US2.
   Depois, o rascunho de "Uso de IA e Refatoração" (FR-004 a FR-008), na US1. As duas histórias
   são P1. A US2 vem antes porque o plan.md a põe antes e porque ela não depende da pessoa
   responsável.
2. Enquanto a revisão humana acontece: ADR 0040 e M-045, depois "Ambientes" (US4), LGPD (US3) e
   `docs/ARQUITETURA.md` (US5).
3. Por último: a revisão humana incorporada (US1), o bloco "Para quem avalia", as conferências do
   quickstart, os arquivos de fechamento (FR-022) e o PR.

## Formato: `[ID] [P?] [Story] Descrição`

- **[P]**: não depende de tarefa incompleta e toca arquivos que nenhuma outra tarefa aberta toca.
  Só um agente trabalha por vez (AGENTS.md). O [P] só indica que a ordem é livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[HUMANA]**: tarefa da pessoa responsável. **O agente não a executa nem a marca.**

## Regras que valem para todas as tarefas

- **Arquivos permitidos** (FR-001, SC-005): só `README.md`, `docs/**`, `AGENTS.md` e
  `specs/007-entrega/**`. Nenhuma tarefa toca `apps/`, `config/`, testes, `pyproject.toml`,
  `poetry.lock`, `Dockerfile`, `docker*`, `.github/workflows/**` nem migrations.
- **Fechamento de cada tarefa** (a ordem importa):
  1. `poetry run ruff check .`
  2. `poetry run ruff format --check .`
  3. `poetry run python manage.py test apps.pagamentos.tests.test_transversal` (precisa do banco)
  4. Marcar a tarefa como `[X]` neste `tasks.md`.
  5. Commit `docs(<escopo>): <assunto>`, com este `tasks.md` junto. Escopos usados:
     `roadmap`, `readme`, `adr`, `decisoes`, `arquitetura`, `entrega`.
  Se um dos passos 1 a 3 falhar, a tarefa não fecha. Corrija ou desfaça.
- **Fatos com fonte** (FR-005, FR-019): todo número, E-0xx, M-0xx, ADR e PR citado é conferido
  na fonte **antes** de escrever, abrindo o arquivo. Nada é tirado só do research.md, que é um
  resumo. Uma divergência entre o research e a fonte é resolvida a favor da fonte e anotada no
  handoff.
- **Segredos** (FR-021, P3): nenhum valor de chave, token, senha, conexão de banco nem o host de
  produção da Asaas. Exemplos usam marcadores (`<token>`, `'...'`).
- **Linguagem** (FR-018, P5, P7): português do Brasil, linguagem neutra, números concretos e
  termos técnicos explicados na primeira aparição. Nada de "robusto" ou "escalável" sem
  explicação.
- **Links** (FR-020): todo link relativo novo aponta para um arquivo que já existe **no momento
  do commit**. Um link para algo que uma tarefa posterior cria entra nessa tarefa posterior.
- **README**: nenhuma seção existente é reescrita. Mudam só os acréscimos previstos em
  [contracts/readme.md](contracts/readme.md). Os títulos novos são exatos, porque as âncoras do
  bloco "Para quem avalia" dependem deles.
- **Números livres**: ADR 0040; E-033 para o primeiro erro achado durante a 007; M-045 (staging).
  Um erro novo encontrado na implementação vira E-033, E-034… em `docs/DECISOES_E_ERROS.md`, no
  commit da tarefa em que apareceu.

---

## Phase 1: Setup

**Purpose**: marcar o início da implementação, como mandam as regras de status do ROADMAP.

- [X] T001 Mudar o status da linha `007-entrega` em `docs/ROADMAP.md` de "em especificação" para
  "em implementação". Antes, confirme que nenhuma outra spec está "em implementação" (a regra do
  ROADMAP permite só uma por vez). Não mude mais nada no arquivo. Commit
  `docs(roadmap): 007 em implementação`.

---

## Phase 2: Foundational

**Purpose**: nenhuma. As fontes já foram levantadas no [research.md](research.md), e o
`AGENTS.md` já tem a frase da 007 em "Stack e versões" (R12, feita no plano). Cada história só
depende da T001.

---

## Phase 3: User Story 2 — Rollback, decisões técnicas e testes no README (Priority: P1) 🎯 MVP

**Goal**: itens obrigatórios 2, 3 e 4 do desafio legíveis sem sair do README.

**Independent Test**: ler só o README e responder, sem abrir outro arquivo, como voltar a
produção para uma versão anterior, por que o projeto usa cada escolha principal e qual comando
roda os testes de uma app.

- [X] T002 [US2] Acrescentar à seção existente "Testes, cobertura e lint" de `README.md` (FR-011,
  [contracts/readme.md](contracts/readme.md)): (a) uma frase dizendo que os testes usam
  `rest_framework.test.APITestCase` contra PostgreSQL (nunca SQLite), em
  `apps/<app>/tests/test_*.py`, um teste por comportamento; (b) o que cada endpoint cobre:
  caminho feliz, 400, 401, 404 e, quando há regra de negócio, 409 (constituição P2: confira o
  texto em `.specify/memory/constitution.md`); (c) o comando de uma app com exemplo,
  `poetry run python manage.py test apps.consultas`. Rode
  `poetry run python manage.py test apps.core` para confirmar que o formato do comando funciona.
  Mantenha a contagem de 722 testes e a cobertura de 99%, a menos que a seção atual ou a última
  CI mostre outro número. Não reescreva o resto da seção. Commit
  `docs(readme): testes com APITestCase e comando por app`.
- [X] T003 [US2] Criar a subseção `### Rollback` dentro de "Deploy e produção" em `README.md`
  (FR-009, [research.md R5](research.md#r5-resumo-do-rollback)). Leia `docs/ROLLBACK.md` inteiro
  antes de escrever. O conteúdo: (a) uma tabela com os 4 caminhos de `docs/ROLLBACK.md` (só
  código; com migration; dados; impedir que o defeito volte), com "quando usar" e "como" em uma
  linha cada; (b) os números conferidos na fonte: 2 deploys anteriores pelo painel do Render, 6 h
  de restauração no Neon, ensaio de 44 s com 104 chamadas ao health, todas 200; (c) a regra de
  migrations que torna o revert seguro, em 2 linhas (só acrescentar; remover coluna só no deploy
  seguinte; confira em "Regra para migrations" e no ROLLBACK); (d) uma linha para segredo exposto
  por engano; (e) link para [docs/ROLLBACK.md](../../docs/ROLLBACK.md). O item de rollback do fim
  de "O que esperar do plano gratuito" passa a apontar para a subseção nova, sem repetir o
  conteúdo. Nada pode contradizer `docs/ROLLBACK.md`. Commit
  `docs(readme): resumo do rollback no README`.
- [X] T004 [US2] Criar a seção `## Decisões técnicas` em `README.md`, logo antes de
  `## Documentação` (FR-010, [research.md R4](research.md#r4-seleção-das-decisões-técnicas)).
  Faça uma tabela com decisão, motivo em uma linha e link para o ADR. Entram **14 das 15 linhas**:
  0009, 0001, 0010, 0012, 0028, 0004, 0005, 0018, 0022, 0021, 0026, 0031, 0033 e 0037. A linha do
  0040 entra na T011, quando o ADR existir. A tabela cobre as 8 áreas do FR-010: stack e banco;
  autenticação; formato de erro; exclusão e cancelamento lógicos; sobreposição de consultas;
  deploy e CI; documentação da API; Asaas. Abra cada ADR em `docs/adr/`, confirme número, título
  e nome do arquivo, e tire o motivo da seção "Decisão" encurtada, sem motivo novo. Feche com um
  link para o índice completo em [docs/DECISOES_E_ERROS.md](../../docs/DECISOES_E_ERROS.md).
  Commit `docs(readme): decisões técnicas principais com links para os ADRs`.

**Checkpoint**: os itens obrigatórios 2 a 4 estão no README.

---

## Phase 4: User Story 1 — Uso de IA e Refatoração: rascunho do agente (Priority: P1)

**Goal**: rascunho da seção obrigatória 1, só com fatos de fontes registradas, entregue à pessoa
responsável para a revisão de 16/12.

**Independent Test**: ler só a seção e conferir que cada falha citada tem um identificador (E-0xx,
PR, ADR) que leva à fonte registrada. A revisão humana fecha a história na Phase 8.

- [X] T005 [US1] Escrever o **rascunho** da seção `## Uso de IA e Refatoração` em `README.md`,
  logo antes de `## Documentação` e depois de "Decisões técnicas". A LGPD entra entre as duas na
  T012. Requisitos: FR-004, FR-005 e FR-007, [contracts/readme.md](contracts/readme.md),
  [research.md R1 e R2](research.md#r1-fontes-da-seção-uso-de-ia-e-refatoração). No máximo cerca
  de 40 linhas, em 4 partes, nesta ordem:
  1. **Onde a IA foi usada**: Spec Kit 1.0.6 (especificação, clarificação, plano, tarefas,
     análise); Claude Code (implementação, revisão com `/code-review`, handoffs); Codex como
     segundo agente do revezamento definido no `AGENTS.md`, **sem sessão registrada**. Confira em
     `.specify/init-options.json`, nos 5 `handoff.md` e com
     `git log --format=%b | grep -c "Co-Authored-By"`. Atualize o número de commits se mudou
     desde o research.
  2. **Falhas que a IA gerou**: um caso por categoria do desafio, com identificador e link para
     a âncora do E-0xx em `docs/DECISOES_E_ERROS.md`: segurança (E-018, cuja origem é "código da
     004, encontrado pelo Claude Code na revisão do PR"; prefira-o ao E-010, cuja origem é
     "medido na pesquisa", e não repita o E-028, que já aparece na parte 4), modelagem
     (E-014 ou E-019), testes (E-021 ou E-032), tipagem (E-029, cuja classificação a pessoa
     responsável confirma na revisão). Antes de citar, abra cada E-0xx e confirme que o campo
     "Origem" cita um agente. Os que têm origem só no ambiente, na plataforma ou numa dependência
     (E-003, E-013, E-016, E-022) ficam fora (FR-005). Pelo menos 4 falhas concretas (SC-002).
     Uma categoria sem fonte aparece como "sem caso registrado".
  3. **Como foi refatorado**: a correção de cada caso em uma linha, tirada do campo "Correção" do
     E-0xx, e como as falhas foram achadas (`/code-review`, `/speckit-analyze`, testes,
     quickstart). Inclua também os fatos registrados em que a pessoa responsável decidiu
     diferente da IA: no PR #9, corrigir só os achados 1 e 3 e transformar 2, 4, 5 e 6 em
     melhorias (confira no handoff da 006 e em `docs/DECISOES_E_ERROS.md`); a M-039 documentada
     sem mudar código. Deixe um marcador visível
     `<!-- REVISÃO: relato da pessoa responsável sobre onde decidiu diferente da IA -->` no lugar
     do relato dela.
  4. **Dados nos prompts (LGPD)**: afirme que nenhum dado pessoal real foi exposto e que
     nenhuma chave, token ou senha exposta continua valendo, e a regra de ler segredos sem eco.
     **Não** afirme que nenhuma credencial entrou em prompt (FR-007). Não cite o E-028
     (revisão da pessoa responsável em 14/12/2026; o rascunho da T005 o citava).

  Não escreva "revisado por" no texto (R10). Nada de falha, número, episódio ou participação do
  Codex que os registros não mostrem. **Esta tarefa fecha só o rascunho**: a seção conta como
  concluída na T016, depois da revisão humana (FR-006, R10, data-model "Estados da seção").
  Commit
  `docs(readme): rascunho da seção Uso de IA e Refatoração`.
- [X] T006 [US1] Na seção "Uso de IA" de `docs/DECISOES_E_ERROS.md`, trocar o comentário vazio
  `<!-- o que cada agente fez, onde o humano corrigiu ou decidiu diferente -->` por uma frase com
  link para a seção "Uso de IA e Refatoração" do README, sem duplicar o texto (FR-008). Depende da
  T005. Commit `docs(decisoes): seção Uso de IA aponta para o README`.
- [X] T007 [US1] Criar `specs/007-entrega/handoff.md` no modelo do `AGENTS.md`. Registre que o
  rascunho da seção de IA (commit da T005) está **em revisão** pela pessoa responsável, com a
  revisão prevista para 16/12/2026. Liste o que ela deve conferir: os fatos de cada E-0xx citado,
  a classificação do E-029 como tipagem, o relato de onde decidiu diferente da IA no lugar do
  marcador `<!-- REVISÃO ... -->`, e se usou o Codex fora do repositório. Commit
  `docs(entrega): handoff com o rascunho de IA em revisão`.

**Checkpoint**: rascunho entregue. As Phases 5 a 7 seguem sem esperar a revisão.

---

## Phase 5: User Story 4 — Ambientes, ADR 0040 e M-045 (Priority: P2)

**Goal**: deixar claro que só existe produção, o que já está pronto para um staging e o que
faltaria, com a decisão registrada.

**Independent Test**: ler só a seção "Ambientes" e listar os passos que faltariam para ter um
staging, sem consultar outro arquivo.

- [X] T008 [P] [US4] Criar `docs/adr/0040-producao-unica-sem-staging-com-staging-documentado.md`
  no modelo de `docs/adr/0000-modelo.md`, em uma página
  ([research.md R11](research.md#r11-adr-0040-e-m-045),
  [contracts/docs.md](contracts/docs.md)). Seções:
  - **Contexto**: o desafio aceita "como seria"; prazo de 18/12/2026; `main` congelada durante a
    avaliação.
  - **Opções consideradas**: staging no Render e no Neon agora; só documentar; preview por PR.
  - **Decisão**: só documentar.
  - **Do que abrimos mão** (preenchida): versão conferida num ambiente igual antes de ir ao ar.
    Hoje quem protege é a CI, o health no deploy e o rollback ensaiado em 44 s.
  - **Quando revisitar**: se o projeto continuar depois da avaliação, ou no primeiro defeito que
    só aparece em produção.

  Confira em `config/settings/production.py` que `APP_ENV=staging` é aceito. Não cite limite de
  plano gratuito que não foi conferido (R7). Commit
  `docs(adr): ADR 0040 produção única com staging documentado`.
- [X] T009 [US4] Em `docs/DECISOES_E_ERROS.md`: (a) a linha do ADR 0040 no índice de ADRs, no
  formato das linhas vizinhas; (b) a melhoria **M-045** "Staging de verdade", no formato da
  tabela de melhorias (como a M-044), com os 5 passos do
  [research.md R7](research.md#r7-ambientes-e-o-staging-que-não-existe) resumidos, custo estimado
  de 1 a 2 dias, o motivo de ficar para depois (prazo de 18/12/2026 e congelamento da `main`),
  esforço M, prioridade Média e link para o ADR 0040 (FR-013, FR-022). Depende da T008 e da T006
  (mesmo arquivo). Commit `docs(decisoes): ADR 0040 no índice e melhoria M-045`.
- [X] T010 [US4] Criar a seção `## Ambientes` em `README.md`, logo depois de "Deploy e produção"
  e de suas subseções (FR-012, [contracts/readme.md](contracts/readme.md)). Até cerca de 20
  linhas:
  - o que existe hoje: local (Docker Compose, `APP_ENV=development`) e produção (Render Free e
    Neon Free, `APP_ENV=production`), com a frase explícita "não há staging no ar";
  - o que já está pronto: as settings de produção aceitam `APP_ENV=staging`;
  - os 5 passos que faltariam (R7), em lista curta;
  - links para o ADR 0040 e para a M-045.

  Depende da T008 e da T009. Commit `docs(readme): seção Ambientes`.
- [X] T011 [US4] Acrescentar a 15ª linha à tabela "Decisões técnicas" de `README.md`: ADR 0040,
  na área "Deploy, CI e ambientes", logo depois do 0026, com o motivo tirado da "Decisão" do ADR
  (FR-010, R4). Depende da T004 e da T008. Commit `docs(readme): ADR 0040 em Decisões técnicas`.

**Checkpoint**: item 5 do escopo pronto.

---

## Phase 6: User Story 3 — LGPD e dados pessoais (Priority: P2)

**Goal**: o que a API faz e o que ainda não faz pela LGPD, num só lugar e com franqueza.

**Independent Test**: ler só a seção e conferir cada afirmação contra o ADR, a constituição ou a
melhoria citada.

- [X] T012 [US3] Criar a seção `## LGPD e dados pessoais` em `README.md`, entre "Decisões
  técnicas" e "Uso de IA e Refatoração" (FR-014, FR-015, R3,
  [research.md R6](research.md#r6-lgpd-o-que-é-feito-e-o-que-não-é)). Até cerca de 20 linhas, em
  duas listas.
  - **"O que a API faz"**: nome social como identificação, sem nome civil (constituição P5,
    ADR 0016); consulta guarda só o nome social da pessoa atendida (ADR 0020); CPF/CNPJ só em
    trânsito, nunca guardado nem em log (ADR 0037); logs em JSON sem senha, token, corpo nem dado
    pessoal (ADR 0014); exclusão e cancelamento lógicos (ADRs 0018 e 0022); segredos só em
    variável de ambiente, com o teste que varre o repositório (spec 006); dados fictícios nos
    testes e exemplos.
  - **"O que ainda não faz"**: sem política de retenção dos cadastros inativos e das consultas
    antigas (M-012, M-015); a exclusão lógica mantém os dados; sem rota para a pessoa titular
    pedir acesso ou exclusão; sem registro de consentimento; o backup do Neon segue os 6 h da
    restauração.

  Abra cada ADR e cada M-0xx antes de citar, e confirme número e conteúdo. A seção **não**
  afirma conformidade com a LGPD. Cada item leva link para a fonte. Commit
  `docs(readme): seção LGPD e dados pessoais`.

**Checkpoint**: item 6 do escopo pronto.

---

## Phase 7: User Story 5 — Arquitetura (Priority: P3)

**Goal**: entender as apps, o caminho de uma requisição e o fluxo da cobrança sem ler o código.

**Independent Test**: ler só `docs/ARQUITETURA.md` e descrever, sem abrir o código, por onde
passa uma requisição autenticada até a resposta de erro no envelope padrão.

- [X] T013 [P] [US5] Criar `docs/ARQUITETURA.md`, com até cerca de 150 linhas (FR-016,
  [contracts/docs.md](contracts/docs.md),
  [research.md R8](research.md#r8-conteúdo-de-docsarquiteturamd)). Antes de escrever, abra
  `config/settings/base.py` e confira a ordem de `MIDDLEWARE` e o bloco `REST_FRAMEWORK`
  (autenticação, permissão, `EXCEPTION_HANDLER`, limites, schema). Seções:
  1. **Visão geral**: 3 a 5 linhas.
  2. **Apps e responsabilidades**: tabela com `core`, `profissionais`, `consultas` e
     `pagamentos`, coerente com a seção "Estrutura" do `AGENTS.md`. Inclua a regra de
     dependência: as regras de negócio ficam em `services.py`, e `profissionais` chama
     `consultas` para a exclusão.
  3. **Caminho de uma requisição**: diagrama Mermaid ou em texto com os middlewares na ordem
     real, a autenticação JWT, o limite de requisições, o serializer, o serviço, o ORM e o
     envelope de erro do `api_exception_handler`, com o `X-Request-ID` e o log de acesso.
  4. **Fluxo da cobrança**: diagrama de sequência com o pedido, a trava na consulta, a porta
     (mock ou sandbox, prazo de 10 s), a gravação e a resposta; depois o webhook com
     `asaas-access-token`, a máquina de estados e o 200. Link para `docs/ASAAS.md`.
  5. **Onde ler mais**: ADRs principais, `docs/ROLLBACK.md`, `docs/ASAAS.md`.

  Proibidos: o host de produção da Asaas, valores de token ou chave, dado pessoal. Commit
  `docs(arquitetura): docs/ARQUITETURA.md com apps, requisição e cobrança`.
- [X] T014 [US5] Na seção existente "Documentação" de `README.md`, acrescentar o link para
  [docs/ARQUITETURA.md](../../docs/ARQUITETURA.md) e `specs/007-entrega/` na lista de specs
  (FR-017, [contracts/readme.md](contracts/readme.md)). A frase de "O que esta versão entrega"
  não muda. Depende da T013. Commit `docs(readme): link para a arquitetura e para a spec 007`.

**Checkpoint**: os 7 itens do escopo estão escritos. Falta a revisão humana da seção de IA.

---

## Phase 8: User Story 1 — Revisão da pessoa responsável (Priority: P1)

**Goal**: a seção de IA passa de "em revisão" a "revisada" (FR-006,
[data-model.md](data-model.md#estados-da-seção-uso-de-ia-e-refatoração)).

- [X] T015 [HUMANA] [US1] **Tarefa da pessoa responsável, prevista para 16/12/2026. O agente não
  a executa nem a marca.** A pessoa revisa a seção "Uso de IA e Refatoração" do `README.md`:
  confere os fatos de cada E-0xx citado, confirma ou troca a classificação do E-029 como tipagem,
  escreve onde decidiu diferente da IA no lugar do marcador `<!-- REVISÃO ... -->`, e diz se usou
  o Codex fora do repositório. Ela pode editar o README direto ou deixar notas para a T016. Ela
  mesma marca esta tarefa.
  **Feita em 14/12/2026**: a pessoa responsável respondeu os 4 pontos ao agente (Claude Code)
  e mandou aprovar; o agente aplicou as respostas e marcou a tarefa por pedido dela (registro no
  `handoff.md`).
- [X] T016 [US1] Só depois de a T015 estar marcada pela pessoa responsável: incorporar as notas da
  revisão em `README.md`, se ela não editou direto; confirmar que o marcador `<!-- REVISÃO ... -->`
  saiu e que a seção continua em cerca de 40 linhas, com as 4 partes; registrar em
  `specs/007-entrega/handoff.md` a data da revisão e o que mudou (R10). Se a T015 não estiver
  marcada, esta tarefa não começa e o PR não é aberto como pronto (caso-limite da spec). Commit
  `docs(readme): seção Uso de IA revisada pela pessoa responsável`.

**Checkpoint**: a US1 está completa (rascunho, revisão e registro).

---

## Phase 9: Polish e fechamento

**Purpose**: o bloco de navegação, as conferências e os arquivos de fechamento (FR-022).

- [X] T017 Criar o bloco `## Para quem avalia` em `README.md`, logo depois da tabela de endereços
  do topo, com 5 a 8 linhas ([contracts/readme.md](contracts/readme.md), SC-001). Uma linha por
  item, com link-âncora: Uso de IA e Refatoração; Rollback; Decisões técnicas; Testes, cobertura
  e lint; Ambientes; LGPD e dados pessoais; `docs/ARQUITETURA.md`. Escreva as âncoras como o
  GitHub as gera: minúsculas, espaços viram `-`, acentos ficam, e vírgulas, crases e pontos
  somem. Depende de todas as seções escritas. Commit `docs(readme): bloco Para quem avalia`.
- [X] T018 Rodar as conferências 1 a 7 do [quickstart.md](quickstart.md):
  1. escopo do diff contra `origin/main`;
  2. links relativos, com um script no scratchpad, fora do repositório, rodado com `python -I`;
  3. segredos: `test_transversal` e o `grep` dos acréscimos;
  4. `ruff` e a suíte inteira com cobertura, que precisa dar 722 testes e 99%;
  5. conteúdo item por item;
  6. leitura cronometrada como quem avalia, em até 5 minutos;
  7. cada número e identificador conferido na fonte.

  Corrija cada divergência no arquivo dela. Um erro novo vira E-033 em
  `docs/DECISOES_E_ERROS.md`. Registre o resultado de cada conferência no `handoff.md`. As âncoras
  do bloco "Para quem avalia" ficam pendentes, para conferir no GitHub depois do push (T020).
  Commit `docs(entrega): conferências do quickstart`.
- [X] T019 Fechamento da documentação (FR-022, CLAUDE.md "Ao terminar uma spec"):
  - confirmar que `README.md` tem todas as seções do contrato;
  - confirmar que `docs/DECISOES_E_ERROS.md` tem o índice com o 0040, a M-045, a seção "Uso de IA"
    apontando para o README e o E-033 em diante, se houver;
  - confirmar que o `AGENTS.md` cita a 007 em "Stack e versões" e o `docs/ARQUITETURA.md` em
    "Estrutura" (já feito no plano, R12; só corrija se algo mudou);
  - atualizar o `specs/007-entrega/handoff.md` para o estado final.

  Depois desta tarefa roda o `/speckit-converge` (CLAUDE.md), que confere o código contra a spec
  e o plano. Achados dele viram tarefas novas no fim deste arquivo. Commit
  `docs(entrega): fechamento da documentação da 007`.
- [ ] T020 Com a T016 marcada e o `/speckit-converge` sem pendência, e **com confirmação da
  pessoa responsável antes do push**:
  1. rebase na `main`, se ela andou;
  2. `docs/ROADMAP.md` com a 007 "em revisão" e o link do PR, em commit
     `docs(roadmap): 007 em revisão`;
  3. push e PR para a `main` **até 17/12/2026**. A descrição traz o que mudou, como testar (os
     comandos do quickstart; não há rota nova para testar com curl), o checklist da Definição de
     Pronto e a linha "Seção 'Uso de IA e Refatoração' revisada pela pessoa responsável em
     DD/MM/AAAA", com a data da revisão (R10);
  4. conferir no GitHub, na branch do PR, cada âncora do bloco "Para quem avalia" e a CI verde
     com 722 testes;
  5. no último commit antes do merge, `docs/ROADMAP.md` com a 007 "concluída", em commit
     `docs(roadmap): 007 concluída`.

  O merge é da pessoa responsável.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (T001)**: primeira tarefa do `/speckit-implement`, sem dependência.
- **Phase 2**: vazia.
- **Phases 3 a 7**: dependem só da T001. Seguem a ordem do plan.md: US2 → US1 (rascunho) → US4 →
  US3 → US5.
- **Phase 8**: a T015 é humana e depende da T005 e da T007. A T016 depende da T015 marcada pela
  pessoa responsável.
- **Phase 9**: a T017 depende de todas as seções do README (T002 a T005, T010 a T012, T014). A
  T018 depende da T017 e da T016. A T019 depende da T018. A T020 depende da T019, do
  `/speckit-converge` e da confirmação da pessoa responsável.

### Dependências entre tarefas

| Tarefa | Depende de | Motivo |
| --- | --- | --- |
| T006 | T005 | link para a seção do README |
| T009 | T006, T008 | mesmo arquivo da T006; linha do índice aponta para o ADR |
| T010 | T008, T009 | links para o ADR 0040 e a M-045 |
| T011 | T004, T008 | tabela existente; link para o ADR |
| T012 | T004, T005 | fica entre as duas seções |
| T014 | T013 | link para o arquivo novo |
| T016 | T015 (humana) | FR-006 |
| T017 | todas as seções | âncoras finais |

### Linha do tempo até o prazo

| Data | Tarefas |
| --- | --- |
| 14 e 15/12 | T001 a T007 (obrigatórios e rascunho de IA entregue) |
| 15 e 16/12 | T008 a T014, enquanto a pessoa responsável revisa |
| 16/12 | T015 (humana) e T016 |
| 16 e 17/12 | T017 a T019, `/speckit-converge`, T020 com o PR até 17/12 |
| 18/12, 23h59 | prazo da entrega |

### Parallel Opportunities

Só um agente implementa por vez (AGENTS.md). O [P] indica tarefas cuja ordem é livre, porque não
tocam `README.md` nem `docs/DECISOES_E_ERROS.md`:

- T008 (`docs/adr/0040-...md`) e T013 (`docs/ARQUITETURA.md`) podem ser feitas a qualquer
  momento depois da T001.
- Todas as outras tocam `README.md` ou `docs/DECISOES_E_ERROS.md` e seguem a ordem dos IDs.
- A revisão humana (T015) acontece em paralelo com as Phases 5 a 7.

---

## Parallel Example: arquivos novos em `docs/`

```text
Tarefa: "T008 Criar docs/adr/0040-producao-unica-sem-staging-com-staging-documentado.md"
Tarefa: "T013 Criar docs/ARQUITETURA.md"
```

---

## Implementation Strategy

### MVP (até a Phase 4)

T001 a T007: os 4 itens obrigatórios do desafio estão no README, com a seção de IA em rascunho
entregue para revisão. Se o tempo apertar, este é o mínimo, junto com a T015, a T016, a T018, a
T019 e a T020. Os opcionais (Phases 5 a 7) podem sair do PR. Nesse caso, o README não cita o ADR
0040 nem a M-045, e a T017 lista só o que existe.

### Entrega incremental

1. T001 → US2 (T002 a T004) → US1 rascunho (T005 a T007).
2. US4 (T008 a T011) → US3 (T012) → US5 (T013, T014), enquanto a revisão acontece.
3. US1 revisão (T015, T016) → T017 a T020.

---

## Rastreabilidade

| Requisito | Tarefas |
| --- | --- |
| FR-001, SC-005 | todas (regra de arquivos permitidos); conferência na T018 |
| FR-002 | escopo das tarefas (itens 1 a 7; nada de página estática) |
| FR-003 | T001, T020 (status do ROADMAP) |
| FR-004, FR-005, SC-002 | T005, T016 |
| FR-006, SC-007 | T007, T015, T016, T020 |
| FR-007 | T005 (parte 4) |
| FR-008 | T006 |
| FR-009 | T003 |
| FR-010, SC-004 | T004, T011 |
| FR-011 | T002 |
| FR-012 | T010 |
| FR-013 | T008, T009, T010 |
| FR-014, FR-015 | T012 |
| FR-016 | T013 |
| FR-017 | T014 |
| FR-018 | todas (regra de linguagem) |
| FR-019, SC-008 | todas (regra de fatos); conferência na T018 e no `/speckit-converge` |
| FR-020, SC-003 | todas (regra de links); conferência na T018 e na T020 |
| FR-021 | fechamento de toda tarefa (`test_transversal`); conferência na T018 |
| FR-022 | T008, T009, T019 |
| SC-001 | T017, T018 (conferência 6) |
| SC-006 | T018, T020 (CI) |

## Notes

- A tarefa humana (T015) fica sem marca até a pessoa responsável marcá-la. Um agente que retomar
  o trabalho (Claude Code ou Codex) confere o `handoff.md` antes de seguir para a T016.
- A seção "Uso de IA e Refatoração" só conta como concluída na T016. Marcar a T005 fecha apenas
  o rascunho (FR-006, R10).
- Prazo da revisão: prevista para 16/12/2026; o limite é **17/12/2026 de manhã**. Se passar
  disso, a T020 abre o PR como **rascunho** (draft) em 17/12, com a seção de IA marcada como
  pendente de revisão na descrição, e o PR só passa a pronto depois da T016, antes de
  18/12/2026, 23h59.
- Ao encerrar uma sessão no meio da 007: commit `chore(handoff): 007 após tarefa <ID>`, com o
  `handoff.md` atualizado (AGENTS.md).
- Commits ainda não enviados à origin: os 3 da especificação (`fd5ceef`, `9329b0a`, `3fa2c43`)
  mais os da implementação. O push acontece na T020, com confirmação.

---

## Phase 10: Convergence

- [X] T021 Corrigir em `docs/ARQUITETURA.md` ("Caminho de uma requisição") a contagem das rotas sem token: o texto diz "Quatro rotas" e lista seis (obtenção e renovação do token, health, schema, Swagger UI e webhook da Asaas, conferidas em `apps/core/urls.py`, `config/urls.py` e `apps/pagamentos/urls.py`); registrar o erro como E-033 em `docs/DECISOES_E_ERROS.md` per FR-019, SC-008 (partial)
