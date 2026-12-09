# Handoff — spec 002-seguranca-auth-logs

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-09
- **Branch e último commit:** `002-seguranca-auth-logs` · `b1385c6 docs(seguranca): correções do analyze da spec 002` (nada enviado ao remoto ainda)
- **Concluído nesta sessão (IDs de tasks.md):** nenhuma tarefa de implementação. Etapas do Spec
  Kit: `/speckit-tasks` (35 tarefas, `d249f60`) e `/speckit-analyze`. O analyze achou 1 CRITICAL
  (senha isenta da P3 só por ADR), resolvido com a **emenda 1.2.0 da constituição** (`de7e86b`,
  P3 com exceção da senha; registrada em `docs/DECISOES_E_ERROS.md`), e 1 HIGH, 6 MEDIUM e 2 LOW,
  todos corrigidos em spec, plan, research, contracts e tasks (`b1385c6`).
- **Em andamento (o que ficou pela metade e onde):** nada pela metade.
- **Próxima tarefa:** `/speckit-implement` a partir de T001 (ROADMAP "em implementação"), uma
  tarefa por commit. Só começar quando a pessoa responsável pedir.
- **Estado de testes e lint:** nenhum código alterado nesta spec; 73 testes verdes em
  2026-12-09 nesta branch.
- **Decisões tomadas que ainda não viraram ADR:** as de research.md marcadas com (ADR), que viram
  os ADRs 0010 a 0015 (T029–T031). Novas desde o plan: `DummyCache` em `test.py` (ADR 0013),
  respostas sem corpo no 301 e no preflight (ADRs 0012 e 0015), mensagens dos loggers do Django
  passam como estão (ADR 0014).
- **Problemas abertos e armadilhas:** ver a seção "Armadilhas conhecidas" do `tasks.md` (7 itens):
  500 do simplejwt com conta apagada; taxas de limite lidas na importação; contagem acumulada
  entre testes; `--fail-level WARNING`; health sem autenticação nem limite; views de teste da 001
  com `Authorization` (T011 antes de ligar o JWT); expressão de HTML sem `\s*`. Rota protegida
  sem credencial passa de 403 para 401 (mudança esperada).
- **Comandos para retomar:**
  ```bash
  git switch 002-seguranca-auth-logs && git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test
  ```
