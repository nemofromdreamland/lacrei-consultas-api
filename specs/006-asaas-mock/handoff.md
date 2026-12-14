# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-14 11:00 (sexta sessão da 006;
  terceira de `/speckit-implement`, sessão 3 de 7: T016 a T019).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Último commit de
  código: `f8b986c` feat(pagamentos): serviços da conta de recebimento; depois dele, só o commit
  deste handoff. Commits desta sessão, um por tarefa:
  - `cd9861b` T016 feat(pagamentos): cálculo da divisão e do vencimento;
  - `863c3e1` T017 feat(pagamentos): serviço de criação de cobrança com trava e referência;
  - `b48c523` T018 feat(pagamentos): serviços de cancelamento e de eventos do webhook;
  - `f8b986c` T019 feat(pagamentos): serviços da conta de recebimento.
  - Sessões anteriores: T001 a T011 (`047b60c` a `f41f908`, handoff `060ab7f`); T012 a T015
    (`307e5b4` a `399a082`, handoff `94bd39b`).
- **Concluído nesta sessão (IDs de tasks.md):** T016 a T019 (Phase 2, etapa 6). Com isso a
  Phase 2 (fundação) está completa. Ao assumir: branch certa, sem upstream, árvore limpa, 562
  testes OK (código de saída 0). O Docker Desktop estava fechado; foi aberto e o `db` subiu.
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** **T020** (Phase 3, US5: `apps/pagamentos/urls.py` com `SimpleRouter`
  vazio). Sessão 4 do plano de sessões: T020 a T024 (inclui `config/urls.py` na T021, arquivo
  compartilhado previsto no plan, em commit separado).
- **Estado de testes e lint:** suíte inteira com **611 testes, OK, código de saída 0** (rodada
  depois da T019; eram 562: +49 em `apps/pagamentos/tests/test_services.py`). `apps.pagamentos`
  sozinha: 107 testes. `ruff check` e `ruff format --check` limpos. `makemigrations --check
  --dry-run` sem mudanças. Todos os arquivos tocados com `i/lf w/lf`.
- **Arquivos compartilhados alterados nesta sessão:** nenhum. Nada em `config/**`, `.env.example`,
  `pyproject.toml`, `poetry.lock`, `docker*`, `.github/**`, `apps/core/`, `apps/profissionais/` ou
  `apps/consultas/` (só imports de lá). Nenhum teste existente mudou. Ainda faltam, nas próximas
  sessões: `config/urls.py` (T021) e `config/settings/base.py` (T032).
- **O que existe agora em `apps/pagamentos/services.py`** (para as views das próximas sessões):
  - `calcular_divisao(valor, percentual)` e `calcular_vencimento(inicio_consulta, agora)`, puras;
    `FUSO_VENCIMENTO = ZoneInfo("America/Sao_Paulo")`.
  - `criar_cobranca(dados, agora=None, gateway=None) -> Cobranca`: `dados` com `consulta`
    (instância **ou** UUID), `valor` (`Decimal`), `forma_pagamento`, `cpf_cnpj_pagador`. Consulta
    inexistente dentro do serviço → `ValidationError({"consulta": ["Consulta não encontrada."]})`
    (o serializer da T022 já deve recusar antes, como diz o contrato).
  - `cancelar_cobranca(cobranca_id, gateway=None) -> Cobranca`: inexistente → `NotFound` (404).
  - `aplicar_evento(evento, agora=None) -> str`: `evento` no formato do serializer da T026
    (`id`, `event`, `payment` com `id`, `externalReference` e as três datas como `date` ou texto
    `AAAA-MM-DD`). Devolve `"aplicado"`, `"ignorado"` ou `"desconhecida"`.
  - `cadastrar_conta(dados)` e `alterar_conta(conta, dados)`: `profissional` como instância ou
    UUID; `carteira` UUID.
  - Constantes: `MENSAGEM_*` (todas do `contracts/erros.md` e de `contracts/contas-recebimento.md`),
    `TRANSICOES_WEBHOOK`, `CAMPOS_DATA_PAGAMENTO`, `RESULTADO_*`, `RESTRICAO_COBRANCA_ATIVA`.
