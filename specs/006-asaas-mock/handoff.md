# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (segunda sessão da 006: assumir e
  `/speckit-plan`; por pedido da pessoa responsável, nada de tasks, analyze ou código nesta
  sessão).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Commits desta sessão:
  - `3633851` docs(pagamentos): plan da spec 006 com research, modelo, contratos e quickstart;
  - `418f443` docs(agents): stack e estrutura de pagamentos da spec 006;
  - este handoff.
  Commits da sessão anterior: `bd393cf` (handoff da 005, cherry-pick), `293a893` (spec),
  `541c9dc` (roadmap), `04ccdcd` (clarify), `a0c67b1` e `214939d` (handoffs).
- **Concluído nesta sessão (IDs de tasks.md):** nenhum (ainda não há `tasks.md`). Feito: rotina de
  assumir (estado conferido: branch, último commit `214939d`, sem upstream, 494 testes OK, código
  de saída 0) e `/speckit-plan` completo: `plan.md`, `research.md` (R1 a R15),
  `data-model.md`, `contracts/` (cobrancas, contas-recebimento, webhook-asaas, erros) e
  `quickstart.md`. Stack e estrutura da 006 no `AGENTS.md` (o plan não escreveu no `CLAUDE.md`).
- **Em andamento:** nada.
- **Próxima tarefa:** `/speckit-tasks` da 006, depois `/speckit-analyze` (quando a pessoa
  responsável pedir). O `tasks.md` precisa prever:
  - `ROTAS_PUBLICAS` em `apps/core/tests/test_autenticacao.py` ganhar `"webhook_asaas"` **no
    mesmo commit** da rota do webhook (E-021);
  - os arquivos compartilhados da tabela do plan, cada um em commit separado: `config/env.py`
    (aspas simples no `.env`), `config/settings/base.py` (app, 4 variáveis, descrição do
    schema), `config/settings/test.py` (mock fixo e token de teste), `config/urls.py`,
    `.env.example`;
  - a ordem sugerida em `plan.md` (13 etapas).
- **Estado de testes e lint:** sem código nesta sessão. Suíte conferida ao assumir: **494
  testes, OK, código de saída 0** (`poetry run python manage.py test --noinput`, saída guardada
  num arquivo, sem `grep` encadeado). Ruff não rodado (só Markdown mudou).
- **Decisões tomadas que ainda não viraram ADR** (todas no `research.md`; ADRs previstos 0033 a
  0039 na tabela do `plan.md`, cada um com "Do que abrimos mão"):
  1. Nenhuma dependência: `urllib`; endereço do sandbox fixo no código; prazo de **10 s no total**
     por pedido da API (até 4 chamadas), abaixo do `--timeout 30` do gunicorn (R3).
  2. Variáveis: `ASAAS_AMBIENTE` (`mock` padrão | `sandbox`), `ASAAS_API_KEY` (obrigatória só com
     sandbox), `ASAAS_WEBHOOK_TOKEN` (opcional; 32 a 255, sem espaço, como o painel da Asaas),
     `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` (1 a 99, padrão **80**). Nenhuma obrigatória em produção
     (R4).
  3. Divisão enviada como **valor fixo** (a Asaas aplica percentual sobre o valor líquido); a
     taxa sai da parte da Lacrei Saúde (R5).
  4. Faixa de valor **R$ 10,00 a R$ 5.000,00** (R8).
  5. Rotas: `/api/v1/cobrancas/` (GET, POST; `/<id>/` GET e DELETE = cancelar, 204),
     `/api/v1/contas-recebimento/` (sem DELETE), `POST /api/v1/webhooks/asaas/` (nome de rota
     `webhook_asaas`).
  6. Corrida: trava `select_for_update` na consulta durante a criação, restrição parcial única
     `consulta` com `situacao IN (pendente, paga)`; referência `"<consulta>.<n>"`; órfã de tempo
     esgotado removida na Asaas antes de criar de novo (R7).
  7. Webhook idempotente pela máquina de estados, sem tabela de eventos (R9).
  8. Um cliente Asaas novo por cobrança (não buscar por CPF, que iria na URL) (R7, R10).
  9. 502 com código novo `payment_gateway_error` em `apps/core/exceptions.py` (R15).
  10. Mock sem estado (funciona com 2 workers); falha e tempo esgotado simulados nos testes com
      `mock.patch.object` (R2, R14).
- **Problemas abertos e armadilhas:**
  - **Pontos para o analyze/pessoa responsável:** (1) o FR-016 não lista `vencida → cancelada`
    pelo webhook (`PAYMENT_DELETED` de cobrança vencida); o plano segue o FR-016 literal
    (inofensivo: `vencida` já não é ativa); proposta registrada como M-035. (2) Valor mínimo e
    máximo da Asaas **não estão na documentação lida** (as páginas da central de ajuda recusaram a
    leitura com 403); conferir no sandbox.
  - Fontes da Asaas que não deu para ler (404 ou 429): página de autenticação, "Tipos de envio",
    "Penalização de filas" (intervalos de reenvio), "Como reativar fila interrompida", limite de
    requisições. O cabeçalho da chave (`access_token`) veio do esquema OpenAPI das páginas de
    referência.
  - Chave da Asaas começa com `$`: o `docker compose` interpreta `$` no `env_file`. O plano faz o
    `config/env.py` tirar um par de aspas simples (como o compose); conferir na tarefa com chave
    fictícia antes de documentar.
  - DRF transforma 401 em 403 se a classe de autenticação não tiver `authenticate_header`: o
    webhook precisa dela.
  - `HTTPError`/`URLError` do `urllib` carregam URL e às vezes corpo: o log registra só o tipo e o
    status.
  - Testar a divisão no sandbox exige subconta, com login da pessoa responsável: um passo por
    mensagem, comandos de uma linha para o Git Bash, nunca pedir que cole chave ou token (E-028).
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036 no `plan.md`).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 494 testes, OK
  ```
