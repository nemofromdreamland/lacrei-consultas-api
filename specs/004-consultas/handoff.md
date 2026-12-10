# Handoff — spec 004-consultas

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10
- **Branch e último commit:** `004-consultas`, publicada no GitHub, base `5bc9170` da `main`
  (nenhum commit novo na `main` desde a abertura do PR) ·
  `chore(handoff): 004 após melhorias e segunda revisão do PR #5` (este commit). PR aberto:
  [#5](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/5). **Merge é da pessoa
  responsável** (ou de uma sessão que ela abrir só para isso).
- **Concluído nesta sessão (IDs de tasks.md):** T027–T033 (fase 11, "Revisão do PR #5",
  acrescentada ao `tasks.md` depois do T026), em duas rodadas de `/code-review high`:
  - 1ª rodada, 6 achados: E-017 e E-018 corrigidos; M-018 a M-021 registradas e, depois, aplicadas
    a pedido da pessoa responsável;
  - 2ª rodada, 5 achados: E-019 e E-020 corrigidos; `tasks.md` e este handoff atualizados; a
    mudança na lista de profissionais (M-019/M-020) foi mantida porque foi pedida.
  - Commits: `766c636` (E-017), `4cc295f` (E-018), `a8b8ec2` (M-018 a M-021 registradas),
    `3743def` (ROADMAP "concluída"), `eb0419c` (handoff da 1ª rodada), `e937161` (M-018,
    ADR 0024), `a556bd7` (M-019 e M-020, ADR 0025), `24435e4` (M-021), `84a2554` (E-019),
    `ede7277` (E-020), `6f8712c` (T027–T033 no `tasks.md`), `c8576f4` (ramo morto removido em
    `apps/profissionais/filtros.py`) e este handoff.
- **Em andamento (o que ficou pela metade e onde):** nada. Falta só o merge do PR #5.
- **Próxima tarefa:** merge do PR #5 (CI verde); depois, spec 005 (`005-cicd-docs`), numa branch
  nova a partir da `main` atualizada.
- **Estado de testes e lint:** 437 testes verdes contra PostgreSQL 17 (127 novos na spec; 12 da
  revisão), cobertura total 99% (código alterado na revisão: 100%); `ruff check` e
  `ruff format --check` limpos; arquivos em LF. Quickstart 1–13 revalidado com
  `docker compose up --build -d web`, mais as checagens da revisão (E-017 a E-020, M-018 a
  M-020). CI: conferir com `gh pr checks 5`.
- **Arquivos compartilhados alterados:** nenhum na revisão. Na spec, só `config/settings/base.py`
  e `config/urls.py`, previstos no `plan.md`, cada um em commit próprio. A revisão criou
  `apps/core/parametros.py` (não é arquivo compartilhado pela lista do AGENTS.md; o `plan.md`
  dizia "nada muda em `apps/core/`", e a mudança foi pedida pela pessoa responsável).
- **Decisões tomadas que ainda não viraram ADR:** nenhuma. ADR 0024 (janela conferida quando o
  início ou a pessoa profissional muda) e ADR 0025 (parâmetro de lista repetido → 400, só com
  espaços → ignorado) estão no índice.
- **Problemas abertos e armadilhas:**
  - A lista de profissionais (spec 003) mudou: `?uf=SP&uf=RJ` responde 400 e `?profissao=%20` é
    ignorado. O contrato da 003 tem uma nota sobre isso.
  - A mensagem do 409 na exclusão de profissional mudou (E-020), mas começa igual: "Há consulta
    agendada com esta pessoa profissional...".
  - O helper `_travar_profissional_ativo` citado no T007 virou `_travar_profissional` +
    `_exigir_profissional` (E-018).
  - Contas criadas só no volume local do compose para o quickstart: `quickstart004` e
    `revisao004` (senhas aleatórias, não guardadas).
  - Próximos números livres: ADR **0026**, erro **E-021**, melhoria **M-022**.
  - A spec 005 precisa documentar no schema OpenAPI as rotas de consultas, os motivos do 409 e o
    400 de parâmetro repetido (M-016, junto de M-004, M-009 e M-011).
  - No Windows: `makemigrations` grava CRLF (E-016); corpo JSON com acento via
    `--data-binary @arquivo.json` (E-013). Para contar `\r` no Git Bash, use
    `grep -c "$(printf '\r')" <arquivo>` (esperado 0). Duas execuções de teste ao mesmo tempo
    colidem no banco de teste. Nunca `docker compose down -v`.
- **Comandos para retomar:**

  ```bash
  git switch 004-consultas && git status && git log --oneline -15
  docker compose up -d db
  poetry run python manage.py test --noinput   # esperado: 437 testes verdes
  poetry run ruff check . && poetry run ruff format --check .
  gh pr checks 5
  ```
