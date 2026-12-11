# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (terceira sessão da 006: assumir,
  `/speckit-tasks` e `/speckit-analyze`; por pedido da pessoa responsável, nada de código).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Commits desta sessão:
  - `9c7eef6` docs(pagamentos): tasks da spec 006 (41 tarefas);
  - `3207dd3` docs(pagamentos): correções do analyze sem mudança de decisão;
  - este handoff.
  Sessões anteriores: `3633851`, `418f443`, `87c13ef` (plan); `293a893`, `04ccdcd` e outros
  (spec e clarify).
- **Concluído nesta sessão (IDs de tasks.md):** nenhuma tarefa de implementação. Feito: rotina de
  assumir (branch, último commit `87c13ef`, sem upstream, árvore limpa, **494 testes OK, código
  de saída 0**); `tasks.md` (T001 a T041, na ordem das 13 etapas do plan); `/speckit-analyze`
  (resultado abaixo).
- **Em andamento:** decisões da pessoa responsável sobre dois achados do analyze (abaixo). **Não
  começar o `/speckit-implement` antes das respostas.**
- **Resultado do analyze:** 0 CRITICAL, 1 HIGH, 3 MEDIUM, 3 LOW. Cobertura: 37/37 FR e 10/10 SC
  com tarefa (SC-008 só com roteiro; o teste no sandbox é da pessoa responsável).
  - **H1 (HIGH, aguarda ok):** o limite de corpo do Django (`DATA_UPLOAD_MAX_MEMORY_SIZE`) **não
    vale** para corpo JSON lido pelo DRF (`Request._load_stream` usa o `HttpRequest` como fluxo,
    sem passar por `request.body`; conferido no código do DRF instalado). R9, o contrato do
    webhook e o T026 supõem o contrário. Proposta: o webhook confere o `Content-Length` depois
    da autenticação e antes de ler o corpo e recusa acima do limite com 400 `bad_request`; as
    outras rotas (todas com JWT, specs 001 a 004) ficam como estão, com melhoria nova registrada
    (M-037). Corrigir R9, `contracts/webhook-asaas.md` e T026 depois do ok.
  - **M1 (pergunta):** FR-016 sem `vencida → cancelada` pelo webhook. Recomendação do agente:
    incluir (uma linha a mais na tabela de transições; espelha a Asaas; a M-035 deixa de existir).
    Muda a spec: só com o ok da pessoa responsável.
  - **M2:** faixa R$ 10,00 a R$ 5.000,00 não confirmada: **não bloqueia** (constante única; recusa
    da Asaas dentro da faixa vira 502 sem gravar; conferir no passo 7 do quickstart).
  - **M3 (corrigido em `3207dd3`):** `test_toda_operacao_protegida_declara_401_no_envelope`
    (`apps/core/tests/test_schema.py`) tem contagem fixa `12` e precisa crescer para 21 com as
    rotas novas; agora citado no plan como mudança autorizada pelo FR-031, e nas tarefas.
- **Próxima tarefa:** com as respostas, aplicar H1 (e M1, se aprovado) em research/contrato/tasks
  (e spec), commitar, e então `/speckit-implement` a partir do T001.
- **Estado de testes e lint:** sem código. Suíte ao assumir: 494 testes, OK.
- **Decisões tomadas que ainda não viraram ADR:** as 10 do handoff anterior (R2 a R15), previstas
  nos ADRs 0033 a 0039 (tabela do `plan.md`).
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas listadas no topo do `tasks.md` (401 que vira 403, webhook que não pode
    devolver `None` na autenticação, `HTTPError` com URL, prazo total, travas, drf-spectacular
    com autenticação própria etc.).
  - Arquivos compartilhados previstos: `config/env.py` (T007), `config/settings/base.py` (T008,
    T011, T032), `config/settings/test.py` (T009), `.env.example` (T010), `config/urls.py` (T021).
  - T004 confere o compose com `$` e aspas simples (chave fictícia) **antes** do T007; se o
    compose não tirar um par de aspas simples, PARAR e perguntar.
  - Fontes da Asaas não lidas (404/429/403) e o `$` das chaves: ver handoff anterior no histórico
    (`git show 87c13ef:specs/006-asaas-mock/handoff.md`).
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031** (previstas
    M-031 a M-036, mais M-037 se H1 for aceito como proposto).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 494 testes, OK
  ```
