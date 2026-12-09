# Handoff — spec 002-seguranca-auth-logs

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-09
- **Branch e último commit:** `002-seguranca-auth-logs` · `2d1e6d4 docs(agents): stack da spec 002 e comando completo da checagem de produção` (nada enviado ao remoto ainda)
- **Concluído nesta sessão (IDs de tasks.md):** nenhum (o `tasks.md` ainda não existe). Etapas do
  Spec Kit concluídas: `/speckit-specify`, `/speckit-clarify` (5 perguntas respondidas, seção
  Clarifications da spec) e `/speckit-plan` (plan.md, research.md, data-model.md, contracts/,
  quickstart.md). ROADMAP com a 002 "em especificação".
- **Em andamento (o que ficou pela metade e onde):** nada pela metade.
- **Próxima tarefa:** `/speckit-tasks`, depois `/speckit-analyze` (sem achados CRITICAL antes de
  implementar). Ao começar o `/speckit-implement`, mudar a linha da 002 no `docs/ROADMAP.md` para
  "em implementação".
- **Estado de testes e lint:** nenhum código alterado nesta spec; a suíte da 001 está verde na
  `main` (e987a25).
- **Decisões tomadas que ainda não viraram ADR:** todas as de research.md marcadas com (ADR):
  ADRs 0010 a 0015 previstos no plan.md (JWT, regra de texto com senha isenta, CORS, limites, logs
  JSON, endurecimento de produção). Escrever no fim da spec.
- **Problemas abertos e armadilhas:**
  - `check --deploy` hoje dá 4 alertas (W002, W003, W004, W008); ligar HSTS faz surgir W005 e W021.
    Na CI use sempre `--fail-level WARNING`, senão alertas saem com código 0.
  - simplejwt 5.5.1: renovar token de conta apagada levanta `DoesNotExist` (500) — corrigir no
    serializer de renovação (research R3).
  - Taxas de limite do DRF são lidas na importação; `override_settings` não as altera. Nos testes,
    `mock.patch.object(<Throttle>, "THROTTLE_RATES", ...)` e `cache.clear()` (research R8).
  - Com autenticação JWT global, o health precisa manter `authentication_classes = []` e ganhar
    `throttle_classes = []`.
  - Rota protegida sem credencial passa de 403 para 401 (mudança esperada).
- **Comandos para retomar:**
  ```bash
  git switch 002-seguranca-auth-logs && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test
  ```
