# Handoff — spec 004-consultas

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10
- **Branch e último commit:** `004-consultas`, publicada no GitHub, base `5bc9170` da `main`
  (rebase na `origin/main` sem conflito: nenhum commit novo na `main`) ·
  `chore(handoff): 004 após tarefa T026` (este commit). PR aberto:
  [#5](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/5). **Merge é da pessoa
  responsável; nenhum agente faz o merge.**
- **Concluído nesta sessão (IDs de tasks.md):** T001–T026, todas marcadas `[X]`. O
  `/speckit-converge` (T025) não encontrou pendência e não acrescentou tarefa.
- **Em andamento (o que ficou pela metade e onde):** nada. Falta só a revisão e o merge do PR #5
  (com a CI verde); depois do merge, mudar a 004 para "concluída" no `docs/ROADMAP.md`, numa
  branch, como a regra do ROADMAP manda.
- **Próxima tarefa:** revisar o PR #5. Depois, spec 005 (`005-cicd-docs`).
- **Estado de testes e lint:** 425 testes verdes contra PostgreSQL 17 (115 novos), cobertura total
  99% (app consultas 100%); `ruff check` e `ruff format --check` limpos; quickstart 1–13
  validado com `docker compose up --build`. CI: acompanhar no PR #5.
- **Arquivos compartilhados alterados:** só os previstos no `plan.md`, cada um em commit próprio:
  `config/settings/base.py` (`"apps.consultas"` em `INSTALLED_APPS`, commit
  `build(config): instala a app consultas`) e `config/urls.py` (include de `apps.consultas.urls`,
  commit `build(config): rotas de consultas em /api/v1/`).
- **Decisões tomadas que ainda não viraram ADR:** nenhuma. As decisões do clarify e do plan viraram
  os ADRs 0020–0023.
- **Problemas abertos e armadilhas:**
  - Erros registrados: E-015 (nome de índice com mais de 30 caracteres no plano; virou
    `consulta_prof_inicio_idx`) e E-016 (migration gerada no Windows com CRLF). Melhorias novas:
    M-014 a M-017; M-002 resolvida. Desvios do `tasks.md` em `docs/DECISOES_E_ERROS.md`.
  - A conta `quickstart004` foi criada no banco local do compose para validar o quickstart (só
    no volume local; senha aleatória, não guardada no repositório).
  - Próximos números livres: ADR **0024**, erro **E-017**, melhoria **M-018**.
  - A spec 005 precisa documentar no schema OpenAPI as rotas de consultas e os motivos do 409
    (M-016, junto de M-004, M-009 e M-011).
  - No Windows: `makemigrations` grava CRLF (E-016); corpo JSON com acento via
    `--data-binary @arquivo.json` (E-013). Duas execuções de teste ao mesmo tempo colidem no
    banco de teste. Nunca `docker compose down -v`.
- **Comandos para retomar:**

  ```bash
  git switch 004-consultas && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test --noinput   # esperado: 425 testes verdes
  poetry run ruff check . && poetry run ruff format --check .
  gh pr checks 5
  ```