- **Decisões tomadas que ainda não viraram ADR:**
  - As 10 do plan (R2 a R15), previstas nos ADRs 0033 a 0039 (tabela do `plan.md`), e as das
    sessões anteriores (R4 conferida na T004; `GatewayError` descarta argumentos; detalhes do
    `CpfCnpjField` e do gateway do sandbox, descritos no handoff `94bd39b`: `trim_whitespace=False`,
    valores como número JSON de 2 casas, `quote(safe="")` no `DELETE`, 3xx → indisponível,
    `# noqa: S310` justificado).
  - **`aplicar_evento` busca só por `asaas_id` quando o evento traz `payment.id`**; a
    `externalReference` só é usada quando o `payment.id` falta (como diz a R9). Motivo: a órfã
    removida na nova tentativa (R7) tem a **mesma** referência da cobrança nova; se a busca caísse
    na referência, o `PAYMENT_DELETED` da órfã cancelaria a cobrança certa. Teste:
    `test_evento_de_orfa_com_a_mesma_referencia_nao_muda_a_cobranca`. Vale citar no ADR do webhook.
  - **`aplicar_evento` já registra o log do evento** (`api.pagamentos`, `info`):
    `evento_webhook evento=<id ou -> tipo=<event> cobranca=<id | desconhecida | -> resultado=<...>`
    (`-` quando o tipo não é tratado e a cobrança nem é procurada). A T026 manda a **view**
    registrar esse log, mas a view não sabe o id da cobrança; ao fazer a T026, não duplique: use
    o log do serviço (e anote no ADR) ou mude o serviço para devolver também o id. Tipo não
    tratado devolve `"ignorado"` sem abrir transação nem travar.
  - Falha da porta vira `GatewayError` levantada **fora** do `except` (o `except` só guarda o
    nome do tipo), então o 502 não tem `__context__` nem `__cause__`; os testes conferem. Mesmo
    padrão no 409 da corrida da conta. Log de falha: `consulta`/`cobranca`, `operacao`, `erro`
    (nome do tipo).
  - O relógio (`agora`) é lido **depois** da trava em `criar_cobranca` e `aplicar_evento` (E-018,
    como a 004). O gateway é obtido antes da trava (`obter_gateway()`; o prazo de 10 s do sandbox
    conta desde aí).
  - `IntegrityError` em `criar_cobranca`: só a restrição `cobranca_uma_ativa_por_consulta` (pelo
    `diag.constraint_name`) vira 409; qualquer outra sobe. Teste com um dublê que grava outra
    cobrança ativa por fora da trava: `test_restricao_do_banco_vira_409_de_cobranca_ativa`.
  - `IntegrityError` em `cadastrar_conta`: a unicidade vem do `OneToOneField` (nome gerado pelo
    PostgreSQL), então o serviço confere o tipo `psycopg.errors.UniqueViolation`; qualquer outra
    sobe. Teste com `mock.patch.object(services, "_tem_conta", return_value=False)`.
  - `cadastrar_conta` não trava a pessoa profissional (o tasks.md não pede); a corrida de duas
    contas fica com a restrição do banco (o teste de concorrência é da T031).
  - Testes extras além da lista do tasks.md (um comportamento cada):
    `test_restricao_do_banco_vira_409_de_cobranca_ativa`, `test_transicoes_sao_exatamente_as_do_fr_016`,
    `test_evento_de_orfa_com_a_mesma_referencia_nao_muda_a_cobranca`,
    `test_log_do_evento_tem_so_ids_tipo_e_resultado`, `test_corrida_na_unicidade_vira_o_mesmo_409`.
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas no topo do `tasks.md` continuam valendo.
  - **Docker Desktop**: se `docker compose up -d db` falhar com `dockerDesktopLinuxEngine ... cannot
    find the file`, o Docker Desktop está fechado; abra-o e espere `docker info` responder.
  - **CRLF de migration** (sessão 2): no Windows, `makemigrations` grava CRLF; normalize com
    `sed -i 's/\r$//' <arquivo>` e confira com `git ls-files --eol <arquivo>` (`i/lf w/lf`). Não
    confie em `grep -cU $'\r'` no Bash desta ferramenta. Arquivos escritos por script Python
    nesta sessão usaram `newline="\n"`.
  - **Contexto de exceção** (sessão 2): nunca levante a exceção da porta (nem o `GatewayError`)
    dentro de um `except` sem `from None`; preferível levantar fora, como em `services.py`.
  - **Possível melhoria (não registrada ainda; avaliar como M-0xx no fim da spec):** o `urlopen`
    padrão segue redirecionamentos e copia cabeçalhos, inclusive `access_token`. Fica para decidir
    no fim da spec; não mude sem decisão da pessoa responsável.
  - `test_constants.py` varre todo `.py` de `apps/` e `config/` atrás do host de produção da
    Asaas: nunca escreva esse host em código, comentário ou teste.
  - `importar_settings` do core não recarrega `config.settings.test`; use
    `_importar_settings_de_teste` de `apps/pagamentos/tests/test_configuracao.py` se precisar.
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha. A suíte inteira leva cerca de 3 min.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036; a M-035 é o limite de corpo JSON).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 611 testes, OK, exit=0
  ```
