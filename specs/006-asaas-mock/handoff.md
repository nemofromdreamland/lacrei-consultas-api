# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (quarta sessão da 006; primeira
  de `/speckit-implement`, sessão 1 de 7: T001 a T011).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Último commit de
  código: `f41f908` build(config): instala a app pagamentos; depois dele, só o commit deste
  handoff. Commits desta sessão, um por tarefa:
  - `047b60c` T001 docs(roadmap): spec 006 em implementação;
  - `a03386e` T002 feat(pagamentos): esqueleto da app;
  - `6f9bf01` T003 feat(core): erro 502 payment_gateway_error no envelope;
  - `e3b595e` T004 docs(pagamentos): confere o compose com cifrão e aspas simples no .env;
  - `a095604` T005 feat(pagamentos): constantes de valor, prazo e endereço do sandbox;
  - `2972e21` T006 test(pagamentos): utilitários de teste sem modelo;
  - `1c06bf6` T007 feat(config): .env aceita aspas simples e inteiro em faixa;
  - `a319e0a` T008 feat(config): variáveis da Asaas e percentual da divisão;
  - `e291d2f` T009 test(config): mock fixo e token de teste do webhook;
  - `142a281` T010 docs(config): variáveis da Asaas no .env.example;
  - `f41f908` T011 build(config): instala a app pagamentos.
- **Concluído nesta sessão (IDs de tasks.md):** T001 a T011 (Phase 1 inteira e a Phase 2 até a
  etapa 3, sem os modelos). Ao assumir: branch certa, sem upstream, árvore limpa, 494 testes OK
  (código de saída 0).
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** **T012** (modelos `ContaRecebimento` e `Cobranca`, migration
  `0001_initial` gerada com `makemigrations`, resto dos helpers de `apps/pagamentos/tests/utils.py`
  e `test_modelo.py`). Sessão 2 do plano de sessões: T012 a T015.
- **Estado de testes e lint:** suíte inteira com **520 testes, OK, código de saída 0** (rodada
  depois da T011; eram 494: +3 em `apps/core/tests/test_erros.py`, +7 em
  `apps/core/tests/test_configuracao.py`, +16 em `apps/pagamentos/tests/`). `ruff check` e
  `ruff format --check` limpos. `manage.py check` sem problemas, `makemigrations --check
  --dry-run` sem mudanças, `spectacular --validate --fail-on-warn` sem aviso (conferido na T003).
- **Arquivos compartilhados alterados nesta sessão (cada um em commit próprio, todos previstos no
  plan.md):** `config/env.py` (T007: `_tirar_aspas_simples` em `load_env_file` e
  `env_int_faixa`); `config/settings/base.py` (T008: bloco "Pagamentos" depois do CORS, com
  `ASAAS_AMBIENTE`, `ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN`, `PAGAMENTOS_PERCENTUAL_PROFISSIONAL`,
  importando `apps/pagamentos/constants.py`; T011: `"apps.pagamentos"` no fim de
  `INSTALLED_APPS`); `config/settings/test.py` (T009: mock fixo, chave vazia e token fictício de
  48 caracteres); `.env.example` (T010: seção "Pagamentos (spec 006)" com as 4 variáveis
  comentadas). Ainda faltam, nas próximas sessões: `config/settings/base.py` (T032, descrição do
  schema) e `config/urls.py` (T021).
- **Arquivos fora da app tocados (autorizados pela tarefa):** `apps/core/exceptions.py` e
  `apps/core/tests/urls_falha.py` (duas views de teste que levantam `GatewayError`), testes novos
  em `apps/core/tests/test_erros.py` e `apps/core/tests/test_configuracao.py`. Nenhum teste
  existente mudou; nada em `apps/profissionais/` nem `apps/consultas/`.
- **Decisões tomadas que ainda não viraram ADR:**
  - As 10 do plan (R2 a R15), previstas nos ADRs 0033 a 0039 (tabela do `plan.md`).
  - T004 confirmou a R4 sem mudança: o `docker compose` v2.39.2 tira exatamente um par de aspas
    simples em volta do valor inteiro e mantém o `$`; sem aspas ou com aspas duplas a chave chega
    vazia, com aviso. Tabela completa em `research.md`, R4, subseção "Conferência". Cabe no ADR
    da configuração (R4).
  - `GatewayError.__init__` aceita e descarta qualquer argumento (`super().__init__()` sem
    texto), para nenhum texto da Asaas chegar ao `exc.detail` nem ao envelope.
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas no topo do `tasks.md` continuam valendo.
  - **Nova:** `importar_settings` (`apps/core/tests/utils.py`) recarrega só
    `config.settings.base` e `config.settings.production`. Importar `config.settings.test` (ou
    `development`) por ele devolve o módulo em cache, sem reexecutar, e o teste passa sem testar
    nada. `apps/pagamentos/tests/test_configuracao.py` tem `_importar_settings_de_teste`, que
    tira e restaura também `config.settings.test` e `config.settings.development`; use-o se
    precisar de novo. O helper do core não foi mudado.
  - `apps/pagamentos/tests/test_configuracao.py` importa `PRODUCAO_COMPLETA` de
    `apps/core/tests/test_configuracao.py` (só o dicionário; nenhuma classe de teste, para não
    rodar testes do core duas vezes).
  - `apps/pagamentos/tests/test_constants.py` varre todo `.py` de `apps/` e `config/` atrás do
    host de produção da Asaas: nunca escreva esse host em código, nem em comentário ou teste
    (monte-o em partes, como o próprio teste faz).
  - No Git Bash, um script Python em heredoc com `newline="\\n"` quebra (`illegal newline
    value`) depois de abrir o arquivo para escrita e o deixa vazio; aconteceu uma vez com
    `apps/core/exceptions.py`, restaurado com `git checkout`. Use `newline="\n"`.
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036; a M-035 é o limite de corpo JSON).
  - Fontes da Asaas não lidas e o `$` das chaves: ver o handoff de `87c13ef` no histórico
    (`git show 87c13ef:specs/006-asaas-mock/handoff.md`).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 520 testes, OK, exit=0
  ```
