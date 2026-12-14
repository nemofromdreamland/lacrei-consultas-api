# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-14 (décima sessão da 006; sétima e
  última de `/speckit-implement`, sessão 7 de 7: T033 a T041, mais T042 a T047).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** até o push (no primeiro push,
  `git push -u origin 006-asaas-mock`). `origin/main` sem commit novo desde a base da branch
  (`9d6270d`): rebase sem conflito. Último commit antes deste handoff: `33161bb`
  docs(readme): contagem final de testes da spec 006. Commits desta sessão, um por tarefa:
  `575fa1d` T033 · `1368e88` T034 · `7d64ab2` T035 · `c857769` T042 · `2cb0257` T036 ·
  `749854c` T037 · `a1665b9` T038 · `e2d8428` T039 · `6567b8e` T040 (convergência) ·
  `96837c0` T043 · `c79f974` T044 · `1cebc91` T045 · `da2b6fc` T046 · `9eab225` T047 ·
  `33161bb` contagem do README.
- **Concluído nesta sessão (IDs de tasks.md):** T033 a T047, todas `[X]`. Spec 006 completa no
  código e na documentação; falta só push, PR e o passo 7 do quickstart (sandbox).
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** com confirmação da pessoa responsável: push, PR (texto pronto: o que
  mudou, como testar por `curl`, Definição de Pronto) e `docs/ROADMAP.md` com 006 "em revisão" e
  o link do PR. Depois do merge: passo 7 do quickstart (sandbox, pela pessoa responsável, pelo
  `docs/ASAAS.md`, seção "Sandbox da Asaas"), incluindo conferir a faixa R$ 10,00 a R$ 5.000,00.
- **Estado de testes e lint:** suíte inteira com cobertura: **718 testes, OK, código de saída
  0** (224 s); `coverage report` **99%** no TOTAL (mínimo 70% no `fail_under`; o SC-002 pede
  85%). `ruff check` e `ruff format --check` limpos; `spectacular --validate --fail-on-warn` sem
  aviso; `makemigrations --check --dry-run` sem mudanças. Todos os arquivos tocados com
  `i/lf w/lf`. Busca de segredos (SC-007) no `git log -p origin/main..HEAD` e na árvore: só nomes
  de variável (`CHAVE_FICTICIA`, `TOKEN_WEBHOOK_TESTE`, `self._chave`) e o endereço de produção
  da Asaas só em `.md` que o cita como proibido (research R1.1, tasks.md).
- **Arquivos compartilhados alterados na spec (todos previstos no plan, commits separados):**
  `config/env.py` (T007), `config/settings/base.py` (T008, T011, T032), `config/settings/test.py`
  (T009), `.env.example` (T010), `config/urls.py` (T021). Nesta sessão: nenhum. Nada em
  `pyproject.toml`, `poetry.lock`, `docker*`, `Dockerfile`, `.github/**`, `apps/profissionais/`
  ou `apps/consultas/`.
- **Testes existentes alterados:** na spec, as mudanças autorizadas pelo FR-031 (`ROTAS_PUBLICAS`
  ganhou `webhook_asaas` na T026; contagem de operações protegidas 12 → 21 em `test_schema.py`).
  Nesta sessão, com autorização da pessoa responsável: o comentário acima de `ROTAS_PUBLICAS`
  (T042, só o comentário) e, na T047, os testes do gateway e dos serviços deixaram de citar
  `situacao_asaas` e `removida`. Testes novos: T044 (1), T045 (2), T047 (1).
- **Decisões tomadas nesta sessão (todas registradas):** M-037 (redirecionamento do `urlopen`
  repete a chave, sem mudar código); desvios da 006 em `docs/DECISOES_E_ERROS.md` (log do webhook
  só no serviço, resultado `desconhecida`, mensagem própria do corpo sem identificador, campo
  desconhecido → 400, mensagens dos filtros, schema, T042); E-029 (`UUIDEmTextoField`); M-038
  (`PUT` de conta no schema); regras do teste de segredos no ADR 0037. Do converge: prazo de 10 s
  vale por operação de rede, documentado no ADR 0033 e na M-039 sem mudar código; campos sem uso
  da porta removidos (T047). Nenhuma decisão pendente de ADR.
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
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036; a M-035 é o limite de corpo JSON).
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
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 718 testes, OK, exit=0
  ```
