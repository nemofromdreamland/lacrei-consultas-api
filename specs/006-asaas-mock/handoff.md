# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-14 (oitava sessão da 006; quinta de
  `/speckit-implement`, sessão 5 de 7: T025 a T028).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Último commit de
  código: `fc416dd` feat(pagamentos): cancelamento de cobrança; depois dele, só o commit deste
  handoff. Commits desta sessão, um por tarefa:
  - `eccfc6c` T025 feat(pagamentos): autenticação do webhook por token próprio;
  - `6f52c2b` T026 feat(pagamentos): webhook da Asaas com token e idempotência (com
    `"webhook_asaas"` em `ROTAS_PUBLICAS`, no mesmo commit);
  - `a2952c2` T027 feat(pagamentos): lista de cobranças com filtros;
  - `fc416dd` T028 feat(pagamentos): cancelamento de cobrança.
  - Sessões anteriores: T001 a T011 (`047b60c` a `f41f908`, handoff `060ab7f`); T012 a T015
    (`307e5b4` a `399a082`, handoff `94bd39b`); T016 a T019 (`cd9861b` a `f8b986c`, handoff
    `097c17d`); T020 a T024 (`57c957f` a `a91b058`, handoff `f74dde0`).
- **Concluído nesta sessão (IDs de tasks.md):** T025 a T028. Phase 5 (US2, webhook) e Phase 6
  (US3, lista e cancelamento) completas. Ao assumir: branch certa, sem upstream, árvore limpa,
  649 testes OK (exit 0).
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** **T029** (sessão 6 do plano de sessões: T029 a T032; a T032 mexe em
  `config/settings/base.py`, arquivo compartilhado previsto, em commit separado).
- **Estado de testes e lint:** suíte inteira com **697 testes, OK, código de saída 0** (rodada
  depois da T028; depois da T026 eram 676). `apps.pagamentos apps.core`: 450. `ruff check` e
  `ruff format --check` limpos. `makemigrations --check --dry-run` sem mudanças.
  `spectacular --validate --fail-on-warn` sem aviso depois da T026, da T027 e da T028
  (`schema.yml` está no `.gitignore`; não versionar). Todos os arquivos tocados com `i/lf w/lf`.
- **Arquivos compartilhados alterados nesta sessão:** nenhum. Fora do app, só as mudanças
  autorizadas pelo FR-031: `ROTAS_PUBLICAS` em `apps/core/tests/test_autenticacao.py` ganhou
  `"webhook_asaas"` (T026, mesmo commit da rota; o comentário acima da constante, que cita só
  health, token e documentação, ficou como estava, porque a autorização era só da constante) e
  `test_toda_operacao_protegida_declara_401_no_envelope` (`apps/core/tests/test_schema.py`) foi
  de `19` para `20` (T027) e para `21` (T028); continuou `19` na T026 (o webhook não tem
  `security`). Nada em `config/**`, `.env.example`, `pyproject.toml`, `poetry.lock`, `docker*`,
  `.github/**`, `apps/profissionais/` ou `apps/consultas/`. Ainda falta, nas próximas sessões:
  `config/settings/base.py` (T032).
- **O que existe agora (para as próximas tarefas):**
  - `apps/pagamentos/autenticacao.py`: `TokenWebhookAsaas` (lê só `HTTP_ASAAS_ACCESS_TOKEN`,
    `hmac.compare_digest` sempre chamado, mesmo com lados vazios; vazio, ausente ou diferente →
    `AuthenticationFailed`; `authenticate_header` = `Token realm="webhook"`). A constante do
    nome do cabeçalho chama `CABECALHO_DO_WEBHOOK`: o nome com `TOKEN` disparava o S105 do ruff.
  - `apps/pagamentos/serializers.py`: `PagamentoWebhookSerializer` e `EventoWebhookSerializer`
    (atributos em camelCase, as chaves da Asaas; o ruff não tem a regra N). Textos opcionais
    aceitam `null` e vazio (a Asaas manda `null`); datas só `AAAA-MM-DD`, também com `null`.
    Campo desconhecido é ignorado (sem o `RecusaCamposDesconhecidosMixin`).
  - `apps/pagamentos/views.py`: `WebhookAsaasView` (só `post`; `throttle_classes = []`;
    `Content-Length` acima de `DATA_UPLOAD_MAX_MEMORY_SIZE` → `RequestDataTooBig`, que o handler
    da 001 já põe no envelope 400 `bad_request` por ser `SuspiciousOperation`; `Content-Length`
    ilegível conta como 0, como no Django e no DRF). `CobrancaViewSet` agora com `list`
    (`-criado_em`, `id`; `FiltroPagamentos` + `FiltrosCobrancasSerializer`; `PaginacaoPadrao`)
    e `destroy` (`get_object` para o 404 e `cancelar_cobranca`, 204).
  - `apps/pagamentos/urls.py`: `path("webhooks/asaas/", ..., name="webhook_asaas")` antes das
    rotas do roteador.
  - Schema: o 200 do webhook é um `inline_serializer` `WebhookRecebido` (sem serializer só de
    documentação em `apps/core/schema.py`, que esta sessão não podia tocar).
