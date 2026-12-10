# Handoff — spec 004-consultas

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10
- **Branch e último commit:** `004-consultas`, publicada no GitHub, base `5bc9170` da `main`
  (nenhum commit novo na `main` desde a abertura do PR) ·
  `chore(handoff): 004 após revisão do PR #5` (este commit). PR aberto:
  [#5](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/5). **Merge é da pessoa
  responsável; nenhum agente faz o merge.**
- **Concluído nesta sessão (IDs de tasks.md):** nenhuma tarefa nova (T001–T026 já estavam
  `[X]`). Revisão do PR #5 com `/code-review high` (sem comentário de revisão no GitHub antes
  dela): 6 achados, 2 corrigidos e 4 virados melhoria. Commits novos:
  - `766c636 fix(consultas): inicio_ate na maior data não responde 500` (E-017);
  - `4cc295f fix(consultas): relógio lido depois das travas` (E-018);
  - `a8b8ec2 docs(decisoes): melhorias M-018 a M-021 da revisão do PR #5`;
  - `3743def docs(roadmap): spec 004 concluída` (regra do ROADMAP: último commit antes do merge);
  - este handoff.
- **Em andamento (o que ficou pela metade e onde):** nada. Falta só o merge do PR #5, feito
  pela pessoa responsável.
- **Próxima tarefa:** depois do merge, spec 005 (`005-cicd-docs`), numa branch nova a partir da
  `main` atualizada.
- **Estado de testes e lint:** 429 testes verdes contra PostgreSQL 17 (119 novos na spec; 4 da
  revisão), cobertura total 99% (código da app consultas 100%; as 2 linhas não cobertas são o
  `except` do helper de threads em `test_concorrencia.py`); `ruff check` e `ruff format --check`
  limpos; arquivos em LF. Quickstart 1–13 revalidado com `docker compose up --build -d web`,
  mais `?inicio_ate=9999-12-31` → 200. CI dos commits da revisão (`a8b8ec2`): `lint`, `test` e
  `build` verdes nos runs 48580421157 (pull request) e 48580398154 (push); conferir os runs do
  último push com `gh pr checks 5`.
- **Arquivos compartilhados alterados:** nenhum na revisão. Na spec, só os previstos no
  `plan.md`: `config/settings/base.py` e `config/urls.py`, cada um em commit próprio.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma. A correção do E-018 (relógio lido
  depois das travas) não muda a ordem das travas do ADR 0021 nem a ordem dos erros do contrato;
  está descrita no próprio E-018.
- **Problemas abertos e armadilhas:**
  - Revisão: E-017 (`inicio_ate=9999-12-31` dava 500 por `OverflowError`) e E-018 (relógio lido
    antes de esperar a trava). Melhorias M-018 (`PUT` com o mesmo `inicio` confere a janela),
    M-019 (parâmetro de lista repetido usa o último valor), M-020 (parâmetro só com espaços dá
    400) e M-021 (AGENTS.md × `AGORA` fixo dos testes de serviço, decisão do R3), cada uma com o
    motivo em `docs/DECISOES_E_ERROS.md`.
  - O helper `_travar_profissional_ativo` citado no `tasks.md` (T007) virou
    `_travar_profissional` + `_exigir_profissional` (E-018).
  - Contas criadas só no volume local do compose para validar o quickstart: `quickstart004` e
    `revisao004` (senhas aleatórias, não guardadas em lugar nenhum).
  - Próximos números livres: ADR **0024**, erro **E-019**, melhoria **M-022**.
  - A spec 005 precisa documentar no schema OpenAPI as rotas de consultas e os motivos do 409
    (M-016, junto de M-004, M-009 e M-011).
  - No Windows: `makemigrations` grava CRLF (E-016); corpo JSON com acento via
    `--data-binary @arquivo.json` (E-013). Para contar `\r` no Git Bash, use
    `grep -c "$(printf '\r')" <arquivo>` (esperado 0). Duas execuções de teste ao mesmo tempo
    colidem no banco de teste. Nunca `docker compose down -v`.
- **Comandos para retomar:**

  ```bash
  git switch 004-consultas && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test --noinput   # esperado: 429 testes verdes
  poetry run ruff check . && poetry run ruff format --check .
  gh pr checks 5
  ```
