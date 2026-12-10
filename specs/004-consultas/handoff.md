# Handoff — spec 004-consultas

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10
- **Branch e último commit:** `004-consultas`, só local (ainda não publicada no GitHub), criada
  da `main` em `5bc9170` (merge do PR #4) · `chore(handoff): 004 após analyze, antes da tarefa
  T001` (este commit).
- **Concluído nesta sessão (IDs de tasks.md):** nenhuma tarefa de código. Fluxo do Spec Kit até o
  analyze: ROADMAP "em especificação" (`f0a2e1a`), specify (`8e7e1e1`), clarify com 5 decisões
  (`7088e7f`), plan com research, data model, contratos e quickstart (`b5fd688`, inclui a linha
  da 004 no AGENTS.md), tasks com T001–T026 (`1223962`) e correções do analyze (`6b3986e`).
- **Resultado do analyze:** 0 CRITICAL, 0 HIGH, 1 MEDIUM e 6 LOW, todos corrigidos em `6b3986e`.
  Cobertura de 26/26 requisitos (FR-001–FR-019, SC-001–SC-007). O implement pode começar.
- **Em andamento (o que ficou pela metade e onde):** nada.
- **Próxima tarefa:** T001 (ROADMAP "em implementação"), depois T002 em diante, uma por vez.
- **Estado de testes e lint:** `main` com 310 testes verdes contra PostgreSQL 17 (rodado em
  2026-12-10, antes de criar a branch). Nenhum código mudou desde então.
- **Arquivos compartilhados alterados:** nenhum ainda. Previstos no plan.md, cada um em commit
  próprio: `config/settings/base.py` (T003) e `config/urls.py` (T008).
- **Decisões tomadas que ainda não viraram ADR** (viram ADRs 0020–0023 em T021–T022):
  - clarify: M-002 entra (duração 15–240 min, padrão 50, sobreposição → 409, encostadas
    aceitas); da pessoa atendida só o nome social; cancelamento lógico pelo `DELETE`, consulta
    alterável só antes do início; busca por profissional como filtro `?profissional=<id>` da
    lista (inexistente → lista vazia, inativo mostra histórico); início de `agora + 1 min` a
    `agora + 365 dias`;
  - plan: trava `select_for_update` na linha da pessoa profissional para sobreposição e para a
    corrida agendamento × exclusão (sem `btree_gist`); `fim` guardado pelo serviço; filtro
    `situacao` (não `status`); motivos do 409 em `details`, mensagem geral do 409 da 003
    mantida.
- **Problemas abertos e armadilhas:**
  - Numeração: ADRs a partir de **0020**; erros a partir de **E-015** (o E-014 foi usado na
    revisão do PR #4); melhorias a partir de **M-014**.
  - Leia a seção "Armadilhas conhecidas" do `tasks.md` (11 itens) antes de T004; as mais caras:
    parâmetro vazio na query string dá 400 em `UUIDField`/`DateField` (descartar antes do
    serializer), `select_for_update` com `select_related` trava as duas tabelas, ordem das
    travas, `PUT` sem duração não aplica o padrão.
  - `excluir_profissional` (`apps/profissionais/services.py`) muda em T016; os testes da 003
    precisam continuar verdes sem mudança.
  - No Windows, corpo JSON com acento via `--data-binary @arquivo.json` (E-013). Arquivos com
    LF (`grep -cU $'\r'`). Duas execuções de teste ao mesmo tempo colidem no banco de teste.
    Nunca `docker compose down -v`.
- **Comandos para retomar:**

  ```bash
  git switch 004-consultas && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test --noinput   # esperado: 310 testes verdes até T004
  poetry run ruff check . && poetry run ruff format --check .
  ```