- **Decisões tomadas que ainda não viraram ADR:**
  - As do plan (R2 a R15, ADRs 0033 a 0039 previstos) e as das sessões anteriores (handoffs
    `097c17d` e `f74dde0`: busca do webhook por `asaas_id`, exceções fora do `except`, relógio
    depois da trava, `IntegrityError` por nome da restrição ou tipo, campo desconhecido → 400 nas
    rotas da API, `UUIDEmTextoField` (candidato a E-029), mensagens dos filtros, docstrings dos
    serializers no schema, lacuna do `PUT` de conta no schema).
  - **Log do webhook (decisão da pessoa responsável nesta sessão):** a view **não** registra log
    próprio; vale só o de `aplicar_evento` (`evento_webhook evento=<id ou -> tipo=<tipo>
    cobranca=<id, desconhecida ou -> resultado=<aplicado, ignorado ou desconhecida>`). O tasks.md
    pedia um log `info` na view; registrar no ADR do webhook. Observação para o ADR: o serviço
    devolve e registra `desconhecida` como resultado, enquanto o contrato lista só
    `aplicado`/`ignorado` como resultados (e `desconhecida` como cobrança).
  - **Mensagem própria** do corpo sem identificador: `Informe payment.id ou
    payment.externalReference.`, em `payment.non_field_errors` (o contrato só diz 400
    `validation_error`). Constante `MENSAGEM_PAGAMENTO_SEM_IDENTIFICADOR` em `serializers.py`.
  - Ordem no webhook: autenticação (401) → tamanho declarado (400 `bad_request`) → tipo de
    conteúdo (415) e JSON (400 `parse_error`) → campos (400) → serviço. `GET` com token → 405;
    sem token, o 401 vem antes do 405 (a autenticação do DRF roda antes do método).
  - Testes extras além da lista do tasks.md (um comportamento cada):
    `test_busca_ignora_os_filtros_da_lista` (armadilha 7) em `test_buscar_listar.py`.
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas no topo do `tasks.md` continuam valendo.
  - `test_criar_cobranca.py` fixa `PAGAMENTOS_PERCENTUAL_PROFISSIONAL=80` com `override_settings`
    na classe (o serviço lê a configuração na chamada), para o `.env` local não mudar o teste.
  - `dados_cobranca(consulta, /, **sobrescritos)`: para trocar o campo `consulta` do corpo, passe
    a consulta posicional e `consulta=` como sobrescrito; um helper com parâmetro `consulta`
    nomeado engole o sobrescrito (foi o erro do primeiro rascunho da T024).
  - **Docker Desktop**: se `docker compose up -d db` falhar com `dockerDesktopLinuxEngine ... cannot
    find the file`, o Docker Desktop está fechado; abra-o e espere `docker info` responder.
  - **CRLF**: confira com `git ls-files --eol <arquivo>` (`i/lf w/lf`); não confie em
    `grep -cU $'\r'` no Bash desta ferramenta. Script Python que grava arquivo: `newline="\n"`.
  - **Contexto de exceção**: nunca levante a exceção da porta (nem o `GatewayError`) dentro de
    um `except` sem `from None`; preferível levantar fora, como em `services.py`.
  - **Possível melhoria (não registrada ainda; avaliar como M-0xx no fim da spec):** o `urlopen`
    padrão segue redirecionamentos e copia cabeçalhos, inclusive `access_token`. Não mude sem
    decisão da pessoa responsável (continua para a sessão 7).
  - `test_constants.py` varre todo `.py` de `apps/` e `config/` atrás do host de produção da
    Asaas: nunca escreva esse host em código, comentário ou teste.
  - `importar_settings` do core não recarrega `config.settings.test`; use
    `_importar_settings_de_teste` de `apps/pagamentos/tests/test_configuracao.py` se precisar.
  - `manage.py shell -c` não imprime nada neste ambiente (abre o console interativo e sai); para
    conferir algo do Django, escreva um teste ou rode a suíte.
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha. A suíte inteira leva cerca de 3 a 4 min. Nunca duas execuções ao mesmo tempo.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036; a M-035 é o limite de corpo JSON).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 697 testes, OK, exit=0
  ```
