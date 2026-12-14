# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-14 (décima primeira sessão da 006:
  revisão, merge e deploy do PR #9; fechamento na branch `006-fechamento`).
- **Branch e último commit:** spec mergeada na `main` pelo PR #9 (merge commit `d22d9e1`,
  2026-12-14, `gh pr merge 9 --merge`); a branch `006-asaas-mock` continua na origin, não
  apagada. Este handoff e o `docs/ROADMAP.md` com a 006 "concluída" estão na branch
  `006-fechamento`, criada a partir da `main` em `d22d9e1`.
- **Concluído nesta sessão (IDs de tasks.md):**
  - Push da branch (até então sem upstream), PR #9 aberto e `docs/ROADMAP.md` com 006 "em
    revisão" (`4f7e27e`).
  - `/code-review` no nível high do PR #9: 6 achados. Por decisão da pessoa responsável, os
    achados 1 e 3 foram corrigidos e os achados 2, 4, 5 e 6 viraram melhorias (Phase 10 do
    `tasks.md`): T048 `4894dff` (E-030, M-040: pagamento de cobrança vencida já substituída
    responde 200 com aviso `resultado=conflito`, em vez de 500); T049 `90bedb3` (E-031: gateway
    criado depois da trava); T050 `d1f6fa6` (M-041 a M-044, ADR 0035, `docs/ASAAS.md`); T051
    `a259ce2` (E-032: falso positivo intermitente do teste do 502 por causa do `request_id`) e
    `9c03902` (README com 722 testes).
  - Revisão contra a checklist da pessoa responsável, sem pendência: `apps/profissionais/` e
    `apps/consultas/` intactos; `pyproject.toml` e `poetry.lock` sem mudança; arquivos
    compartilhados só os do plan (`config/env.py`, `config/settings/base.py`,
    `config/settings/test.py`, `.env.example`, `config/urls.py`), em commits próprios; nenhum
    segredo real (o prefixo da chave só com valores fictícios; o host de produção da Asaas só em
    `research.md` e `tasks.md`, como proibido); 7 ADRs novos (0033 a 0039), todos com "Do que
    abrimos mão". O link de pagamento é gravado e devolvido, como a spec manda; só o log o
    proíbe.
  - CI do PR verde em `9c03902` (722 testes, 99%). Merge em `d22d9e1`.
  - Job `deploy` da execução 49373756151 verde (19:33:07 a 19:34:40 UTC, 1 min 33 s):
    `Applying pagamentos.0001_initial... OK`, tabela de cache, `Banco conferido: collation
    pt-BR-x-icu disponível.`, gancho do Render e conferência de fumaça.
  - Conferido em produção depois do deploy: `GET /api/v1/health/` → 200
    `{"status":"ok","database":"ok","environment":"production","version":"d22d9e1ec69897ab5d57f4c3f3172c85c96c4b85"}`;
    `POST /api/v1/webhooks/asaas/` com `{}` e sem token → 401 (o Render ainda não tem
    `ASAAS_WEBHOOK_TOKEN`).
- **Em andamento:** nada no código. PR de fechamento (`006-fechamento`: este handoff e o ROADMAP)
  aguardando confirmação da pessoa responsável para push e merge.
- **Próxima tarefa:** passo 7 do quickstart (sandbox da Asaas), **feito pela pessoa
  responsável**, pelo `docs/ASAAS.md`, seção "Sandbox da Asaas", com o agente guiando um passo
  por mensagem. Inclui configurar `ASAAS_WEBHOOK_TOKEN` no Render, fechar o ciclo pelo webhook e
  conferir a faixa R$ 10,00 a R$ 5.000,00. Nunca pedir nem aceitar chave ou token colados na
  conversa. Depois, a próxima spec do `docs/ROADMAP.md` (007, opcional).
- **Estado de testes e lint:** `main` em `d22d9e1`: CI verde (lint, test, build, deploy); 722
  testes, OK; cobertura 99% no TOTAL. Local, `ruff check` e `ruff format --check` limpos.
- **Arquivos compartilhados alterados na spec (todos previstos no plan, commits separados):**
  `config/env.py` (T007), `config/settings/base.py` (T008, T011, T032), `config/settings/test.py`
  (T009), `.env.example` (T010), `config/urls.py` (T021). Na revisão: nenhum.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma. As correções da revisão estão em
  E-030 a E-032, nos ADRs 0035 e 0036 e nas melhorias M-040 a M-044.
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas no topo do `tasks.md` continuam valendo.
  - **Para a T033 (`docs/ASAAS.md`) e o README:** o `test_repositorio_nao_versiona_chave_nem_token_reais`
    lê todo arquivo versionado. Na documentação, escreva a chave como `ASAAS_API_KEY='...'` ou
    `'<chave do sandbox>'`, o prefixo da chave sem nada colado depois (ou com `...`), e o
    cabeçalho do webhook com `$WEBHOOK_TOKEN` ou `<token>`, nunca com um valor de exemplo.
    Rode `poetry run python manage.py test apps.pagamentos.tests.test_transversal` depois de
    escrever a documentação.
  - O `test_constants.py` varre todo `.py` de `apps/` e `config/` atrás do host de produção da
    Asaas: nunca escreva esse host em código, comentário ou teste. Em documentação `.md`, só
    como proibido (busca da T041).
  - O DRF acrescenta `head` ao mapa `actions` de um viewset na primeira requisição à rota;
    qualquer teste que liste métodos pelo resolver precisa filtrar por
    `get/post/put/patch/delete` (como `test_schema.py` e `test_transversal.py`).
  - `test_criar_cobranca.py` fixa `PAGAMENTOS_PERCENTUAL_PROFISSIONAL=80` com `override_settings`
    na classe, para o `.env` local não mudar o teste.
  - `dados_cobranca(consulta, /, **sobrescritos)`: para trocar o campo `consulta` do corpo, passe
    a consulta posicional e `consulta=` como sobrescrito.
  - **Docker Desktop**: se `docker compose up -d db` falhar com `dockerDesktopLinuxEngine ... cannot
    find the file`, abra o Docker Desktop e espere `docker info` responder.
  - **CRLF**: confira com `git ls-files --eol <arquivo>` (`i/lf w/lf`); não confie em
    `grep -cU $'\r'` no Bash desta ferramenta. Script Python que grava arquivo: `newline="\n"`.
  - **Contexto de exceção**: nunca levante a exceção da porta (nem o `GatewayError`) dentro de
    um `except` sem `from None`; preferível levantar fora, como em `services.py`.
  - `importar_settings` do core não recarrega `config.settings.test`; use
    `_importar_settings_de_teste` de `apps/pagamentos/tests/test_configuracao.py` se precisar.
  - `manage.py shell -c` não imprime nada neste ambiente; para conferir algo do Django, escreva
    um teste ou um script no scratchpad que chame `django.setup()` com
    `DJANGO_SETTINGS_MODULE=config.settings.test` e `load_env_file`.
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha. A suíte inteira leva cerca de 4 a 6 min. Nunca duas execuções ao mesmo tempo.
  - Próximos números livres: ADR **0040**, **E-033**, **M-045**.
  - **Remarcação de consulta cobrada** (M-041): a cobrança não acompanha a troca de
    profissional ou de data; o `docs/ASAAS.md` orienta cancelar a cobrança antes de remarcar.
