# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (terceira sessão da 006: assumir,
  `/speckit-tasks` e `/speckit-analyze`; por pedido da pessoa responsável, nada de código).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Commits desta sessão:
  - `9c7eef6` docs(pagamentos): tasks da spec 006 (41 tarefas);
  - `3207dd3` docs(pagamentos): correções do analyze sem mudança de decisão;
  - commit `docs(pagamentos): decisões do analyze da 006` (H1 e FR-016);
  - este handoff.
  Sessões anteriores: `3633851`, `418f443`, `87c13ef` (plan); `293a893`, `04ccdcd` e outros
  (spec e clarify).
- **Concluído nesta sessão (IDs de tasks.md):** nenhuma tarefa de implementação. Feito: rotina de
  assumir (branch, último commit `87c13ef`, sem upstream, árvore limpa, **494 testes OK, código
  de saída 0**); `tasks.md` (T001 a T041, na ordem das 13 etapas do plan); `/speckit-analyze`
  (resultado abaixo).
- **Em andamento:** nada. Analyze concluído e decidido.
- **Resultado do analyze:** 0 CRITICAL, 1 HIGH, 3 MEDIUM, 3 LOW; cobertura 37/37 FR e 10/10 SC.
  Tudo resolvido, com aprovação da pessoa responsável em 2026-12-11:
  - **H1 (HIGH, aplicado):** o `DATA_UPLOAD_MAX_MEMORY_SIZE` do Django não vale para corpo JSON
    lido pelo DRF (`Request._load_stream` lê do `HttpRequest`, sem `request.body`). O webhook
    confere o `Content-Length` depois do token e antes de ler o corpo (400 `bad_request`): R9,
    `contracts/webhook-asaas.md`, T026. As outras rotas (specs 001 a 004) ficam como estão:
    melhoria **M-035** (substitui a antiga M-035).
  - **M1 (aplicado):** FR-016 inclui `vencida → cancelada` pelo webhook (`PAYMENT_DELETED`):
    spec, R9, contrato, data-model, T018 e T026.
  - **M2:** faixa R$ 10,00 a R$ 5.000,00 segue; não bloqueia; conferir no passo 7 do quickstart.
  - **M3 (aplicado):** contagem fixa `12` de `test_toda_operacao_protegida_declara_401_no_envelope`
    sobe para 21 com as rotas novas, citada no plan como mudança autorizada (FR-031).
- **Próxima tarefa:** `/speckit-implement` a partir do **T001** (ROADMAP "em implementação"),
  quando a pessoa responsável pedir.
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
    M-031 a M-036; a M-035 agora é o limite de corpo JSON).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 494 testes, OK
  ```
