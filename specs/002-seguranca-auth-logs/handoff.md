# Handoff — spec 002-seguranca-auth-logs

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10 01:16 UTC
- **Branch e último commit:** `002-seguranca-auth-logs` · `60c7775 docs(roadmap): spec 002 em
  revisão` (mais o commit deste handoff). Branch enviada ao remoto; PR aberto:
  <https://github.com/nemofromdreamland/lacrei-consultas-api/pull/3> (para `main`, **sem merge**).
- **Concluído (IDs de tasks.md):** T001 a T035, todas marcadas `[X]`. Nesta sessão: T035.
  - Rotina de assumir conferida: árvore limpa, `79cff15`, só a T035 aberta, 183 testes verdes.
  - Rebase na `origin/main` (`e987a25`): nada a reaplicar, a branch já a continha. Depois dele:
    `ruff check` e `ruff format --check` limpos, 183 testes verdes.
  - `docs/ROADMAP.md`: 002 "em revisão", coluna "Branch / PR" com
    `` `002-seguranca-auth-logs` · [PR #3](…/pull/3) `` (mesmo formato da 001), no commit
    `60c7775`, junto com a T035 marcada.
  - PR #3, título `feat(seguranca): autenticação JWT, CORS, limites, logs em JSON e endurecimento
    de produção (spec 002)`. A descrição traz: o que mudou (ADRs 0010–0015, E-006 a E-012, M-007 a
    M-009), a mudança de 403 para 401 em destaque (E-010), os curl do quickstart (passos 2 a 6 e
    o passo de logs), o comando de checagem de produção com `--fail-level WARNING`, o checklist da
    Definição de Pronto (todos os itens marcados) e o rodapé do Claude Code.
- **CI do PR no `60c7775`:** verde nos eventos push (execução `48446750419`) e pull_request
  (`48446757636`): `lint` 16–17 s, `test` 32–39 s, `build` 21–25 s. O passo "Checagem de
  segurança de produção" do job `lint` rodou pela primeira vez e deu `System check identified no
  issues (0 silenced).`. Nenhuma falha, nenhum erro novo em `docs/DECISOES_E_ERROS.md`.
- **Em andamento (o que ficou pela metade e onde):** nada; árvore limpa.
- **Próxima tarefa:** nenhuma da 002. Falta só a revisão e o merge do PR #3, que é decisão da
  pessoa responsável (agente não faz merge). Antes do merge, pela regra do `docs/ROADMAP.md`, o
  último commit da branch muda o status da 002 para "concluída" (commit
  `docs(roadmap): spec 002 concluída`, como `5e9ba09` na 001), **só quando a pessoa responsável
  pedir**. Comentários de revisão no PR viram commits próprios (Conventional Commits) e, se forem
  erros, entradas em `docs/DECISOES_E_ERROS.md` (como E-004 e E-005 na revisão do PR #2).
- **Estado de testes e lint:** 183 testes verdes; `ruff check` e `ruff format --check` limpos;
  cobertura total 99% (medida na T033); CI verde.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma.
- **Desvios do tasks.md nesta sessão:** na T035, o rebase foi feito antes de editar o ROADMAP
  (o rebase exige árvore limpa; resultado igual), e o link do PR entrou num segundo push, porque
  o PR só existe depois do primeiro. Os desvios anteriores estão em `docs/DECISOES_E_ERROS.md`
  ("Desvios do `tasks.md` na spec 002").
- **Arquivos compartilhados alterados nesta sessão:** nenhum.
- **Problemas abertos e armadilhas:**
  - O banco local do compose tem a conta `equipe` (criada na T033); não afeta testes.
  - O workflow tem `concurrency` por `github.ref`: push e pull_request rodam em separado (refs
    diferentes), e um push novo cancela a execução anterior da mesma ref.
  - No Windows, gravar com LF (o repositório usa LF); conferir com `grep -c $'\r' <arquivo>`.
  - Duas execuções de `manage.py test` ao mesmo tempo colidem no banco de teste; rode uma por vez,
    com `--noinput`. Nunca `docker compose down -v`.
- **Comandos para retomar:**
  ```bash
  git switch 002-seguranca-auth-logs && git status && git log --oneline -5
  gh pr view 3 && gh pr checks 3
  docker compose up -d db
  poetry run python manage.py test --noinput
  poetry run ruff check . && poetry run ruff format --check .
  ```
