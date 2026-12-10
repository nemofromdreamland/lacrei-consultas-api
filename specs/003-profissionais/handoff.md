# Handoff — spec 003-profissionais

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-09; revisão do PR em 2026-12-10
- **Branch e último commit:** `003-profissionais`, publicada no GitHub ·
  `chore(handoff): 003 após revisão do PR #4` (este commit). PR #4 para `main`:
  <https://github.com/nemofromdreamland/lacrei-consultas-api/pull/4> (não fazer merge sem a pessoa
  responsável).
- **Concluído nesta sessão (IDs de tasks.md):** correções do analyze (C1, C2, I1, I2, U1, G2) e
  T001–T025, todas `[X]`. `/speckit-converge` (T024) sem pendências: nenhuma fase de Convergence.
  Revisão do PR #4 (`/code-review high`, 2026-12-10): 1 achado important corrigido (E-014,
  `fix(profissionais): atualização não reativa cadastro excluído`) e 4 nits registrados como
  comentário no PR.
- **Em andamento (o que ficou pela metade e onde):** nada no código. Falta só a revisão e o
  merge do PR #4 pela pessoa responsável; depois, ROADMAP "concluída" no último commit da branch
  (regra do `docs/ROADMAP.md`).
- **Próxima tarefa:** acompanhar o PR #4 (CI e revisão). Depois do merge, spec 004-consultas.
- **Estado de testes e lint:** 310 testes verdes contra PostgreSQL 17, cobertura total de 99%;
  `ruff check` e `ruff format --check` limpos; quickstart 1–11 validado com
  `docker compose up --build` (T023).
- **Arquivos compartilhados alterados:** `config/settings/base.py` (T003, `0082c72`) e
  `config/urls.py` (T010, `0aca1d0`), cada um em commit próprio, como o plan.md previa.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma. ADRs 0016–0019 escritos; desvios do
  `tasks.md` em `docs/DECISOES_E_ERROS.md` ("Desvios do `tasks.md` na spec 003"); erro E-013;
  melhorias M-010 a M-013.
- **Problemas abertos e armadilhas:**
  - Para a 004: `excluir_profissional` (`apps/profissionais/services.py`) é o ponto único onde
    entra a recusa com 409 por consulta futura (FR-013, ADR 0018); consulta nova não pode apontar
    para cadastro inativo. Reutilizar `ConflictError` e `PaginacaoPadrao` de `apps/core`.
  - Para a 005: confirmar a collation ICU `pt-BR-x-icu` no Neon (M-010) e o schema OpenAPI das
    rotas de profissionais (M-011).
  - `FiltroProfissionais` só age na ação `list` (o `get_object` do DRF também passa pelos
    filtros); o mesmo cuidado vale para filtros da 004.
  - No Windows, o `curl` do Git Bash não envia acentos de `-d` em UTF-8 (E-013): use
    `--data-binary @arquivo.json`. A grep do Git Bash precisa de `-U` para enxergar `\r`.
  - Duas execuções de testes ao mesmo tempo colidem no banco de teste. Nunca
    `docker compose down -v`. Arquivos com LF.
- **Comandos para retomar:**

  ```bash
  git switch 003-profissionais && git pull && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test --noinput   # esperado: 310 testes verdes
  poetry run ruff check . && poetry run ruff format --check .
  gh pr checks 4
  ```
