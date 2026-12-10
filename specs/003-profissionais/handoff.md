# Handoff — spec 003-profissionais

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-09
- **Branch e último commit:** `003-profissionais` (local, ainda sem push) · `2b0c093
  docs(profissionais): tarefas da spec 003` (mais o commit deste handoff).
- **Concluído nesta sessão (IDs de tasks.md):** nenhuma tarefa de implementação. Fluxo do Spec Kit
  até o analyze:
  - Rotina de assumir: PR #3 (spec 002) MERGED em 2026-12-10T01:23:10Z; `main` em `5c925bc`;
    183 testes verdes.
  - `/speckit-specify` (`84f02e1`) e ROADMAP "em especificação" (`2918524`).
  - `/speckit-clarify` com 5 perguntas, todas respondidas pela pessoa responsável (`f68736c`):
    campos estruturados; registro e e-mail únicos entre ativos (registro sem diferença de
    caixa/espaços, e-mail sem diferença de caixa); paginação por número (20, `page_size` até 100)
    e ordem por nome social escolhível; filtros `profissao`, `uf`, `cidade`, `q`; exclusão lógica
    que libera registro/e-mail, e recusa com 409 por consulta futura (regra para a 004).
  - `/speckit-plan` (`e34fb93`) e contexto no AGENTS.md (`3b6dd02`).
  - `/speckit-tasks` (`2b0c093`): 25 tarefas, T001–T025.
  - `/speckit-analyze`: **0 CRITICAL**; 1 HIGH, 3 MEDIUM, 6 LOW (abaixo).
- **Em andamento (o que ficou pela metade e onde):** aguardando a pessoa responsável aprovar as
  correções do analyze e o início do `/speckit-implement`. Nada pela metade no código.
- **Próxima tarefa:** se aprovado, aplicar as correções do analyze num commit
  `docs(profissionais): correções do analyze da spec 003` e começar o implement pela T001.
- **Correções propostas pelo analyze (ainda não aplicadas):**
  - **C1 (HIGH)**: em `plan.md` (Technical Context, "Constraints") trocar "toda query string passa
    por serializer" por "filtros e ordem passam por serializer; `page` e `page_size` são
    convertidos para inteiro pelo paginador do DRF e nunca usados como texto; parâmetros
    desconhecidos são ignorados". Registrar essa leitura da P3 na linha P3 do Constitution Check
    e citar no ADR 0019 (T021).
  - **C2 (MEDIUM)**: `profissao` usa `ChoiceField`, não `SanitizedCharField` (só aceita os 10
    códigos, então cumpre a P3). Citar a exceção no Constitution Check (P3) e no ADR 0016 (T020).
  - **I1 (MEDIUM)**: árvore de código do `plan.md` listar `test_serializers.py`,
    `test_paginacao.py` (em `apps/core/tests/`) e `test_transversal.py` no lugar de `test_logs.py`.
  - **I2 (LOW)**: "Ordem sugerida" item 2 do `plan.md`: a paginação também tem testes unitários
    (T005).
  - **U1 (LOW)**: `spec.md` FR-005, linha UF: "aceita qualquer caixa, guardada em maiúsculas".
  - **G2 (LOW)**: linha P2 do Constitution Check: "409 no DELETE: N/A até a 004 (FR-013)".
  - Sem ação: C3 (retenção de inativos, já no ADR 0018/T022), U2 (`page=last` só no contrato),
    G1 (DELETE simultâneo coberto pela T007), G3 (`TestCase` fora dos testes de endpoint).
- **Estado de testes e lint:** 183 testes verdes na `main` (nada de código mudou na branch);
  `ruff` não rodado nesta branch (só documentação mudou).
- **Decisões tomadas que ainda não viraram ADR:** todas as do clarify e do plano (R1–R11 em
  `research.md`); viram os ADRs 0016–0019 nas tarefas T020 e T021.
- **Arquivos compartilhados alterados nesta sessão:** nenhum. (`AGENTS.md` não é compartilhado
  pela lista do AGENTS.md; mudou em `3b6dd02`.)
- **Problemas abertos e armadilhas:**
  - A pessoa responsável pediu para **parar depois do analyze e mostrar o resumo antes do
    implement**: o resumo já foi mostrado; falta só a aprovação.
  - Ler a seção "Armadilhas conhecidas" do `tasks.md` antes de implementar (collation ICU,
    `OrderingFilter` silencioso, `IntegrityError` fora do `atomic`, threads e `connection.close()`).
  - `.specify/feature.json` aponta para `specs/003-profissionais` (arquivo não versionado).
  - No Git Bash, `poetry run python -c ...` às vezes não mostra a saída; use o PowerShell ou
    `poetry run python manage.py shell -c "..."` (as settings só leem o `.env` pelo `manage.py`).
  - Duas execuções de testes ao mesmo tempo colidem no banco de teste. Nunca
    `docker compose down -v`. Arquivos com LF (`grep -c $'\r'`).
- **Comandos para retomar:**
  ```bash
  git switch 003-profissionais && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test --noinput   # esperado: 183 testes verdes
  poetry run ruff check . && poetry run ruff format --check .
  ```
