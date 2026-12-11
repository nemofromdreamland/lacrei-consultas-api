# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (primeira sessão da 006: assumir,
  branch, `/speckit-specify` e `/speckit-clarify`; por pedido da pessoa responsável, nada de plan,
  tasks ou código nesta sessão).
- **Branch e último commit:** `006-asaas-mock`, criada de `origin/main` = `9d6270d` (merge do
  PR #8), **sem upstream** (o `git switch -c` a ligou a `origin/main`; o upstream foi retirado
  para um `git push` não ir para a `main`). No primeiro push, use
  `git push -u origin 006-asaas-mock`. Commits desta sessão, todos só locais (sem push, sem PR):
  - `bd393cf` chore(handoff): PR #8 da spec 005 na main (cherry-pick do `6342372` da branch
    `005-cicd-docs`, que a pessoa responsável decidiu levar no primeiro PR da 006; a branch
    `005-cicd-docs` local continua existindo, com o `6342372` sem push);
  - `293a893` docs(pagamentos): spec 006 de cobrança com split, mock e sandbox da Asaas;
  - `541c9dc` docs(roadmap): spec 006 em especificação;
  - `04ccdcd` docs(pagamentos): clarify da spec 006 (cinco decisões);
  - este handoff.
- **Concluído nesta sessão (IDs de tasks.md):** nenhum (ainda não há `tasks.md`). Feito:
  rotina de assumir (estado conferido: `origin/main` em `9d6270d`, 494 testes OK, código de
  saída 0), branch, `spec.md` com 5 histórias e FR-001 a FR-037, checklist de qualidade
  (16/16) e clarify com 5 perguntas.
- **Em andamento:** nada.
- **Próxima tarefa:** `/speckit-plan` da 006 (na próxima sessão, quando a pessoa responsável
  pedir). Pontos que o plan precisa resolver, já citados na spec:
  - research na documentação pública da Asaas: nome do cabeçalho do token do webhook
    (`asaas-access-token`, a confirmar), tipos de evento (`PAYMENT_RECEIVED`,
    `PAYMENT_CONFIRMED`, `PAYMENT_OVERDUE`, `PAYMENT_DELETED`, `PAYMENT_REFUNDED`, a confirmar),
    se o cliente exige CPF/CNPJ (se **não** exigir, o FR-032 volta para a pessoa responsável
    antes das tasks), formato do `walletId`, valor mínimo de PIX e boleto, endereço do sandbox,
    `externalReference` para a referência própria (FR-009) e como a Asaas trata reenvio e pausa
    da fila de webhooks;
  - percentual padrão da pessoa profissional (FR-010), faixa de valor (FR-004), limite de tempo
    da chamada à Asaas (FR-008, menor que o `--timeout 30` do gunicorn), nomes das variáveis
    novas (escolha mock/sandbox, chave, token do webhook, percentual) e formato das rotas;
  - cliente HTTP: o padrão é a biblioteca padrão (`urllib`); **qualquer dependência nova só com
    confirmação da pessoa responsável**, registrada no plan;
  - corrida de dois pedidos de cobrança para a mesma consulta (restrição parcial única no banco
    e/ou trava, como a 004 fez com `select_for_update`).
- **Estado de testes e lint:** sem código nesta sessão. Suíte conferida ao assumir:
  **494 testes, OK, código de saída 0** (`poetry run python manage.py test --noinput`, saída
  guardada num arquivo, sem `grep` encadeado). Ruff não rodado (só Markdown mudou).
- **Decisões tomadas que ainda não viraram ADR (todas do clarify, na seção Clarifications da
  spec; a pessoa responsável delegou as 5 respostas ao agente: "siga com o recomendado e as
  melhores práticas"):**
  1. Conta de recebimento própria no app de pagamentos (carteira da Asaas por pessoa
     profissional, rota nova com JWT, uma por pessoa profissional, sem exclusão); percentual
     único por configuração (1 a 99). A 003 não muda.
  2. CPF ou CNPJ da pessoa pagadora no pedido da cobrança, validado, enviado à Asaas e nunca
     guardado, devolvido ou registrado em log; nome enviado = nome social da pessoa atendida.
  3. A 004 não muda: cancelar a consulta não toca a cobrança; a cobrança tem rota própria de
     cancelamento (`pendente`/`vencida` → `cancelada` na Asaas; `paga` → 409; estorno fora do
     escopo, feito no painel e refletido pelo webhook). Risco aceito: pagar a cobrança de uma
     consulta cancelada antes de cancelar a cobrança.
  4. Forma de pagamento `pix` (padrão) ou `boleto`, sem a opção em que a pessoa pagadora escolhe
     na página (pode abrir cartão).
  5. Vencimento: 3 dias corridos depois do pedido, limitado à data do início da consulta, fuso
     `America/Sao_Paulo`.
  Também da spec (premissas): cobrança só por pedido explícito (o `POST` da 004 não cria
  cobrança); arredondamento da divisão para baixo na parte da pessoa profissional; webhook fora
  do limite anônimo da 002 (FR-019), protegido pelo token de no mínimo 32 caracteres; sem token
  configurado o webhook recusa tudo, e nenhuma variável nova é obrigatória em produção (o deploy
  da 005 continua funcionando com o mock).
- **M-030:** o agente recomendou deixar fora da 006 (mexe nos limites da 002 e no Render, não em
  pagamentos; P8) e fazer uma spec curta logo depois. **Decidido pela pessoa responsável em
  2026-12-11: fica fora da 006**, numa spec curta depois dela (número e posição no ROADMAP a
  definir ao abri-la). A spec lista a M-030 como fora do escopo.
- **Problemas abertos e armadilhas:**
  - A única mudança autorizada fora do app novo é o teste de guarda das rotas públicas da 002
    (`apps/core/tests/test_autenticacao.py`, `ROTAS_PUBLICAS`) ganhar o webhook, como a 005 fez
    com `schema` e `docs` (E-021: o tasks.md da 005 esqueceu esse teste e a suíte ficou
    vermelha; o tasks.md da 006 precisa prever isso).
  - Testar a divisão no sandbox exige uma segunda conta (subconta) no sandbox da Asaas, com login
    da pessoa responsável: um passo por mensagem, com comandos de uma linha para o Git Bash, e
    nunca pedir que ela cole chave ou token no chat (E-028).
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha.
  - Próximos números livres: ADR **0033**, **E-029**, **M-031**.
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -6
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 494 testes, OK
  ```