- **Validação pelo quickstart (T039, 2026-12-14, Claude Code, sessão 7):** passos 1 a 6 com o
  mock, Docker Compose 2.39.2, das 13:40 às 13:49 (9 min, incluindo 6 min da suíte com
  cobertura). Nenhum passo falhou; nenhum erro novo.
  1. `ruff check` e `ruff format --check` limpos; `coverage run manage.py test`: **714 testes, OK
     em 364 s**, `coverage report` **99%** no TOTAL; `spectacular --validate --fail-on-warn` sem
     aviso (12 caminhos).
  2. `docker compose build web` em 28 s; `docker compose up --build -d` até o health 200 em
     **10 s**, com `Applying pagamentos.0001_initial... OK`. O `.env` local ganhou
     `ASAAS_WEBHOOK_TOKEN` gerado com `secrets.token_urlsafe(32)` e gravado sem exibir (o `.env`
     não é versionado; nenhuma outra linha mudou).
  3. Passos 2 a 5 por script com os `curl` do quickstart (conta da API própria, senha aleatória,
     nada exibido), em **39 s**: cobrança sem conta 409 com o motivo da conta; conta 201, repetida
     409, `DELETE` 405; cobrança 201 com `pendente`, `pix`, 80%, 79.99/20.00, vencimento
     `min(hoje+3, dia da consulta)`, link `.invalid`, `pay_mock_` e sem CPF; repetida 409; CPF
     `111.111.111-11` 400 com `CPF ou CNPJ inválido.` sem o valor; valores 9.99, 5000.01 e 10.001,
     forma `cartao` e campo a mais 400; sem `Authorization` 401. Webhook 200 → `paga` com a data
     de hoje; 5 repetições 200 sem mudar `atualizado_em`; sem cabeçalho, token errado, token no
     corpo e só JWT → 401 sem mudança; `PAYMENT_OVERDUE`, evento de outro tipo e `payment.id`
     desconhecido → 200 sem mudança; `{}` 400; não JSON 400 `parse_error`; 70 chamadas seguidas:
     70 × 200, 0 × 429. Lista `?situacao=paga` traz a cobrança; `DELETE` da paga 409; segunda
     consulta: cobrança 201, `DELETE` 204, busca `cancelada`, segundo `DELETE` 409, nova cobrança
     201, `DELETE` da consulta (004) 204 e a cobrança continua `pendente`.
     Observação: a única "falha" do script foi a comparação da mensagem do CPF pelo `print` do
     Python no console do Windows (cp1252 troca o `á`); conferida de novo dentro do Python, a
     mensagem é exatamente `CPF ou CNPJ inválido.`.
  4. SC-010 nos logs do contêiner: `grep -c 52998224725` → 0, `529.982.247-25` → 0, o token do
     webhook → 0; as 83 linhas de `api.pagamentos` só têm ids, tipo e resultado.
  5. Passo 6, `docker compose run --rm -e <variável> web python manage.py check`: `producao`,
     `sandbox` sem chave, token `curto` e percentual `100` → código 1, com a mensagem que nomeia
     a variável e sem repetir o valor.
  6. SC-001: o ciclo do `docs/ASAAS.md` levou 10 s de subida + 39 s de chamadas por script; uma
     pessoa copiando os blocos leva mais, mas os blocos são os mesmos do quickstart.
  - **Passo 7 (sandbox) pendente, da pessoa responsável**, pelo `docs/ASAAS.md`, seção "Sandbox
    da Asaas": exige login no sandbox; o fechamento pelo webhook exige o Render com o código da
    006, ou seja, depois do merge. Inclui conferir a faixa R$ 10,00 a R$ 5.000,00.
  - O serviço ficou no ar (`docker compose up -d`); contas da API `qs006_*` criadas no banco de
    desenvolvimento local pelo script.
- **Comandos para retomar:**

  ```bash
  git switch main && git pull --ff-only && git log --oneline -3
  curl -s https://lacrei-consultas-api.onrender.com/api/v1/health/   # 200 com o version do último merge (a primeira chamada leva ~50 s se o serviço dormiu)
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 722 testes, OK, exit=0
  ```
