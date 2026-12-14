# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-14 (nona sessão da 006; sexta de
  `/speckit-implement`, sessão 6 de 7: T029 a T032).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Último commit de
  código: `c878fd6` docs(config): descrição do schema cita o webhook da Asaas; depois dele, só o
  commit deste handoff. Commits desta sessão, um por tarefa:
  - `13382a6` T029 test(pagamentos): pedidos simultâneos de cobrança e de conta;
  - `08572e6` T030 test(pagamentos): sem rede, sem documento e sem segredos nas saídas;
  - `00bc967` T031 docs(pagamentos): schema OpenAPI das rotas de pagamentos;
  - `c878fd6` T032 docs(config): descrição do schema cita o webhook da Asaas (arquivo
    compartilhado, commit separado).
  - Sessões anteriores: T001 a T011 (`047b60c` a `f41f908`, handoff `060ab7f`); T012 a T015
    (`307e5b4` a `399a082`, handoff `94bd39b`); T016 a T019 (`cd9861b` a `f8b986c`, handoff
    `097c17d`); T020 a T024 (`57c957f` a `a91b058`, handoff `f74dde0`); T025 a T028
    (`eccfc6c` a `fc416dd`, handoff `5ab9d7d`).
- **Concluído nesta sessão (IDs de tasks.md):** T029 a T032. Phase 7 (concorrência e
  transversal) completa, com o Checkpoint conferido. Ao assumir: branch certa, sem upstream,
  árvore limpa, 697 testes OK (exit 0).
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** **T033** (sessão 7 do plano de sessões: T033 a T041, Phase 8 —
  documentação, ADRs 0033 a 0039, validação pelo quickstart, `/speckit-converge` e fechamento).
- **Estado de testes e lint:** suíte inteira com cobertura: **714 testes, OK, código de saída
  0**; `coverage report`: **99%** no TOTAL (mínimo 85%; `apps/pagamentos`: de 95% a 100% por arquivo). `apps.pagamentos apps.core`: 467.
  `ruff check` e `ruff format --check` limpos. `makemigrations --check --dry-run` sem mudanças.
  `spectacular --validate --fail-on-warn` sem aviso depois da T031 e da T032 (`schema.yml` está
  no `.gitignore`; não versionar). Todos os arquivos tocados com `i/lf w/lf`.
- **Arquivos compartilhados alterados nesta sessão:** só `config/settings/base.py` (T032, commit
  `c878fd6`): em `SPECTACULAR_SETTINGS["DESCRIPTION"]`, a frase das rotas sem token passou a
  citar o webhook da Asaas e o cabeçalho `asaas-access-token`, e entrou o parágrafo
  "**Pagamentos**" (mock padrão sem rede, sandbox opcional, 502 `payment_gateway_error`). Nada
  em `config/settings/{test,development,production}.py`, `config/urls.py`, `config/env.py`,
  `.env.example`, `pyproject.toml`, `poetry.lock`, `docker*`, `.github/**`,
  `apps/profissionais/`, `apps/consultas/` ou `apps/core/schema.py`.
- **Testes existentes alterados:** nenhum. `apps/core/tests/test_schema.py` só ganhou testes
  novos: a classe `SchemaDePagamentosTests` com os 6 da T031 e o da T032
  (`test_descricao_cita_o_webhook_entre_as_rotas_sem_token_de_acesso`), mais os imports de
  `apps.pagamentos`. A contagem `21` de operações protegidas e os testes da descrição ficaram
  iguais. Mudanças autorizadas fora do app na spec inteira (FR-031): `ROTAS_PUBLICAS` (T026) e a
  contagem 12 → 21 (T023, T024, T027, T028).
- **O que existe agora (para as próximas tarefas):**
  - `apps/pagamentos/tests/test_concorrencia.py` (T029): o 1º teste substitui
    `services._travar_consulta` por um dublê que conta as chegadas e libera um
    `threading.Event` quando a 2ª thread chega; o `GatewayMock.criar_cobranca` (com `autospec`)
    espera esse evento. O 3º teste prova que consultas diferentes não se bloqueiam com um
    `threading.Barrier(2)` dentro do gateway (se uma thread esperasse a outra, a barreira
    estouraria e o pedido viraria erro). Cada teste leva de 2 a 5 s (flush do
    `APITransactionTestCase`), sem espera estourada.
  - `apps/pagamentos/tests/test_transversal.py` (T030): 7 testes. O ciclo sem rede desliga
    `socket.create_connection`, `socket.getaddrinfo` e `socket.socket.connect` e confere no fim
    que nenhum foi chamado. O teste de segredos nos logs também passa pelo sandbox com `urlopen`
    substituído por um `HTTPError` com endereço, chave e corpo (502, nada disso no log). O
    teste do repositório usa `git ls-files` (`shutil.which("git")`, `# noqa: S603` justificado)
    e precisa do git (a CI roda com checkout).
  - Schema (T031): exemplos fictícios (valores dos contratos; CPF de teste `52998224725` só no
    exemplo do pedido de cobrança; link do mock em `.invalid`) na criação, busca e alteração de
    contas e na criação e busca de cobranças, em `apps/pagamentos/views.py`. As listas ficaram
    **sem** exemplo de propósito: o drf-spectacular embrulha o exemplo na paginação com o
    endereço de exemplo do DRF (`api.example.org/accounts`). `apps/core/schema.py` não mudou.
- **Decisões tomadas que ainda não viraram ADR:**
  - As do plan (R2 a R15, ADRs 0033 a 0039 previstos) e as das sessões anteriores (handoffs
    `097c17d`, `f74dde0` e `5ab9d7d`): busca do webhook por `asaas_id`, exceções fora do
    `except`, relógio depois da trava, `IntegrityError` por nome da restrição ou tipo, campo
    desconhecido → 400 nas rotas da API, `UUIDEmTextoField` (candidato a E-029), mensagens dos
    filtros, docstrings dos serializers no schema, lacuna do `PUT` de conta no schema (o
    componente `ContaRecebimentoRequest` marca `profissional` como obrigatório também no `PUT`,
    embora a API aceite sem ele).
  - **Continuam para a sessão 7, sem mudança nesta sessão** (decisão da pessoa responsável):
    o redirecionamento do `urlopen` (segue redirecionamentos e copia cabeçalhos, inclusive
    `access_token`; avaliar como M-0xx); a mensagem própria do corpo sem identificador
    (`Informe payment.id ou payment.externalReference.`, constante
    `MENSAGEM_PAGAMENTO_SEM_IDENTIFICADOR`); o resultado `desconhecida` no log de
    `aplicar_evento` (o contrato lista só `aplicado`/`ignorado` como resultado); o log do
    webhook só no serviço (a view não registra um segundo); o comentário acima de
    `ROTAS_PUBLICAS` em `apps/core/tests/test_autenticacao.py`, que ainda cita só health, token
    e documentação.
  - **Regras do teste de segredos do repositório (T030, para o ADR 0037 ou o
    `DECISOES_E_ERROS.md`):** chave da Asaas = o prefixo da chave seguido de 8 ou mais
    caracteres de chave, aceita só se tiver `ficticia`; cabeçalho do webhook seguido de 8 ou
    mais caracteres de token é recusado (`$WEBHOOK_TOKEN` e `<...>` passam); `ASAAS_API_KEY=`
    fora de testes só com vazio, `...`, `<...>` ou valor com `ficticia` (o `tasks.md` cita
    `ASAAS_API_KEY="chave-ficticia..."` ao descrever os testes).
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
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 714 testes, OK, exit=0
  ```
