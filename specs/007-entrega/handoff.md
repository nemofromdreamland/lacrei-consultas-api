# Handoff · 007-entrega

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-14
- **Branch e último commit:** `007-entrega` · `a136a1a` docs(decisoes): seção Uso de IA aponta
  para o README (antes do commit deste handoff). Nada enviado à origin: os 5 commits da
  especificação e os da implementação esperam o push da T020, com confirmação.
- **Concluído nesta sessão (IDs de tasks.md):** T001 a T006.
- **Em andamento (o que ficou pela metade e onde):** nada pela metade. A seção "Uso de IA e
  Refatoração" do `README.md` está **em revisão** pela pessoa responsável: rascunho do agente no
  commit `984bfc6` (T005), revisão prevista para **16/12/2026** (T015, tarefa humana; limite
  17/12 de manhã).
- **Próxima tarefa:** T008 (ADR 0040). A T016 só começa depois de a pessoa responsável marcar a
  T015.
- **Estado de testes e lint:** `ruff check` e `ruff format --check` limpos;
  `apps.pagamentos.tests.test_transversal` OK (7 testes) no fechamento de cada tarefa;
  `apps.core` OK (264 testes) na T002.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma.
- **Problemas abertos e armadilhas:**
  - O que a pessoa responsável deve conferir na revisão da seção de IA (T015):
    1. os fatos de cada E-0xx citado: E-018 (segurança), E-014 (modelagem), E-032 (testes),
       E-029 (tipagem) e E-028 (dados nos prompts), contra `docs/DECISOES_E_ERROS.md`;
    2. a classificação do E-029 como **tipagem** (tipo do dado de entrada: inteiro aceito no
       lugar de UUID); confirmar ou trocar;
    3. escrever onde decidiu diferente da IA no lugar do marcador
       `<!-- REVISÃO: relato da pessoa responsável sobre onde decidiu diferente da IA -->`;
       os fatos registrados (PR #9, achados 1 e 3; M-039) já estão no texto;
    4. dizer se usou o Codex fora do repositório (o texto diz "não há sessão dele registrada").
  - Divergência do research com a fonte (vale a fonte): o research R2 fala em 342 commits com
    coautoria de agente; na `origin/main` são 337 dos 338 commits fora os de merge (o que falta
    é o `Initial commit`). O README usa 337/338.
  - Escolhas entre os candidatos do research: modelagem pelo E-014 (não o E-019) e testes pelo
    E-032 (não o E-021, cuja causa foi o `tasks.md` e um `grep` que escondeu o código de saída).
  - Na T002, o texto diz que os testes **de endpoint** usam `APITestCase`: 31 classes de teste
    usam `TestCase` ou `SimpleTestCase` do Django para regras isoladas.
  - As âncoras com acento (por exemplo, `#e-018--consulta-podia-ser-cancelada-ou-remarcada-depois-de-começar-...`)
    seguem a regra do GitHub, mas só são conferidas no GitHub depois do push (T020).
- **Comandos para retomar:**
  ```bash
  git status && git log --oneline -10
  docker compose up -d db
  poetry run python manage.py test apps.pagamentos.tests.test_transversal
  ```
