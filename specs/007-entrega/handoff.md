# Handoff · 007-entrega

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-14
- **Branch e último commit:** `007-entrega` · `219fca6` docs(readme): link para a arquitetura e
  para a spec 007 (antes do commit deste handoff). Nada enviado à origin: os 5 commits da
  especificação e os 14 da implementação esperam o push da T020, com confirmação.
- **Concluído nesta sessão (IDs de tasks.md):** T001 a T014; T015 marcada por pedido da pessoa
  responsável, com as respostas dela (abaixo).
  - T001 `875dc93` ROADMAP "em implementação"; T002 `063a178` testes; T003 `f115697` rollback;
    T004 `504aa49` decisões técnicas; T005 `984bfc6` rascunho de IA; T006 `a136a1a` DECISOES →
    README; T007 `9f4846a` handoff; T008 `53d1f76` ADR 0040; T009 `1cee29c` índice e M-045;
    T010 `af4fc9d` Ambientes; T011 `213eb4b` 0040 em Decisões técnicas; T012 `0119496` LGPD;
    T013 `44abfef` `docs/ARQUITETURA.md`; T014 `219fca6` links na seção Documentação.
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
- **Próxima tarefa:** T017 (bloco "Para quem avalia"), depois T018 a T020. A linha do PR fica
  "Seção 'Uso de IA e Refatoração' revisada pela pessoa responsável em 14/12/2026".
- **Estado de testes e lint:** `ruff check` e `ruff format --check` limpos;
  `apps.pagamentos.tests.test_transversal` OK (7 testes) no fechamento de cada tarefa;
  `apps.core` OK (264 testes) na T002. A suíte inteira com cobertura fica para a T018.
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
