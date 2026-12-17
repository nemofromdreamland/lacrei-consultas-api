---

description: "Lista de tarefas da spec 006-asaas-mock"
---

# Tasks: Cobrança de consultas com divisão de valores (mock e sandbox da Asaas)

**Input**: documentos de design em `specs/006-asaas-mock/` ([spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/),
[quickstart.md](quickstart.md))

**Prerequisites**: constituição 1.2.0 e `/speckit-analyze` sem achados CRITICAL (constituição,
Fluxo de Desenvolvimento). Banco no ar (`docker compose up -d db`). Suíte verde ao começar (494
testes em 2026-12-11, commit `87c13ef`).

**Tests**: obrigatórios (constituição P2). Toda tarefa de código traz seus testes, um teste por
comportamento, com nome que descreve o comportamento, sempre contra PostgreSQL (nunca SQLite).
Datas relativas a `timezone.now()` nos testes de API; `agora` fixo nos testes de serviço.
**Nenhum teste chama a rede** (FR-022): o gateway é o mock fixo em `config/settings/test.py`;
falha e tempo esgotado são simulados com `mock.patch.object` nos métodos do gateway; o sandbox é
testado com `urllib.request.urlopen` substituído; o ciclo completo roda com
`socket.create_connection` e `socket.socket.connect` substituídos por uma função que falha.

**Organization**: setup → fundação (erro 502, configuração, modelos, campo de CPF/CNPJ, gateway,
serviços) → uma fase por história, na ordem da "Ordem sugerida de implementação" do
[plan.md](plan.md) (13 etapas): US5 (contas) → US1 (criar e buscar) → US2 (webhook) → US3 (lista
e cancelamento) → concorrência → transversal → US4 e documentação. A US4 (sandbox) é coberta na
fundação (T008, T014, T015) e fechada no `docs/ASAAS.md` (T033); o teste no sandbox real é da
pessoa responsável (quickstart, passo 7).

## Formato: `[ID] [P?] [Story] [compartilhado?] Descrição`

- **[P]**: não depende de nenhuma tarefa incompleta e toca arquivos que nenhuma outra tarefa
  aberta toca. Só um agente implementa por vez (AGENTS.md); o [P] só indica ordem livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[compartilhado]**: edita arquivo compartilhado. Nesta spec, **só** os cinco da tabela
  "Arquivos compartilhados" do plan.md: `config/env.py` (T007), `config/settings/base.py` (T008,
  T011, T032), `config/settings/test.py` (T009), `.env.example` (T010) e `config/urls.py` (T021).
  Cada um em **commit separado** do código de app e citado no handoff. `pyproject.toml`,
  `poetry.lock`, `config/settings/{development,production}.py`, `Dockerfile`,
  `docker-compose*.yml`, `docker/**` e `.github/workflows/**` **não** mudam; qualquer outro
  arquivo compartilhado exige confirmação.

## Regras que valem para todas as tarefas

- **Uma tarefa = um assunto = um commit** em Conventional Commits com escopo, usando a mensagem
  sugerida, com o rodapé `Co-Authored-By` do agente. Marque a tarefa como `[X]` neste arquivo no
  mesmo commit.
- **Antes de cada commit**: `poetry run ruff check .`, `poetry run ruff format --check .` e os
  testes da app alterada (`poetry run python manage.py test apps.pagamentos --noinput`; quando
  tocar `apps/core/` ou `config/`, também `apps.core`), com o banco no ar. **Todo commit deixa a
  suíte inteira verde**; rode a suíte inteira ao fim de cada fase, guardando a saída num arquivo e
  conferindo o código de saída do comando de teste (nunca `| grep` encadeado com `&&`, que mascara
  falha). Nunca duas execuções de teste ao mesmo tempo.
- **Dependências**: nenhuma nova. Cliente HTTP = `urllib.request`. `requests`, `httpx`, SDK da
  Asaas, `django-filter` e `validate-docbr` estão fora (plan.md, Dependências); qualquer pacote
  exige confirmação da pessoa responsável, perguntada antes.
- **Arquivos com LF** (conferir com `grep -cU $'\r' <arquivo>` no Git Bash, esperado 0).
- **Fora de escopo** (não implementar): cartão de crédito; Asaas de produção (`api.asaas.com`);
  parcelamento; assinaturas; notas fiscais; reembolso parcial; estorno pela API; criação de
  subconta; tabela de eventos do webhook; fila assíncrona; reconciliação periódica; cancelar a
  cobrança junto com a consulta; qualquer mudança em `apps/profissionais/` e `apps/consultas/`
  (rotas, regras, respostas, migrations); a melhoria **M-030**; página estática de CORS (007).
- **Proibido**: `raw()`, `extra()`, `cursor()`, SQL em string; `AllowAny` fora do webhook; ler
  `request.data` ou `request.query_params` sem serializer; `# noqa` sem justificativa; registrar
  em log CPF/CNPJ, nome, link de pagamento, chave, token, corpo, URL ou mensagem da Asaas;
  escrever a URL de produção da Asaas em qualquer arquivo de código; editar migration de outra
  app; colar ou pedir segredo real (chave e token de teste são fictícios e fixos).
- **Mudanças fora do app autorizadas** (FR-031): (1) `ROTAS_PUBLICAS` em
  `apps/core/tests/test_autenticacao.py` ganha `"webhook_asaas"` **no mesmo commit** da rota do
  webhook (T026, E-021); (2) o número de operações protegidas em
  `test_toda_operacao_protegida_declara_401_no_envelope` (`apps/core/tests/test_schema.py`, hoje
  `12`) cresce no mesmo commit de cada rota nova (T023: +5; T024: +2; T027: +1; T028: +1; total 21),
  porque o schema ganha as rotas novas. Nenhum outro teste existente muda (SC-009).
- Mensagens para pessoas em português do Brasil com linguagem neutra; códigos de erro em inglês;
  campos em português, como em [data-model.md](data-model.md). Mensagens próprias **exatamente**
  como em [contracts/](contracts/), guardadas em constantes de `apps/pagamentos/services.py` (ou
  `fields.py`/`serializers.py`, onde o contrato as usa).
- Logs pelo logger `api.pagamentos`, só com identificadores (cobrança, consulta, `asaas_id`, id do
  evento), tipo do evento, situação, operação, status HTTP e resultado (FR-028, R13).

## Armadilhas conhecidas (da pesquisa e das specs anteriores)

1. **401 que vira 403**: o DRF responde 403 quando a classe de autenticação não tem
   `authenticate_header`. `TokenWebhookAsaas.authenticate_header` devolve um texto fixo (ex.:
   `'Token realm="webhook"'`) para o 401 ficar 401.
2. **Webhook sem cabeçalho não pode passar**: com permissão aberta, uma classe de autenticação
   que devolve `None` deixaria a chamada seguir. `TokenWebhookAsaas.authenticate` **levanta**
   `AuthenticationFailed` sempre que o token falta, difere ou não está configurado; nunca devolve
   `None`.
3. **`HTTPError`/`URLError` carregam URL e às vezes corpo**: o gateway nunca formata a exceção
   original em log ou mensagem; registra só o nome da operação, o tipo da exceção e o status, e
   levanta a exceção da porta com `from None`.
4. **Prazo total de 10 s**: cada chamada ao `urlopen` recebe `timeout = max(1, prazo restante)`,
   medido com `time.monotonic()` desde o início do pedido da API; acabou o prazo antes de uma
   chamada → `GatewayTempoEsgotado` sem chamar.
5. **`select_for_update` com `select_related` trava as duas tabelas** (armadilha 3 da 004): a
   trava da consulta é `Consulta.objects.select_for_update().filter(pk=...)` **sem**
   `select_related`; a conta de recebimento e a pessoa profissional são lidas depois, sem trava.
6. **Ordem das travas** (R7): criar trava só a consulta; cancelar e o webhook travam só a
   cobrança. Nunca travar uma cobrança e depois uma consulta.
7. **Filtro só na lista**: o `get_object` do DRF também passa pelos `filter_backends`; o filtro
   devolve o queryset sem mudança quando `view.action != "list"` (armadilha da 003). Parâmetros
   vazios ignorados e repetidos → 400 pelas regras de `apps/core/parametros.py` (ADR 0025).
8. **Thread nos testes de concorrência**: `APITransactionTestCase`; cada thread com o próprio
   `APIClient`; `connection.close()` no `finally`; `threading.Barrier(2)`; o mock atrasado por um
   `threading.Event`, nunca `sleep`. Padrão de `apps/consultas/tests/test_concorrencia.py`.
9. **drf-spectacular e autenticação própria**: uma classe de autenticação sem extensão gera aviso
   e `--fail-on-warn` falha. O webhook usa `@extend_schema(auth=[])` (como o health em
   `apps/core/views.py`) e documenta o cabeçalho `asaas-access-token` como `OpenApiParameter` de
   cabeçalho obrigatório. **Não** criar esquema de segurança novo: o teste
   `test_rotas_protegidas_usam_o_esquema_bearer_jwt` exige que toda operação com `security` use
   só `jwtAuth`.
10. **Variáveis lidas na importação**: os testes de configuração usam o helper `_importar` de
    `apps/core/tests/test_configuracao.py` (importa o módulo de settings com o ambiente trocado),
    nunca `override_settings` para conferir a validação.
11. **Consultas no passado nos testes**: a API recusa; crie pelo ORM com `consulta_no_banco` de
    `apps/consultas/tests/utils.py`.
12. **Valores em reais**: sempre `Decimal` e cálculo em centavos inteiros
    (`int(valor * 100)`); nunca `float`.

---

## Phase 1: Setup

**Purpose**: status do roadmap e o esqueleto da app.

- [X] T001 Atualizar `docs/ROADMAP.md`: linha `006-asaas-mock` com status "em implementação" (coluna "Branch / PR" continua `` `006-asaas-mock` ``). Antes, confirmar que o `/speckit-analyze` rodou sem achados CRITICAL (registro no `handoff.md`); se não, PARAR e avisar.
  - Cobre: regra do `docs/ROADMAP.md` ("em implementação" ao começar o `/speckit-implement`).
  - Commit: `docs(roadmap): spec 006 em implementação`
- [X] T002 Criar o esqueleto da app: `apps/pagamentos/__init__.py` (vazio), `apps/pagamentos/apps.py` com `PagamentosConfig(AppConfig)` (`name = "apps.pagamentos"`, `verbose_name = "Pagamentos"`, `default_auto_field` igual ao das outras apps), `apps/pagamentos/migrations/__init__.py`, `apps/pagamentos/gateway/__init__.py` e `apps/pagamentos/tests/__init__.py` (vazios). Nada de modelo ainda.
  - Cobre: plan.md (Structure Decision). Verificação: suíte verde.
  - Commit: `feat(pagamentos): esqueleto da app`

**Checkpoint**: app criada, ainda não instalada.

---

## Phase 2: Foundational (erro 502, configuração, modelos, CPF/CNPJ, gateway, serviços)

**Purpose**: tudo o que as histórias usam. Etapas 1 a 6 da ordem sugerida do plan.md.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase.

### Etapa 1 — erro 502 no envelope

- [X] T003 Em `apps/core/exceptions.py`: acrescentar `"payment_gateway_error": "Não foi possível falar com o serviço de pagamentos. Tente novamente em alguns minutos."` à tabela `MENSAGENS` e criar `GatewayError(exceptions.APIException)` com `status_code = 502`, `default_code = "payment_gateway_error"`, `details` sempre `None` (ver [contracts/erros.md](contracts/erros.md), R15), ao lado do `ConflictError`. Testes em `apps/core/tests/test_erros.py`: `test_gateway_error_responde_502_no_envelope_com_payment_gateway_error` (view de teste que levanta `GatewayError`, como os testes existentes do `ConflictError`), `test_gateway_error_tem_details_nulo`, `test_gateway_error_nao_repete_mensagem_passada_ao_construtor` (mensagem da tabela, nunca o texto recebido). Conferir que `test_codes_do_envelope_sao_exatamente_os_de_mensagens` (`apps/core/tests/test_schema.py`) continua verde sem mudança e que `spectacular --validate --fail-on-warn` não avisa.
  - Cobre: FR-007 (envelope do 502), P4, R15.
  - Commit: `feat(core): erro 502 payment_gateway_error no envelope`

### Etapa 2 — configuração (arquivos compartilhados, um commit cada)

- [X] T004 **Conferência antes de mexer em `config/env.py`** (research.md R4): como o `docker compose` lê `$` e aspas simples num `env_file`, só com **chave fictícia** e sem subir contêiner. No scratchpad da sessão (fora do repositório), criar `teste.env` com as linhas `SEM_ASPAS=$aact_ficticia_123`, `ASPAS_SIMPLES='$aact_ficticia_123'`, `ASPAS_DUPLAS="$aact_ficticia_123"`, `DOLAR_DUPLO=$$aact_ficticia_123` e `ASPAS_NO_MEIO=abc'def'` e um `compose.yml` mínimo com um serviço `t` (`image: python:3.13-slim`, `env_file: teste.env`); rodar `docker compose -f <scratchpad>/compose.yml config` e anotar o valor que cada variável recebe e os avisos. Registrar o resultado (tabela entrada → valor, versão do `docker compose version`) numa subseção "Conferência" no fim de R4 de `specs/006-asaas-mock/research.md`. Se o compose **não** tirar exatamente um par de aspas simples em volta do valor inteiro, PARAR e perguntar antes do T007 (a decisão de R4 muda). Apagar os dois arquivos do scratchpad depois.
  - Cobre: R4 (armadilha do `$`), FR-027 (nenhum valor real).
  - Commit: `docs(pagamentos): confere o compose com cifrão e aspas simples no .env`
- [X] T005 [P] Criar `apps/pagamentos/constants.py` com `VALOR_MINIMO = Decimal("10.00")`, `VALOR_MAXIMO = Decimal("5000.00")`, `DIAS_ATE_VENCIMENTO = 3`, `PRAZO_ASAAS_SEGUNDOS = 10`, `ASAAS_URL_SANDBOX = "https://api-sandbox.asaas.com/v3"`, `AMBIENTES_ASAAS = ("mock", "sandbox")`, `PERCENTUAL_PADRAO = 80`, `PERCENTUAL_MINIMO = 1`, `PERCENTUAL_MAXIMO = 99`, `TOKEN_WEBHOOK_MINIMO = 32`, `TOKEN_WEBHOOK_MAXIMO = 255`, cada um com comentário de uma linha citando a fonte (R3, R4, R8, R12). Sem import de Django (as settings importam este módulo). Teste em `apps/pagamentos/tests/test_constants.py`: `test_url_do_asaas_e_so_a_do_sandbox` (a constante é a do sandbox e nenhum arquivo `.py` de `apps/` ou `config/` contém o host de produção fora de `api-sandbox.asaas.com`, com busca por `Path.rglob`; o host procurado é montado no teste, `"api" + ".asaas.com"`, para o próprio arquivo de teste não casar).
  - Cobre: FR-024, FR-004 (faixa), FR-008 (prazo), FR-037 (dias), R8.
  - Commit: `feat(pagamentos): constantes de valor, prazo e endereço do sandbox`
- [X] T006 [P] Criar `apps/pagamentos/tests/utils.py` só com o que não depende de modelo nem das settings novas: `CPFS_VALIDOS` (ex.: `"52998224725"`, `"529.982.247-25"`), `CNPJS_VALIDOS` (ex.: `"11222333000181"`, `"11.222.333/0001-81"`) e `CARTEIRA_TESTE` (UUID fixo fictício). O resto dos helpers entra em T012. Sem teste próprio (usado a partir de T012).
  - Commit: `test(pagamentos): utilitários de teste sem modelo`
- [X] T007 [compartilhado] Em `config/env.py`, conforme o resultado do T004: (a) `load_env_file` tira **um** par de aspas simples quando o valor (depois do `strip`) começa e termina com `'` e tem pelo menos 2 caracteres; o conteúdo entre as aspas fica literal (`$` incluído); aspas no meio ou só de um lado ficam como estão; aspas duplas não mudam de comportamento; (b) helper `env_int_faixa(name, default, *, minimo, maximo) -> int` que falha com `f"{name} deve ser um número inteiro de {minimo} a {maximo}."` (texto e vazio → padrão; texto não numérico → a mesma mensagem). Docstrings citando R4 da spec 006. Testes em `apps/core/tests/test_configuracao.py` (classe `EnvFileTests` e nova `EnvIntFaixaTests`): `test_load_env_file_tira_um_par_de_aspas_simples_e_mantem_cifrao`, `test_load_env_file_mantem_aspas_simples_no_meio_ou_de_um_lado`, `test_load_env_file_nao_muda_aspas_duplas`, `test_load_env_file_valor_so_com_duas_aspas_simples_fica_vazio`, `test_env_int_faixa_usa_padrao_quando_ausente_ou_vazio`, `test_env_int_faixa_aceita_os_limites`, `test_env_int_faixa_recusa_fora_da_faixa_e_texto_sem_repetir_valor`. Os testes existentes de `load_env_file` continuam iguais.
  - Cobre: R4 (aspas, percentual), FR-010 (faixa), FR-023 (mensagem sem valor).
  - Commit: `feat(config): .env aceita aspas simples e inteiro em faixa`
- [X] T008 [compartilhado] Em `config/settings/base.py`, depois das variáveis da spec 005 e antes de `SPECTACULAR_SETTINGS`, um bloco "Pagamentos (spec 006, research.md R4)" que importa as constantes de `apps/pagamentos/constants.py` e define: `ASAAS_AMBIENTE = env_str("ASAAS_AMBIENTE", "").strip() or "mock"`, fora de `AMBIENTES_ASAAS` → `ImproperlyConfigured("ASAAS_AMBIENTE inválido. Valores aceitos: mock, sandbox.")`; com `sandbox`, `require_env("ASAAS_API_KEY")`; `ASAAS_API_KEY = env_str("ASAAS_API_KEY", "").strip()`; `ASAAS_WEBHOOK_TOKEN = env_str("ASAAS_WEBHOOK_TOKEN", "").strip()`, que, se não vazio, tem de ter 32 a 255 caracteres e nenhum espaço (`any(c.isspace() ...)`), senão `ImproperlyConfigured("ASAAS_WEBHOOK_TOKEN deve ter de 32 a 255 caracteres, sem espaços.")`; `PAGAMENTOS_PERCENTUAL_PROFISSIONAL = env_int_faixa("PAGAMENTOS_PERCENTUAL_PROFISSIONAL", 80, minimo=1, maximo=99)`. **Não** mexer em `INSTALLED_APPS` nem na descrição do schema aqui (T011, T032). Testes em `apps/pagamentos/tests/test_configuracao.py` (usando o `_importar` de `apps/core/tests/test_configuracao.py`, armadilha 10): `test_ambiente_padrao_e_mock_sem_variaveis`, `test_ambiente_vazio_vale_mock`, `test_ambiente_invalido_falha_listando_valores_aceitos`, `test_sandbox_sem_chave_falha_nomeando_asaas_api_key` (também com chave só de espaços), `test_sandbox_com_chave_sobe`, `test_mock_ignora_chave_ausente`, `test_token_do_webhook_e_opcional`, `test_token_curto_longo_ou_com_espaco_falha_sem_repetir_valor` (31 e 256 caracteres, espaço no meio; o valor não aparece na mensagem), `test_token_de_32_e_255_caracteres_sobe`, `test_percentual_padrao_e_80`, `test_percentual_fora_de_1_a_99_falha_nomeando_a_variavel` (0, 100, `abc`), `test_settings_de_producao_sobem_sem_nenhuma_variavel_nova` (mesmas variáveis do teste de produção existente, sem as 4 novas).
  - Cobre: FR-010, FR-014, FR-022 (mock padrão), FR-023, US4-AS1, US4-AS2, R4; Restrições de Produção (nada obrigatório).
  - Commit: `feat(config): variáveis da Asaas e percentual da divisão`
- [X] T009 [compartilhado] Em `config/settings/test.py`: `ASAAS_AMBIENTE = "mock"` e `ASAAS_API_KEY = ""` fixos (um `.env` local com `sandbox` nunca liga a rede na suíte) e `ASAAS_WEBHOOK_TOKEN` com 48 caracteres fixos e evidentemente fictícios (ex.: `"token-de-teste-do-webhook-" + "x" * 22`), com comentário citando FR-022 e R4. Testes em `apps/pagamentos/tests/test_configuracao.py`: `test_settings_de_teste_fixam_o_mock_mesmo_com_sandbox_no_ambiente` (`_importar("config.settings.test", {"ASAAS_AMBIENTE": "sandbox", "ASAAS_API_KEY": "chave-ficticia"})` → `ASAAS_AMBIENTE == "mock"`), `test_settings_de_teste_tem_token_do_webhook_valido` (32 a 255, sem espaço).
  - Cobre: FR-022, SC-002 (sem rede), R14.
  - Commit: `test(config): mock fixo e token de teste do webhook`
- [X] T010 [compartilhado] Em `.env.example`, seção "Pagamentos (spec 006)" com as 4 variáveis **comentadas**, sem valor real: `# ASAAS_AMBIENTE=mock` (valores `mock` ou `sandbox`; nunca produção), `# ASAAS_API_KEY=` (só com `sandbox`; escrever entre aspas simples por causa do `$`: `ASAAS_API_KEY='...'`; nunca versionar), `# ASAAS_WEBHOOK_TOKEN=` (32 a 255 caracteres sem espaço; gerar com `python -c 'import secrets; print(secrets.token_urlsafe(32))'`; sem ele o webhook recusa tudo), `# PAGAMENTOS_PERCENTUAL_PROFISSIONAL=80` (1 a 99). Teste em `apps/pagamentos/tests/test_configuracao.py`: `test_env_example_documenta_as_variaveis_de_pagamento_sem_valor_real` (as 4 aparecem; nenhuma linha não comentada define `ASAAS_API_KEY` ou `ASAAS_WEBHOOK_TOKEN`; nenhum texto que comece com `$aact`).
  - Cobre: FR-027 (`.env.example` com valores fictícios), P3 (variáveis documentadas).
  - Commit: `docs(config): variáveis da Asaas no .env.example`

### Etapa 3 — app instalada, modelos e migration

- [X] T011 [compartilhado] Em `config/settings/base.py`, acrescentar `"apps.pagamentos"` ao fim de `INSTALLED_APPS` (depois de `"apps.consultas"`). Nada mais.
  - Cobre: plan.md (Arquivos compartilhados). Verificação: `poetry run python manage.py check` sem problemas; suíte verde.
  - Commit: `build(config): instala a app pagamentos`
- [X] T012 Criar `apps/pagamentos/models.py` conforme [data-model.md](data-model.md):
  - `SituacaoCobranca(TextChoices)`: `PENDENTE = "pendente"`, `PAGA = "paga"`, `VENCIDA = "vencida"`, `CANCELADA = "cancelada"`, `ESTORNADA = "estornada"` (rótulos em português); constante `SITUACOES_ATIVAS = (PENDENTE, PAGA)`. `FormaPagamento(TextChoices)`: `PIX = "pix"`, `BOLETO = "boleto"`.
  - `ContaRecebimento`: `id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`; `profissional = OneToOneField("profissionais.Profissional", on_delete=models.PROTECT, related_name="conta_recebimento")`; `carteira = UUIDField()`; `criado_em = DateTimeField(auto_now_add=True)`; `atualizado_em = DateTimeField(auto_now=True)`. `__str__` devolve só o `id`.
  - `Cobranca`: `id` UUID4 PK; `consulta = ForeignKey("consultas.Consulta", on_delete=models.PROTECT, related_name="cobrancas")`; `referencia = CharField(max_length=64, unique=True)`; `valor = DecimalField(max_digits=8, decimal_places=2)`; `forma_pagamento = CharField(max_length=10, choices=FormaPagamento.choices)`; `percentual_profissional = PositiveSmallIntegerField()`; `valor_profissional = DecimalField(max_digits=8, decimal_places=2)`; `valor_lacrei = DecimalField(max_digits=8, decimal_places=2)`; `carteira_profissional = UUIDField()`; `situacao = CharField(max_length=10, choices=SituacaoCobranca.choices, default=SituacaoCobranca.PENDENTE)`; `vencimento = DateField()`; `link_pagamento = URLField(max_length=500)`; `asaas_id = CharField(max_length=64, unique=True)`; `asaas_cliente_id = CharField(max_length=64)`; `data_pagamento = DateField(null=True, blank=True)`; `criado_em`, `atualizado_em`. Sem `Meta.ordering`. `__str__` devolve só o `id`. Nenhum campo de CPF, CNPJ, nome, chave, token ou cartão.
  - `Meta.constraints` com os nomes do data-model: `UniqueConstraint(fields=["consulta"], condition=Q(situacao__in=["pendente", "paga"]), name="cobranca_uma_ativa_por_consulta")`; `CheckConstraint(condition=Q(valor_profissional=F("valor") - F("valor_lacrei")) , name="cobranca_partes_somam_valor")` (ou forma equivalente que o PostgreSQL aceite, conferida em teste); `CheckConstraint(condition=Q(percentual_profissional__gte=1) & Q(percentual_profissional__lte=99), name="cobranca_percentual_entre_1_e_99")`; `CheckConstraint(condition=Q(valor__gt=0) & Q(valor_profissional__gte=0) & Q(valor_lacrei__gte=0), name="cobranca_valor_positivo")`. `Meta.indexes`: `Index(fields=["situacao", "criado_em"], name="cobranca_situacao_criado_idx")`.
  - Gerar `apps/pagamentos/migrations/0001_initial.py` com `poetry run python manage.py makemigrations pagamentos` (nunca à mão) e conferir `poetry run python manage.py makemigrations --check --dry-run` sem mudanças; nenhuma migration nova em `profissionais` ou `consultas`.
  - Completar `apps/pagamentos/tests/utils.py`: `TOKEN_WEBHOOK_TESTE = settings.ASAAS_WEBHOOK_TOKEN` (de T009), `URL_COBRANCAS = "/api/v1/cobrancas/"`, `URL_CONTAS = "/api/v1/contas-recebimento/"`, `URL_WEBHOOK = "/api/v1/webhooks/asaas/"`, `url_cobranca(id)`, `url_conta(id)`; `conta_no_banco(profissional=None, carteira=CARTEIRA_TESTE)`; `cobranca_no_banco(consulta=None, situacao="pendente", valor=Decimal("150.00"), percentual=80, **campos)` (calcula as partes, referência `"<consulta>.<n>"`, `asaas_id` e `asaas_cliente_id` únicos de mentira); `dados_cobranca(consulta, **sobrescritos)` (corpo válido do contrato, CPF de `CPFS_VALIDOS`); `evento(tipo, asaas_id=None, referencia=None, **pagamento)` (corpo do webhook no formato de R1.5); mixin `ClienteAutenticadoMixin` com usuário e token de acesso (padrão de `apps/consultas/tests/utils.py`).
  - Testes em `apps/pagamentos/tests/test_modelo.py` (`TestCase`): `test_ids_sao_uuid_gerados`, `test_cobranca_nova_e_pendente`, `test_banco_recusa_segunda_cobranca_pendente_ou_paga_da_mesma_consulta`, `test_banco_aceita_nova_cobranca_depois_de_vencida_cancelada_ou_estornada` (subTest por situação), `test_banco_recusa_partes_que_nao_somam_o_valor`, `test_banco_recusa_percentual_fora_de_1_a_99` (0 e 100), `test_banco_recusa_valor_zero_ou_parte_negativa`, `test_banco_recusa_referencia_ou_asaas_id_repetidos`, `test_banco_recusa_segunda_conta_da_mesma_pessoa_profissional`, `test_banco_recusa_apagar_consulta_com_cobranca` (`ProtectedError`), `test_banco_recusa_apagar_profissional_com_conta`, `test_str_nao_contem_dados_da_pessoa` (cobrança e conta), `test_nenhum_campo_guarda_documento` (nenhum nome de campo contém `cpf`, `cnpj` ou `documento`). `IntegrityError` sempre dentro de `transaction.atomic()`.
  - Cobre: FR-002 (restrição), FR-006, FR-011 (restrição), FR-033/FR-034 (OneToOne, PROTECT), data-model (restrições e índice).
  - Commit: `feat(pagamentos): modelos ContaRecebimento e Cobranca`

### Etapa 4 — CPF/CNPJ que nunca é guardado

- [X] T013 Criar `apps/pagamentos/fields.py` com `CpfCnpjField(serializers.CharField)`: `write_only=True`, `max_length=18`, sem `trim` silencioso de outros caracteres; aceita só dígitos e `.`, `-`, `/` (qualquer outro caractere, inclusive espaço interno, letra ou controle → erro); tira a pontuação; exige 11 (CPF) ou 14 (CNPJ) dígitos; recusa sequência de um dígito repetido; confere os dois dígitos verificadores (módulo 11, pesos de CPF e de CNPJ); devolve só os dígitos. Toda recusa usa a **mesma** mensagem fixa `MENSAGEM_CPF_CNPJ_INVALIDO = "CPF ou CNPJ inválido."`, nunca o valor. Type hints e docstring (R10). Testes em `apps/pagamentos/tests/test_fields.py`: `test_aceita_cpf_e_cnpj_validos_com_e_sem_pontuacao` (devolve só dígitos), `test_recusa_digito_verificador_errado` (CPF e CNPJ), `test_recusa_sequencia_repetida` (`111.111.111-11`, `00000000000000`), `test_recusa_tamanho_diferente_de_11_e_14`, `test_recusa_letra_espaco_interno_e_caractere_de_controle`, `test_mensagem_nunca_repete_o_valor` (para cada recusa, nem os dígitos nem o texto enviado aparecem em `str(erro.detail)`), `test_campo_e_so_de_escrita` (não aparece em `to_representation` de um serializer que o use).
  - Cobre: FR-032 (validação e mensagem sem valor), P3, P5, R10, edge case "CPF ou CNPJ inválido".
  - Commit: `feat(pagamentos): campo de CPF ou CNPJ com dígitos verificadores`

### Etapa 5 — porta, mock e sandbox

- [X] T014 Criar a porta e o mock:
  - `apps/pagamentos/gateway/porta.py`: dataclasses congeladas `PedidoCobranca` (`cliente_id: str`, `forma: str` (`"pix"`/`"boleto"`), `valor: Decimal`, `vencimento: date`, `referencia: str`, `carteira: uuid.UUID`, `valor_profissional: Decimal`) e `CobrancaRemota` (`id: str`, `situacao_asaas: str`, `link: str`, `removida: bool = False`); exceções `GatewayFalhou(Exception)` (base), `GatewayIndisponivel`, `GatewayTempoEsgotado`, `GatewayRecusou` (com atributo `status: int`) e `CobrancaRemotaInexistente`; classe abstrata `GatewayPagamentos(ABC)` com `criar_cliente(nome: str, documento: str) -> str`, `buscar_cobranca_por_referencia(referencia: str) -> CobrancaRemota | None`, `criar_cobranca(pedido: PedidoCobranca) -> CobrancaRemota`, `cancelar_cobranca(asaas_id: str) -> None`. Nenhum `__repr__` que inclua o documento (o documento só é argumento de `criar_cliente`, nunca atributo).
  - `apps/pagamentos/gateway/mock.py`: `GatewayMock(GatewayPagamentos)` **sem estado e sem rede** (R2): `criar_cliente` → `f"cus_mock_{uuid4().hex[:12]}"`; `buscar_cobranca_por_referencia` → `None`; `criar_cobranca` → `CobrancaRemota(id=f"pay_mock_{hex}", situacao_asaas="PENDING", link=f"https://pagamento.mock.invalid/i/{id}")`; `cancelar_cobranca` → `None`. Recusa como a Asaas recusaria o que a porta não aceita: forma fora de `pix`/`boleto` ou `valor_profissional >= valor` → `GatewayRecusou(status=400)`.
  - `apps/pagamentos/gateway/__init__.py`: `obter_gateway() -> GatewayPagamentos` que lê `settings.ASAAS_AMBIENTE` a cada chamada: `"mock"` → `GatewayMock()`; `"sandbox"` → `GatewayAsaasSandbox(settings.ASAAS_API_KEY)` (import local, criado em T015; até lá, `"sandbox"` levanta `ImproperlyConfigured`, substituído no T015).
  - Testes em `apps/pagamentos/tests/test_gateway_mock.py`: `test_criar_cliente_devolve_id_de_mock_novo_a_cada_chamada`, `test_criar_cobranca_devolve_pendente_com_link_em_dominio_reservado` (`.invalid`), `test_buscar_por_referencia_devolve_none`, `test_cancelar_confirma_sem_erro`, `test_mock_recusa_forma_ou_divisao_invalida`, `test_mock_nao_abre_conexao` (com `socket.create_connection` e `socket.socket.connect` substituídos por função que falha, as 4 operações passam), `test_obter_gateway_devolve_mock_nas_settings_de_teste`, `test_pedido_e_cobranca_remota_sao_imutaveis`.
  - Cobre: FR-022, FR-025, FR-026 (porta só traduz), R2, R14.
  - Commit: `feat(pagamentos): porta de pagamentos e gateway mock sem estado`
- [X] T015 Criar `apps/pagamentos/gateway/asaas.py` com `GatewayAsaasSandbox(GatewayPagamentos)` (R3, R7, R1):
  - Endereço base **só** `ASAAS_URL_SANDBOX` (constante; sem parâmetro de URL no construtor nem variável de ambiente); construtor recebe a chave e guarda o início do prazo (`time.monotonic()`) — uma instância por pedido da API (o serviço chama `obter_gateway()` uma vez por pedido); `_chamar(metodo, caminho, corpo=None, query=None) -> dict` com `urllib.request.Request`, cabeçalhos `access_token: <chave>`, `Content-Type: application/json`, `Accept: application/json`, `User-Agent: lacrei-consultas-api/<settings.APP_VERSION>`, `timeout` = prazo restante de `PRAZO_ASAAS_SEGUNDOS` com mínimo de 1 s (armadilha 4).
  - Tradução: `criar_cliente` → `POST /customers` com `{"name", "cpfCnpj", "notificationDisabled": true}` → `id`; `buscar_cobranca_por_referencia` → `GET /payments?externalReference=<ref>` (com `urllib.parse.urlencode`) → primeira não removida (`deleted` falso) ou `None`; `criar_cobranca` → `POST /payments` com `customer`, `billingType` (`pix`→`PIX`, `boleto`→`BOLETO`; nunca `UNDEFINED` nem `CREDIT_CARD`), `value` e `split[0].fixedValue` como número com 2 casas, `dueDate` `AAAA-MM-DD`, `externalReference`, `split: [{"walletId": str(carteira), "fixedValue": ...}]` → `CobrancaRemota(id, status, invoiceUrl)`; `cancelar_cobranca` → `DELETE /payments/{id}`; 404 → `CobrancaRemotaInexistente`.
  - Erros (armadilha 3): `HTTPError` 4xx → `GatewayRecusou(status)`; 5xx, `URLError`, `ConnectionError`, JSON ilegível ou sem o campo esperado → `GatewayIndisponivel`; `TimeoutError`/`socket.timeout` (inclusive dentro de `URLError.reason`) ou prazo esgotado → `GatewayTempoEsgotado`. Log `api.pagamentos` em `warning` só com operação, tipo da exceção e status; nunca URL, corpo, mensagem, chave ou documento.
  - `obter_gateway()` passa a devolver `GatewayAsaasSandbox` com `"sandbox"`.
  - Testes em `apps/pagamentos/tests/test_gateway_asaas.py`, **sempre** com `mock.patch("apps.pagamentos.gateway.asaas.urllib.request.urlopen")` (dublê que guarda o `Request` e o `timeout` e devolve um objeto com `read()`/`status`, ou levanta): `test_todas_as_chamadas_vao_para_o_endereco_do_sandbox`, `test_envia_access_token_user_agent_e_json`, `test_criar_cliente_envia_nome_documento_e_notificacao_desligada`, `test_criar_cobranca_envia_forma_valor_vencimento_referencia_e_split_de_valor_fixo` (sem `percentualValue`), `test_nunca_envia_undefined_nem_credit_card`, `test_buscar_por_referencia_usa_query_string_e_ignora_removidas`, `test_cancelar_usa_delete_e_404_vira_cobranca_inexistente`, `test_4xx_vira_recusa_com_status`, `test_5xx_url_error_e_json_ilegivel_viram_indisponivel`, `test_timeout_vira_tempo_esgotado`, `test_timeout_de_cada_chamada_e_o_que_resta_do_prazo_de_10_s` (relógio `time.monotonic` substituído), `test_prazo_esgotado_nao_chama_a_asaas`, `test_log_de_erro_nao_tem_url_corpo_chave_nem_documento` (`assertLogs("api.pagamentos")`), `test_obter_gateway_com_sandbox_devolve_o_gateway_da_asaas` (com `override_settings(ASAAS_AMBIENTE="sandbox", ASAAS_API_KEY="chave-ficticia")`, sem chamar nenhuma operação).
  - Cobre: FR-007 (mapeamento de erros), FR-008, FR-009 (`externalReference`), FR-010 (split), FR-024, FR-025, FR-027, US4-AS3, US4-AS4, R1, R3, R5, R7, SC-006 (prazo).
  - Commit: `feat(pagamentos): gateway do sandbox da Asaas com urllib e prazo de 10 s`

### Etapa 6 — serviços (sem HTTP)

- [X] T016 Em `apps/pagamentos/services.py` (type hints, docstrings), funções puras: `calcular_divisao(valor: Decimal, percentual: int) -> tuple[Decimal, Decimal]` em centavos inteiros (`parte = valor_centavos * percentual // 100`; resto para a Lacrei Saúde, FR-011) e `calcular_vencimento(inicio_consulta: datetime, agora: datetime) -> date` (`min(localdate(agora) + 3 dias, localdate(inicio_consulta))`, as duas em `America/Sao_Paulo`, nunca antes de `localdate(agora)`, FR-037, R12). Testes em `apps/pagamentos/tests/test_services.py` (`SimpleTestCase`): `test_divisao_soma_o_valor_ao_centavo` (laço de valores de 10,00 a 5.000,00 com passos que geram fração e percentuais 1, 33, 80, 99: SC-005), `test_divisao_arredonda_a_parte_profissional_para_baixo` (99,99 a 80% → 79,99 e 20,00), `test_divisao_com_valor_exato`, `test_vencimento_tres_dias_depois_do_pedido`, `test_vencimento_limitado_a_data_da_consulta`, `test_vencimento_no_mesmo_dia_quando_a_consulta_e_hoje`, `test_vencimento_usa_o_fuso_de_sao_paulo` (`agora` às 23:30 de Brasília = 02:30 UTC do dia seguinte).
  - Cobre: FR-011, FR-012 (valores), FR-037, SC-005, R5, R12.
  - Commit: `feat(pagamentos): cálculo da divisão e do vencimento`
- [X] T017 Em `apps/pagamentos/services.py`, `criar_cobranca(dados: dict[str, Any], agora: datetime | None = None, gateway: GatewayPagamentos | None = None) -> Cobranca` (data-model "Serviços", R7, contrato de erros): dentro de `transaction.atomic()`: trava a consulta (armadilha 5) → `cancelada` → `ConflictError({"consulta": [MENSAGEM_CONSULTA_CANCELADA_COBRANCA]})`; `inicio <= agora` → `ConflictError({"consulta": [MENSAGEM_CONSULTA_INICIADA_COBRANCA]})`; sem `ContaRecebimento` da pessoa profissional → `ConflictError({"consulta": [MENSAGEM_SEM_CONTA]})`; cobrança `pendente`/`paga` da consulta → `ConflictError({"consulta": [MENSAGEM_COBRANCA_ATIVA]})`; depois calcula divisão (percentual de `settings.PAGAMENTOS_PERCENTUAL_PROFISSIONAL`), vencimento e `referencia = f"{consulta.id}.{n}"` (`n` = cobranças locais da consulta + 1); chama a porta **nesta ordem**: `criar_cliente(nome_social_pessoa_atendida, documento)` → `buscar_cobranca_por_referencia(referencia)` → se achar, `cancelar_cobranca(órfã.id)` (`CobrancaRemotaInexistente` aqui é ignorada) → `criar_cobranca(pedido)`; só então `Cobranca.objects.create(...)` com percentual e carteira copiados. Qualquer `GatewayFalhou` → `GatewayError()` com nada gravado (`from None`), e log `warning` com id da consulta, operação e tipo do erro. `IntegrityError` da restrição parcial → o mesmo 409 de cobrança ativa. Log `info` "cobranca_criada" com ids da cobrança, da consulta e `asaas_id`. Mensagens exatamente como em [contracts/erros.md](contracts/erros.md). Testes em `apps/pagamentos/tests/test_services.py` (`TestCase`, `agora` fixo, gateway dublê que registra as chamadas): `test_cria_cobranca_pendente_com_divisao_vencimento_e_ids_da_asaas`, `test_chama_a_porta_na_ordem_cliente_busca_criacao`, `test_cliente_recebe_o_nome_social_da_pessoa_atendida`, `test_referencia_e_consulta_ponto_numero_e_cresce_depois_de_cancelada`, `test_orfa_de_tempo_esgotado_e_removida_antes_de_criar_de_novo`, `test_orfa_ja_removida_na_asaas_nao_impede_a_criacao`, `test_mesma_referencia_e_usada_na_nova_tentativa_depois_de_tempo_esgotado`, `test_consulta_cancelada_409_sem_chamar_a_porta`, `test_consulta_iniciada_409_sem_chamar_a_porta`, `test_sem_conta_de_recebimento_409_sem_chamar_a_porta`, `test_cobranca_ativa_409_sem_chamar_a_porta` (pendente e paga), `test_aceita_nova_depois_de_vencida_cancelada_ou_estornada`, `test_falha_recusa_ou_tempo_esgotado_viram_502_sem_gravar` (subTest por exceção e por operação que falha), `test_percentual_e_carteira_ficam_gravados_e_nao_mudam_com_a_configuracao` (`override_settings` depois), `test_log_nao_tem_documento_nome_nem_link`.
  - Cobre: FR-001 a FR-003, FR-006, FR-007, FR-009, FR-010, FR-026, FR-035, FR-037, R7, US1-AS3, US1-AS4, US1-AS7.
  - Commit: `feat(pagamentos): serviço de criação de cobrança com trava e referência`
- [X] T018 Em `apps/pagamentos/services.py`: `cancelar_cobranca(cobranca_id: uuid.UUID, gateway: GatewayPagamentos | None = None) -> Cobranca` (trava a cobrança; `paga` → `ConflictError({"non_field_errors": [MENSAGEM_CANCELAR_PAGA]})`; `cancelada`/`estornada` → `ConflictError({"non_field_errors": [MENSAGEM_JA_CANCELADA]})`; `pendente`/`vencida` → `cancelar_cobranca` da porta; `CobrancaRemotaInexistente` conta como cancelada (R6); outra falha → `GatewayError`, nada muda; grava `cancelada`) e `aplicar_evento(evento: dict[str, Any], agora: datetime | None = None) -> str` (acha a cobrança por `asaas_id`, senão por `referencia`; não achou → `"desconhecida"`; trava a linha; tabela de eventos de [contracts/webhook-asaas.md](contracts/webhook-asaas.md): `PAYMENT_RECEIVED`/`PAYMENT_CONFIRMED` de `pendente` ou `vencida` → `paga` com `data_pagamento` = `clientPaymentDate`, senão `paymentDate`, senão `confirmedDate`, senão `localdate(agora)`; `PAYMENT_OVERDUE` de `pendente` → `vencida`; `PAYMENT_DELETED` de `pendente` ou `vencida` → `cancelada`; `PAYMENT_REFUNDED` de `paga` → `estornada`; qualquer outra combinação ou tipo → `"ignorado"` sem gravar; transição feita → `"aplicado"`). Mapa de transições numa constante única (`TRANSICOES_WEBHOOK`), exatamente o FR-016 (com `vencida` → `cancelada`, decidido no analyze). Testes em `apps/pagamentos/tests/test_services.py`: `test_cancela_pendente_e_vencida_na_porta_e_grava_cancelada`, `test_cancelar_quando_a_asaas_ja_removeu_grava_cancelada`, `test_cancelar_paga_409_sem_chamar_a_porta`, `test_cancelar_cancelada_ou_estornada_409_sem_chamar_a_porta`, `test_falha_da_porta_no_cancelamento_vira_502_e_nada_muda`, `test_cancelar_cobranca_nao_toca_a_consulta`, `test_evento_aplica_cada_transicao_permitida` (subTest por linha da tabela), `test_evento_ignora_cada_transicao_nao_permitida` (matriz completa de 5 situações × 5 eventos menos as permitidas), `test_data_de_pagamento_segue_a_ordem_de_preferencia`, `test_data_de_pagamento_so_e_gravada_na_transicao_para_paga`, `test_mesmo_evento_cinco_vezes_muda_uma_vez` (SC-004 no serviço), `test_evento_fora_de_ordem_mantem_a_situacao_mais_avancada` (OVERDUE depois de paga), `test_evento_busca_por_referencia_sem_payment_id`, `test_evento_de_cobranca_desconhecida_devolve_desconhecida`, `test_evento_de_tipo_nao_tratado_devolve_ignorado`.
  - Cobre: FR-016, FR-017, FR-018, FR-036, R6, R9, SC-004, US2-AS1/2/4/6, US3-AS3/4.
  - Commit: `feat(pagamentos): serviços de cancelamento e de eventos do webhook`
- [X] T019 Em `apps/pagamentos/services.py`: `cadastrar_conta(dados: dict[str, Any]) -> ContaRecebimento` (pessoa profissional ativa, senão `ValidationError({"profissional": ["Pessoa profissional não encontrada ou inativa."]})`; já tem conta → `ConflictError({"profissional": [MENSAGEM_CONTA_REPETIDA]})`; `IntegrityError` da corrida → o mesmo 409) e `alterar_conta(conta: ContaRecebimento, dados: dict[str, Any]) -> ContaRecebimento` (só `carteira` muda; `profissional` diferente do atual → `ValidationError({"profissional": [MENSAGEM_PROFISSIONAL_IMUTAVEL]})`; conta de pessoa profissional inativa continua alterável). Mensagens exatamente como em [contracts/contas-recebimento.md](contracts/contas-recebimento.md). Testes em `apps/pagamentos/tests/test_services.py`: `test_cadastra_conta_de_pessoa_profissional_ativa`, `test_cadastrar_para_inativa_ou_inexistente_400`, `test_segunda_conta_409`, `test_altera_so_a_carteira`, `test_trocar_profissional_400`, `test_conta_de_pessoa_inativa_continua_alteravel`, `test_trocar_carteira_nao_muda_cobranca_ja_criada`.
  - Cobre: FR-033, FR-034, FR-006 (carteira gravada), US5-AS1 a AS4.
  - Commit: `feat(pagamentos): serviços da conta de recebimento`

**Checkpoint**: modelos, gateway e regras prontos e testados sem HTTP; suíte inteira verde.

---

## Phase 3: User Story 5 — Conta de recebimento (Priority: P1) 🎯 pré-requisito do MVP

**Goal**: registrar, buscar, listar e alterar a carteira da Asaas de uma pessoa profissional.

**Independent Test**: com token e uma pessoa profissional ativa, `POST`, `GET`, `PATCH` na conta;
a resposta da pessoa profissional na rota da 003 continua igual.

- [X] T020 [US5] Criar `apps/pagamentos/urls.py` com `SimpleRouter()` vazio e `urlpatterns = router.urls` (as rotas entram nas tarefas seguintes). Sem teste próprio; suíte verde.
  - Commit: `feat(pagamentos): roteador da app`
- [X] T021 [US5] [compartilhado] Em `config/urls.py`, acrescentar `path("api/v1/", include("apps.pagamentos.urls"))` depois do include de `apps.consultas.urls`. Nada mais.
  - Cobre: plan.md (Arquivos compartilhados). Verificação: suíte verde (nenhuma rota nova ainda).
  - Commit: `build(config): rotas da app pagamentos`
- [X] T022 [P] [US5] Criar `apps/pagamentos/filtros.py` com os serializers de filtro das listas (padrão de `apps/consultas/filtros.py` e `apps/core/parametros.py`, armadilha 7): `FiltrosContasSerializer` (`profissional`: UUID) e `FiltrosCobrancasSerializer` (`consulta`: UUID; `situacao`: `ChoiceField(SituacaoCobranca.choices)` com mensagem listando os valores) e o backend `FiltroPagamentos` que só age em `action == "list"`. Testes em `apps/pagamentos/tests/test_filtros.py` (`SimpleTestCase`): `test_filtros_aceitam_uuid_e_situacao_valida`, `test_uuid_invalido_e_situacao_fora_da_lista_sao_recusados`.
  - Cobre: FR-033 (lista com filtro), US3-AS2 (formato dos filtros).
  - Commit: `feat(pagamentos): filtros das listas de contas e cobranças`
- [X] T023 [US5] Criar `ContaRecebimentoSerializer` em `apps/pagamentos/serializers.py` (`profissional` UUID, `carteira` UUID com a mensagem `Informe a carteira da Asaas (walletId) no formato UUID.`, `criado_em`/`atualizado_em` só leitura; campo desconhecido → 400 em `non_field_errors` como na 004) e `ContaRecebimentoViewSet` em `apps/pagamentos/views.py` (`GenericViewSet` + mixins de lista, criação, busca e atualização; **sem** destroy → `DELETE` 405; `pagination_class` da 003; ordem `criado_em`, `id`; filtro `profissional`; `perform_create`/`perform_update` chamam os serviços do T019); registrar `contas-recebimento` no roteador. `@extend_schema` com 400, 401, 404, 409 (motivo de conta repetida em exemplo) e 415 no envelope, como as rotas da 004. Em `apps/core/tests/test_schema.py`, `test_toda_operacao_protegida_declara_401_no_envelope` passa de `12` para `17` (5 operações novas; autorizado pelo FR-031). Testes em `apps/pagamentos/tests/test_contas.py`: `test_cria_conta_201`, `test_segunda_conta_409_com_motivo`, `test_profissional_inexistente_ou_inativo_400`, `test_carteira_fora_do_formato_400`, `test_campo_desconhecido_400`, `test_busca_200_e_inexistente_404`, `test_lista_paginada_e_filtrada_por_profissional`, `test_filtro_repetido_400_e_vazio_ignorado`, `test_put_e_patch_alteram_a_carteira`, `test_trocar_profissional_400`, `test_delete_405`, `test_sem_token_401_em_todas_as_rotas`, `test_rota_da_003_continua_igual` (o `GET /api/v1/profissionais/<id>/` devolve exatamente as mesmas chaves de antes, sem conta). Conferir `spectacular --validate --fail-on-warn`.
  - Cobre: FR-020, FR-029, FR-033, FR-034, US5-AS1 a AS5, SC-009 (003 intacta).
  - Commit: `feat(pagamentos): rotas de contas de recebimento`

**Checkpoint**: US5 completa; suíte inteira verde.

---

## Phase 4: User Story 1 — Gerar e buscar a cobrança (Priority: P1) 🎯 MVP

**Goal**: pedir a cobrança de uma consulta com divisão, receber 201 e buscá-la.

**Independent Test**: com o mock, conta de recebimento e uma consulta agendada, `POST
/api/v1/cobrancas/` → 201 `pendente` com as partes e o link, sem CPF; `GET` pelo id → 200 igual.

- [X] T024 [US1] Em `apps/pagamentos/serializers.py`: `PedidoCobrancaSerializer` (`consulta`: UUID de consulta existente, senão `Consulta não encontrada.`; `valor`: `DecimalField(max_digits=8, decimal_places=2)` com faixa e mensagem `O valor deve ficar entre R$ 10,00 e R$ 5.000,00.`; `forma_pagamento`: `ChoiceField` padrão `pix` com mensagem `Forma de pagamento inválida. Use pix ou boleto.`; `cpf_cnpj_pagador`: `CpfCnpjField`; campo desconhecido → 400 em `non_field_errors`) e `CobrancaSerializer` só leitura com os campos de [contracts/cobrancas.md](contracts/cobrancas.md) (`id`, `consulta`, `valor`, `forma_pagamento`, `percentual_profissional`, `valor_profissional`, `valor_lacrei`, `carteira_profissional`, `situacao`, `vencimento`, `link_pagamento`, `asaas_id`, `data_pagamento`, `criado_em`, `atualizado_em`; **nunca** `asaas_cliente_id`, `referencia` nem documento). `CobrancaViewSet` em `apps/pagamentos/views.py` com criação e busca (`create` valida com o pedido, chama `criar_cobranca` e responde 201 com `CobrancaSerializer`); `PUT`/`PATCH` → 405; registrar `cobrancas` no roteador. `@extend_schema` com 400, 401, 404, 409 (os 4 motivos do contrato em exemplos), 415 e **502** no envelope. `test_toda_operacao_protegida_declara_401_no_envelope` passa de `17` para `19`. Testes em `apps/pagamentos/tests/test_criar_cobranca.py`: `test_cria_cobranca_201_com_divisao_vencimento_e_link` (corpo exato do contrato; partes somam o valor), `test_forma_padrao_e_pix_e_aceita_boleto`, `test_resposta_nao_tem_documento_cliente_nem_referencia`, `test_consulta_inexistente_400`, `test_valor_fora_da_faixa_ou_com_tres_casas_400` (9,99; 5000,01; 10,001; 0; -1), `test_forma_invalida_400` (`cartao`, `credit_card`, `undefined`), `test_cpf_cnpj_invalido_400_sem_repetir_o_valor`, `test_campo_a_mais_ou_a_menos_400`, `test_consulta_cancelada_409`, `test_consulta_iniciada_409`, `test_sem_conta_de_recebimento_409`, `test_cobranca_ativa_409_sem_nova_cobranca_na_porta` (`mock.patch.object(GatewayMock, "criar_cobranca")` conta 0 chamadas), `test_falha_recusa_e_tempo_esgotado_502_sem_gravar` (subTest com `side_effect` de cada exceção da porta; corpo do 502 sem nada da Asaas), `test_sem_token_401`, `test_agendar_consulta_continua_sem_criar_cobranca` (FR-001: `POST /api/v1/consultas/` não cria `Cobranca`). Em `apps/pagamentos/tests/test_buscar_listar.py`: `test_busca_200_com_os_mesmos_dados_da_criacao`, `test_busca_inexistente_ou_id_fora_do_formato_404`, `test_busca_sem_token_401`, `test_put_e_patch_405`. Conferir `spectacular --validate --fail-on-warn`.
  - Cobre: FR-001 a FR-007, FR-012, FR-020, FR-029, FR-032, FR-035, FR-037; US1-AS1 a AS7; SC-005.
  - Commit: `feat(pagamentos): rotas para criar e buscar cobranças`

**Checkpoint**: MVP — conta + cobrança com divisão pela API, com o mock.

---

## Phase 5: User Story 2 — Webhook da Asaas (Priority: P1)

**Goal**: receber o aviso da Asaas, conferir o token e atualizar a situação, de forma idempotente.

**Independent Test**: criar uma cobrança; `POST /api/v1/webhooks/asaas/` com o token e
`PAYMENT_RECEIVED` → 200 e a cobrança `paga`; repetir 5 vezes → nada muda.

- [X] T025 [US2] Criar `apps/pagamentos/autenticacao.py` com `TokenWebhookAsaas(BaseAuthentication)` (R9, armadilhas 1 e 2): lê só `request.META.get("HTTP_ASAAS_ACCESS_TOKEN")`; token configurado vazio, cabeçalho ausente ou diferente → `AuthenticationFailed` (código `authentication_failed`); comparação com `hmac.compare_digest` sobre bytes UTF-8; em sucesso devolve `(AnonymousUser(), None)`; `authenticate_header` devolve texto fixo; nunca registra o valor recebido. Testes em `apps/pagamentos/tests/test_autenticacao_webhook.py` (`SimpleTestCase` com `APIRequestFactory`): `test_token_correto_autentica`, `test_sem_cabecalho_token_errado_ou_sem_token_configurado_falham`, `test_usa_comparacao_em_tempo_constante` (`mock.patch("apps.pagamentos.autenticacao.hmac.compare_digest")` chamado), `test_nao_le_authorization_corpo_nem_query_string`, `test_authenticate_header_definido`.
  - Cobre: FR-013, FR-014 (uso), P3, R9.
  - Commit: `feat(pagamentos): autenticação do webhook por token próprio`
- [X] T026 [US2] Criar o webhook **e** a mudança autorizada de `ROTAS_PUBLICAS`, **no mesmo commit** (E-021): `EventoWebhookSerializer` em `apps/pagamentos/serializers.py` (lê só `id` opcional até 100, `event` obrigatório até 100, `payment` com `id` e `externalReference` até 100, um dos dois obrigatório, e as três datas `AAAA-MM-DD` opcionais; textos com `SanitizedCharField`; o resto do corpo ignorado, sem erro de campo desconhecido); `WebhookAsaasView(APIView)` em `apps/pagamentos/views.py` com `authentication_classes = [TokenWebhookAsaas]`, `permission_classes = [AllowAny]` (exceção do webhook na P3/AGENTS.md), `throttle_classes = []` (FR-019), só `post`, que **antes de ler `request.data`** confere `int(request.META.get("CONTENT_LENGTH") or 0) > settings.DATA_UPLOAD_MAX_MEMORY_SIZE` e, se passar, levanta `django.core.exceptions.RequestDataTooBig` (o `handler400` da 001 responde 400 `bad_request` no envelope; se esse caminho não der o envelope em teste, usar uma `APIException` 400 com código `bad_request`), achado H1 do analyze, porque o limite do Django não vale para JSON lido pelo DRF; depois valida o corpo, chama `aplicar_evento` e responde 200 `{"recebido": true}`; log `info` com id do evento, tipo, id da cobrança ou `desconhecida` e resultado. Rota `path("webhooks/asaas/", WebhookAsaasView.as_view(), name="webhook_asaas")` em `apps/pagamentos/urls.py`. `@extend_schema(auth=[])` com o cabeçalho `asaas-access-token` como `OpenApiParameter` obrigatório, 200, 400, 401 (`authentication_failed`), 415 e 500 no envelope (armadilha 9). **Em `apps/core/tests/test_autenticacao.py`, `ROTAS_PUBLICAS` ganha `"webhook_asaas"`** (única mudança nesse arquivo). Testes em `apps/pagamentos/tests/test_webhook.py`: `test_pagamento_recebido_ou_confirmado_marca_paga_com_data` (US2-AS1), `test_vencimento_e_estorno_aplicam_a_transicao` (US2-AS6), `test_remocao_cancela_pendente_e_vencida`, `test_mesmo_evento_cinco_vezes_uma_mudanca` (SC-004: `atualizado_em` e `data_pagamento` iguais depois da 1ª), `test_fora_de_ordem_200_sem_mudanca`, `test_cobranca_desconhecida_ou_tipo_nao_tratado_200_sem_mudanca` (log só com tipo e "ignorado"), `test_corpo_sem_campos_minimos_400`, `test_corpo_que_nao_e_json_400_parse_error`, `test_data_fora_do_formato_400`, `test_texto_com_html_ou_controle_400`, `test_campos_desconhecidos_sao_ignorados`, os **5 casos de SC-003**, cada um um teste que confere 401 `authentication_failed` no envelope **e** a cobrança intacta: `test_sem_cabecalho_401`, `test_token_errado_401`, `test_token_no_corpo_ou_na_query_string_401`, `test_so_jwt_valido_401` (US2-AS7), `test_sem_token_configurado_401` (`override_settings(ASAAS_WEBHOOK_TOKEN="")`, mesmo com o cabeçalho), mais `test_nao_conta_no_limite_anonimo` (padrão de `apps/core/tests/test_limites.py`: LocMemCache e taxa anônima baixa por `mock.patch.object`; acima da taxa continua 200), `test_corpo_acima_do_limite_400_bad_request_sem_processar` (`override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=1024)` e corpo JSON válido de 2 KB: 400 `bad_request` e a cobrança intacta), `test_corpo_grande_sem_token_401` (a autenticação vem antes do limite), `test_get_405`, `test_content_type_nao_json_415`, `test_log_sem_token_corpo_nem_link`. Conferir `spectacular --validate --fail-on-warn`; `test_toda_operacao_protegida_declara_401_no_envelope` continua `19` (o webhook não tem `security`).
  - Cobre: FR-013, FR-015 a FR-019, FR-028, FR-029, FR-031 (`ROTAS_PUBLICAS`); US2-AS1 a AS7; SC-003, SC-004; edge cases "fora de ordem", "reenvio em fila", "token não configurado", "corpo grande".
  - Commit: `feat(pagamentos): webhook da Asaas com token e idempotência`

**Checkpoint**: ciclo pagar pelo webhook completo; `test_so_as_rotas_previstas_na_p3_sao_publicas` verde no mesmo commit.

---

## Phase 6: User Story 3 — Acompanhar e cancelar cobranças (Priority: P2)

**Goal**: listar com filtros e cancelar a cobrança pela rota própria.

**Independent Test**: duas cobranças, uma paga pelo webhook; `?situacao=paga` traz só ela;
`DELETE` da pendente → 204 e `cancelada`; `DELETE` da paga → 409.

- [X] T027 [US3] Lista em `CobrancaViewSet` (`apps/pagamentos/views.py`): paginação da 003, ordem `-criado_em`, `id`, filtros `consulta` e `situacao` pelo backend do T022; `@extend_schema` com filtros, ordem, paginação e o 400 de parâmetro repetido (como as listas da 004). `test_toda_operacao_protegida_declara_401_no_envelope` passa de `19` para `20`. Testes em `apps/pagamentos/tests/test_buscar_listar.py`: `test_lista_paginada_no_formato_da_003_e_004`, `test_ordem_mais_recente_primeiro`, `test_filtra_por_consulta_e_por_situacao`, `test_filtro_invalido_ou_repetido_400_e_vazio_ignorado`, `test_cancelada_aparece_na_lista_e_na_busca`, `test_pagina_inexistente_404`, `test_lista_sem_token_401`, `test_lista_nao_tem_documento_cliente_nem_referencia`.
  - Cobre: FR-020, FR-029, US3-AS1, US3-AS2.
  - Commit: `feat(pagamentos): lista de cobranças com filtros`
- [X] T028 [US3] Cancelamento em `CobrancaViewSet.destroy` (`apps/pagamentos/views.py`): chama `cancelar_cobranca` e responde 204 sem corpo; `@extend_schema` com 401, 404, 409 (os 2 motivos de cancelamento) e 502. `test_toda_operacao_protegida_declara_401_no_envelope` passa de `20` para `21`. Testes em `apps/pagamentos/tests/test_cancelar_cobranca.py`: `test_cancela_pendente_204_e_busca_mostra_cancelada`, `test_cancela_vencida_204`, `test_asaas_ja_removida_204` (`side_effect=CobrancaRemotaInexistente`), `test_paga_409_sem_chamar_a_porta`, `test_cancelada_ou_estornada_409_sem_chamar_a_porta`, `test_falha_da_porta_502_e_nada_muda`, `test_inexistente_404`, `test_sem_token_401`, `test_nova_cobranca_aceita_depois_de_cancelar`, `test_cancelar_a_cobranca_nao_toca_a_consulta`, `test_delete_da_consulta_da_004_continua_igual_e_nao_toca_a_cobranca` (FR-021: 204 da 004, cobrança com a mesma situação), `test_webhook_deleted_depois_do_cancelamento_e_ignorado`.
  - Cobre: FR-021, FR-036, US3-AS3, US3-AS4, SC-009 (004 intacta), R6, edge case "consulta cancelada com cobrança ativa".
  - Commit: `feat(pagamentos): cancelamento de cobrança`

**Checkpoint**: US3 completa; suíte inteira verde.

---

## Phase 7: Concorrência e transversal (etapas 11 e 12)

- [X] T029 Criar `apps/pagamentos/tests/test_concorrencia.py` (`APITransactionTestCase`, armadilha 8): `test_dois_pedidos_ao_mesmo_tempo_para_a_mesma_consulta_um_201_e_um_409` (2 threads, `GatewayMock.criar_cobranca` envolvido por um dublê que espera um `threading.Event` liberado depois que a 2ª thread chegou à trava; resultado `[201, 409]` em qualquer ordem; **uma** chamada a `criar_cobranca`; uma `Cobranca` no banco), `test_duas_contas_ao_mesmo_tempo_para_a_mesma_pessoa_profissional_um_201_e_um_409`, `test_pedidos_para_consultas_diferentes_nao_se_bloqueiam` (dois 201).
  - Cobre: FR-002, edge case "pedido repetido ao mesmo tempo", R7, data-model (corrida da conta).
  - Commit: `test(pagamentos): pedidos simultâneos de cobrança e de conta`
- [X] T030 Criar `apps/pagamentos/tests/test_transversal.py`:
  - **Sem rede** (FR-022, SC-002): classe com `setUp` que substitui `socket.create_connection`, `socket.socket.connect` e `socket.getaddrinfo` por função que falha; `test_ciclo_completo_sem_rede` (conta → cobrança → webhook pago → lista → nova consulta → cobrança → cancelar), `test_obter_gateway_e_o_mock_mesmo_com_sandbox_no_ambiente` (`mock.patch.dict(os.environ, {"ASAAS_AMBIENTE": "sandbox"})` → `GatewayMock`).
  - **SC-010**: `test_documento_nao_fica_no_banco_na_resposta_nem_no_log` — cria cobranças com um CPF e um CNPJ (com e sem pontuação), captura `assertLogs("api", "DEBUG")` e o log de acesso, e procura os dígitos e a forma pontuada: (1) em todas as colunas de texto de todas as linhas de `ContaRecebimento` e `Cobranca` (via `model._meta.fields` e `values_list`, ORM só); (2) no corpo de toda resposta (criação, busca, lista, erro de validação e 409); (3) em todas as mensagens de log. Também com o pedido recusado (409 e 502).
  - **SC-007/FR-027**: `test_logs_nao_tem_chave_token_link_nem_url_da_asaas` (fluxo com `override_settings(ASAAS_WEBHOOK_TOKEN=..., ASAAS_API_KEY="chave-ficticia-...")`, inclusive falha simulada do gateway: nenhum log contém o token, a chave, `pagamento.mock.invalid`, `asaas.com` nem `cus_`); `test_repositorio_nao_versiona_chave_nem_token_reais` (`git ls-files` + leitura dos arquivos de texto: nenhum `$aact`, nenhum `asaas-access-token:` seguido de valor, nenhum `ASAAS_API_KEY=` com valor fora de testes e docs com placeholder `<...>`).
  - **FR-028**: `test_logs_de_pagamento_saem_em_json_com_request_id` (formatter da 002).
  - **SC-009**: `test_nenhuma_rota_das_specs_001_a_004_mudou` — a lista de nomes de rota e métodos fora de `apps.pagamentos` é exatamente a de antes (escrita no teste).
  - Cobre: FR-022, FR-027, FR-028, SC-002, SC-007, SC-009, SC-010, R13, R14.
  - Commit: `test(pagamentos): sem rede, sem documento e sem segredos nas saídas`
- [X] T031 Schema OpenAPI das rotas de pagamentos (`apps/pagamentos/views.py` e, se preciso, serializers só de documentação em `apps/core/schema.py`): conferir que todas as operações novas têm exemplos com valores fictícios (CPF de teste, carteira do contrato, sem token), o 502 `payment_gateway_error` na criação e no cancelamento, os motivos de 409 com os textos exatos das constantes, e o webhook sem `security`, com o cabeçalho documentado. Testes novos em `apps/core/tests/test_schema.py` (sem mudar os existentes): `test_rotas_de_cobrancas_descrevem_os_motivos_do_409`, `test_rotas_de_contas_descrevem_o_409`, `test_criar_e_cancelar_cobranca_declaram_502_no_envelope`, `test_lista_de_cobrancas_descreve_filtros_ordem_e_paginacao`, `test_webhook_sem_seguranca_com_cabecalho_do_token_obrigatorio`, `test_pedido_de_cobranca_documenta_cpf_cnpj_so_de_escrita`. Verificação: `poetry run python manage.py spectacular --validate --fail-on-warn --file schema.yml` sem aviso (apagar o `schema.yml` gerado se não for versionado).
  - Cobre: FR-029, P7 (schema), SC-002.
  - Commit: `docs(pagamentos): schema OpenAPI das rotas de pagamentos`
- [X] T032 [compartilhado] Em `config/settings/base.py`, `SPECTACULAR_SETTINGS["DESCRIPTION"]`: a frase "Só o health, as rotas de token e esta documentação dispensam token." passa a citar o webhook da Asaas, que usa o próprio token no cabeçalho `asaas-access-token`; e um parágrafo curto "**Pagamentos**" (mock padrão, sandbox opcional, 502 `payment_gateway_error`). Teste novo em `apps/core/tests/test_schema.py`: `test_descricao_cita_o_webhook_entre_as_rotas_sem_token_de_acesso`. Os testes existentes da descrição continuam iguais.
  - Cobre: FR-029, plan.md (descrição do schema).
  - Commit: `docs(config): descrição do schema cita o webhook da Asaas`

**Checkpoint**: suíte inteira verde, cobertura ≥ 85% (`poetry run coverage run manage.py test --noinput && poetry run coverage report`), schema sem aviso.

---

## Phase 8: User Story 4 e documentação (etapa 13)

**Goal**: o sandbox fica utilizável pela pessoa responsável e tudo documentado para quem chega depois.

- [X] T033 [US4] Criar `docs/ASAAS.md` (FR-030, SC-001): o que é a porta e as duas implementações; o mock (padrão, sem rede, ids `pay_mock_`, link `.invalid`); as 4 variáveis com padrão e regra; a divisão por valor fixo (80% padrão, arredondamento, `valor_lacrei` bruto, taxa da Asaas sai da parte da Lacrei Saúde); o ciclo completo com o mock por `curl` copiado do [quickstart.md](quickstart.md) (passos 2 a 5), feito em até 10 min; como gerar o token do webhook sem exibi-lo; o sandbox passo a passo para a pessoa responsável, **um passo por bloco**, comandos de uma linha para o Git Bash, chave entre aspas simples no `.env` (resultado do T004), nunca colar chave ou token em chat ou issue; habilitar a divisão e criar a subconta para ter um `walletId`; configurar o webhook no painel (URL do Render, token, envio sequencial) e simular o pagamento; fila interrompida depois de 15 falhas e como reativar; cancelar a cobrança junto da consulta (FR-036, risco aceito do ADR 0039); faixa R$ 10,00 a R$ 5.000,00 ainda a conferir no sandbox; só o endereço do sandbox (produção exige mudança de código). Sem nenhuma chave, token ou URL de gancho real.
  - Cobre: FR-030, US4 (documentação), SC-001, SC-008 (roteiro).
  - Commit: `docs(pagamentos): guia da Asaas com mock e sandbox`
- [X] T034 [P] Atualizar `README.md`: rotas novas (cobranças, contas de recebimento, webhook) com um exemplo `curl` cada, as 4 variáveis na tabela de variáveis, link para `docs/ASAAS.md`, o 502 `payment_gateway_error` na seção de erros, o webhook entre as rotas sem token de acesso.
  - Cobre: P7 (README na mesma branch), FR-030.
  - Commit: `docs(readme): cobranças, contas de recebimento e webhook da Asaas`
- [X] T035 [P] Atualizar `AGENTS.md` só no que a implementação mudou em relação ao que o plan já escreveu (stack e estrutura de `apps/pagamentos/` já estão lá): conferir a lista de arquivos da app, o helper novo de `config/env.py` e o `.env` com aspas simples. Se nada mudou, a tarefa só marca o `tasks.md`.
  - Commit: `docs(agents): estrutura final da app pagamentos`
- [X] T042 Comentário acima de `ROTAS_PUBLICAS` em `apps/core/tests/test_autenticacao.py` passa a citar o webhook da Asaas (só o comentário; nenhuma asserção muda). Autorizado pela pessoa responsável na sessão 7; registrado entre os desvios da spec 006 em `docs/DECISOES_E_ERROS.md`.
  - Commit: `test(core): comentário das rotas públicas cita o webhook`
- [X] T036 [P] Escrever `docs/adr/0033` a `0036` pelo modelo `docs/adr/0000-modelo.md` (Contexto, Opções consideradas, Decisão, **Do que abrimos mão** preenchido, Quando revisitar; até uma página cada), com os títulos e o "Do que abrimos mão" da tabela "ADRs que a spec vai gerar" do plan.md: 0033 porta com mock padrão, sandbox fixo, `urllib` e prazo de 10 s; 0034 divisão por valor fixo e percentual único; 0035 uma cobrança ativa por consulta (trava, restrição parcial, referência determinística); 0036 webhook com token próprio, fora dos limites, idempotente pela máquina de estados. Linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Commit: `docs(adr): ADRs 0033 a 0036 da spec 006`
- [X] T037 [P] Escrever `docs/adr/0037` a `0039` do mesmo jeito: 0037 CPF/CNPJ só em trânsito; 0038 conta de recebimento no app de pagamentos, sem exclusão; 0039 cobrança e consulta canceladas por rotas separadas (**risco aceito**: pagar a cobrança de consulta cancelada; estorno manual no painel). Linhas no índice.
  - Commit: `docs(adr): ADRs 0037 a 0039 da spec 006`
- [X] T038 Atualizar `docs/DECISOES_E_ERROS.md`: erros encontrados na implementação a partir de **E-029** (cada um com causa e correção; se nenhum, nada); melhorias **M-031** a **M-036** do plan.md (tabela de eventos; reconciliação de `pendente`; conferir carteira na Asaas; cancelar cobrança junto com a consulta; limite de corpo JSON nas rotas das specs 001 a 004, achado H1 do analyze; reaproveitar clientes sem guardar o documento); registro de que a spec não acrescenta dependência (`urllib`); a conferência do compose com `$` (T004).
  - Commit: `docs(decisoes): erros e melhorias da spec 006`
- [X] T039 Validação pelo [quickstart.md](quickstart.md), **passos 1 a 6**, com o mock e `docker compose up --build`: lint, testes e cobertura ≥ 85%, schema sem aviso (1); conta e 409 sem conta (2); cobrança 201 com 79,99/20,00 e as recusas (3); webhook 200, ×5, os 401, fora de ordem, desconhecido, 400 e 70 chamadas sem 429 (4); lista e cancelamento, inclusive o `DELETE` da 004 (5); as 4 recusas de configuração com `docker compose run --rm` (6). Conferir SC-010 nos logs do contêiner (`docker compose logs web | grep -c 52998224725` → 0). Anotar resultados e tempo no `handoff.md` (sem token). O **passo 7 (sandbox) é da pessoa responsável** e fica registrado como pendente no handoff. Passo que falhar: PARAR, corrigir em tarefa nova com commit próprio e registrar o erro (E-029 em diante). Nunca `docker compose down -v`.
  - Cobre: SC-001, SC-002, SC-003, SC-004, SC-005, SC-010; US1 a US5 (ponta a ponta).
  - Commit: `docs(pagamentos): validação da spec 006 pelo quickstart`
- [X] T040 Rodar `/speckit-converge` (CLAUDE.md, antes do PR) e tratar o que ele acrescentar como tarefas novas neste arquivo, cada uma com commit próprio.
  - Commit: o que o converge gerar (ou só a marcação desta tarefa).
- [X] T041 Fechamento: `docs/ROADMAP.md` (006 "em revisão" ao abrir o PR, com o link), `specs/006-asaas-mock/handoff.md` pelo modelo do AGENTS.md (arquivos compartilhados alterados: T007, T008, T009, T010, T011, T021, T032; mudanças autorizadas em `apps/core/tests/`; pendência do passo 7), busca final de segredos (SC-007: `git log -p main..HEAD` e a árvore, por `$aact`, `access_token:` com valor, `asaas-access-token:` com valor, `api.asaas.com` fora de docs que só citam a produção como proibida), rebase na `origin/main` (conflito: PARAR e avisar). **PEDIR CONFIRMAÇÃO** antes do push e antes de abrir o PR (com `gh`: o que mudou, como testar por `curl`, checklist da Definição de Pronto, rodapé do Claude Code). Não fazer merge.
  - Cobre: P6, P7, SC-007; CLAUDE.md ("Ao terminar uma spec").
  - Commit: `chore(handoff): 006 pronta para revisão` (e `docs(roadmap): spec 006 em revisão`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (fase 1)**: T001 depois do analyze sem CRITICAL; T002 sem dependência.
- **Foundational (fase 2)**: depende do setup. Ordem interna: T003; T004 → T007 (a conferência
  decide o `env.py`); T005 → T008 (as settings importam as constantes); T007 → T008 → T009 →
  T010; T011 → T012 (a migration exige a app instalada); T012 → T013 → T014 → T015; T012 →
  T016 → T017 → T018 → T019. **Bloqueia todas as histórias.**
- **US5 (fase 3)**: T020 → T021 → T023; T022 em qualquer ponto antes de T023.
- **US1 (fase 4)**: depende de US5 (conta de recebimento é pré-requisito da cobrança, e as rotas
  da conta são usadas nos testes).
- **US2 (fase 5)**: depende de US1 (os testes criam cobranças pela API). T025 → T026.
- **US3 (fase 6)**: depende de US1; T028 usa o webhook (US2) num teste.
- **Concorrência e transversal (fase 7)**: depende de US1 a US3. T031 → T032.
- **Documentação (fase 8)**: depende de tudo. T033 antes de T039 (o quickstart usa o guia);
  T038 depois de T039 (erros da validação); T040 → T041.

### Parallel Opportunities

Um agente por vez (AGENTS.md); [P] só indica ordem livre:

- T005 e T006 entre si e em relação a T003/T004.
- T022 em relação a T020 e T021.
- T034, T035, T036 e T037 entre si.

---

## Parallel Example: Documentação

```bash
# Ordem livre entre si (arquivos diferentes):
Task: "T034 README com as rotas de pagamentos"
Task: "T036 ADRs 0033 a 0036"
Task: "T037 ADRs 0037 a 0039"
```

---

## Implementation Strategy

### MVP (até a fase 4)

1. Setup + Foundational (T001–T019).
2. Conta de recebimento (T020–T023).
3. Criar e buscar cobrança (T024).
4. **Parar e validar**: conta, cobrança com divisão, 409 e 502 pela API, com o mock.

### Entrega incremental

Webhook (US2) → lista e cancelamento (US3) → concorrência → transversal e schema →
documentação, ADRs e quickstart → converge → PR. Cada tarefa termina com a suíte verde e pode
ser o ponto de passagem do bastão.

---

## Rastreabilidade

### Requisitos funcionais

| Requisito | Tarefas |
| --- | --- |
| FR-001 Pedir cobrança; agendar não cria | T017, T024 |
| FR-002 Uma cobrança ativa por consulta | T012, T017, T024, T029 |
| FR-003 Só consulta agendada que não começou | T017, T024 |
| FR-004 Valor em reais, faixa | T005, T024 |
| FR-005 Forma pix/boleto, sem cartão | T014, T015, T024 |
| FR-006 Campos guardados, sem documento | T012, T017, T019 |
| FR-007 Gravada só depois da confirmação; 502 | T003, T015, T017, T024 |
| FR-008 Limite de tempo | T005, T015 |
| FR-009 Referência própria | T015, T017 |
| FR-010 Divisão por percentual único configurável | T008, T015, T017 |
| FR-011 Partes somam, arredondamento | T012, T016 |
| FR-012 Partes na resposta | T016, T024 |
| FR-013 Webhook com token em tempo constante | T025, T026 |
| FR-014 Token com 32+ caracteres | T008, T025 |
| FR-015 Corpo por serializer, 400 | T026 |
| FR-016 Transições | T018, T026 |
| FR-017 Idempotência | T018, T026 |
| FR-018 Desconhecido → 200 | T018, T026 |
| FR-019 Fora do limite anônimo; limite de corpo | T026 |
| FR-020 JWT nas outras rotas | T023, T024, T027, T028 |
| FR-021 DELETE da 004 não muda | T028, T030 |
| FR-022 Mock padrão; testes sem rede | T008, T009, T014, T030 |
| FR-023 Sandbox exige chave | T008 |
| FR-024 Só o endereço do sandbox | T005, T015 |
| FR-025 Mock responde e simula falha | T014, T017, T024 |
| FR-026 Regras no serviço | T014, T016–T019 |
| FR-027 Nada sensível em log, arquivo ou CI | T010, T015, T030, T041 |
| FR-028 Logs só com identificadores, JSON | T017, T026, T030 |
| FR-029 Schema OpenAPI | T023, T024, T026, T031, T032 |
| FR-030 `docs/ASAAS.md` | T033 |
| FR-031 Mudanças autorizadas fora do app | T023, T024, T026, T027, T028 |
| FR-032 CPF/CNPJ validado e nunca guardado | T013, T024, T030 |
| FR-033 Conta de recebimento | T019, T022, T023 |
| FR-034 Conta sem exclusão | T012, T023 |
| FR-035 Sem conta → 409 | T017, T024 |
| FR-036 Cancelar cobrança | T018, T028 |
| FR-037 Vencimento | T016, T017 |

### Critérios de sucesso

| Critério | Tarefas |
| --- | --- |
| SC-001 Ciclo com o mock em até 10 min pelo `docs/ASAAS.md` | T033, T039 |
| SC-002 Testes sem rede; cobertura ≥ 85% | T009, T014, T030, checkpoint da fase 7, T039 |
| SC-003 0 chamadas sem token mudam cobrança (5 casos) | T026, T039 |
| SC-004 Mesmo evento 5 vezes = 1 mudança | T018, T026, T039 |
| SC-005 Partes somam o valor | T012, T016, T024 |
| SC-006 502 em até 11 s | T015 (prazo), T017, T024 |
| SC-007 0 segredos em logs, repositório e CI | T030, T041 |
| SC-008 Cobrança paga no sandbox | T033 (roteiro); passo 7 do quickstart, pela pessoa responsável |
| SC-009 Rotas das specs 001 a 004 sem mudança | T023, T028, T030 |
| SC-010 0 CPF/CNPJ no banco, respostas e logs | T013, T030, T039 |

### Documentação obrigatória

| Item | Tarefa |
| --- | --- |
| ROADMAP "em implementação" / "em revisão" | T001 / T041 |
| `docs/ASAAS.md` | T033 |
| README | T034 |
| AGENTS.md | `418f443` (plano); conferência final em T035 |
| ADRs 0033–0036 / 0037–0039 + índice | T036 / T037 |
| Erros (E-029+), melhorias (M-031 a M-036), dependências | T038 |
| Quickstart 1–6 (7 pela pessoa responsável) | T039 |
| `/speckit-converge` | T040 |
| Handoff, busca de segredos, PR com confirmação | T041 |

---

## Notes

- Toda tarefa termina com ruff, testes da app, tarefa marcada e commit (CLAUDE.md).
- Se a sessão chegar perto do limite: parar ao fim da tarefa atual, atualizar
  `specs/006-asaas-mock/handoff.md` pelo modelo do AGENTS.md e fazer o commit
  `chore(handoff): 006 após tarefa <ID>`.
- Ao assumir depois de outro agente: rotina de assumir do AGENTS.md antes de qualquer código.

---

## Phase 9: Convergence

Achados do `/speckit-converge` (T040, 2026-12-14), conferidos no código. Os achados sobre o prazo
total de 10 s por relógio (FR-008, SC-006) e sobre os campos `situacao_asaas` e `removida` de
`CobrancaRemota` (código morto, constituição P1, previstos no data-model) dependem de decisão da
pessoa responsável e não viraram tarefa nesta fase.

- [X] T043 CRITICAL: anotar `validate_consulta` em `apps/pagamentos/serializers.py` com type hints (`uuid.UUID` → `uuid.UUID`), como os outros validadores da app, per Constitution P1 (contradicts)
  - Commit: `fix(pagamentos): type hints no validador da consulta`
- [X] T044 Responder `O valor deve ficar entre R$ 10,00 e R$ 5.000,00.` também quando o `valor` passa do número de dígitos do campo (`max_digits` e `max_whole_digits` do `DecimalField`, ex.: `1000000.00`), mantendo a mensagem padrão do DRF para mais de 2 casas, com teste em `test_criar_cobranca.py`, per contracts/cobrancas.md (contradicts)
  - Commit: `fix(pagamentos): valor acima de R$ 999.999,99 recebe a mensagem da faixa`
- [X] T045 Testar os dois casos de borda sem teste: o webhook registra `paga` na cobrança de uma consulta já cancelada pela rota da 004; depois da exclusão lógica da pessoa profissional, a cobrança continua na busca e na lista e o webhook continua mudando a situação, per spec Edge Cases (missing)
  - Commit: `test(pagamentos): cobrança de consulta cancelada e de profissional excluída`
- [X] T046 Registrar no ADR 0033 ("Do que abrimos mão") que o prazo de 10 s vale por operação de rede do `urlopen`, não por relógio (resposta lenta aos poucos ou DNS lento podem passar de 10 s; o mínimo de 1 s por chamada pode passar até 1 s do prazo), e a melhoria M-039 (prazo total por relógio) em `docs/DECISOES_E_ERROS.md`, per FR-008, SC-006 (partial; decisão da pessoa responsável: documentar, sem mudar código)
  - Commit: `docs(adr): prazo da Asaas vale por operação de rede (M-039)`
- [X] T047 Remover os campos sem uso `situacao_asaas` e `removida` de `CobrancaRemota` (`gateway/porta.py`), dos dois gateways e dos testes que os conferem, e atualizar `data-model.md`; resposta do sandbox sem `status` deixa de virar 502, com teste, per Constitution P1 (unrequested; decisão da pessoa responsável)
  - Commit: `refactor(pagamentos): porta sem campos que o serviço não lê`

## Phase 10: Revisão do PR #9

Achados do `/code-review` (nível high) do PR #9, 2026-12-14, conferidos no código. Decisão da
pessoa responsável: corrigir os achados 1 e 3 em commits próprios (E-030 e E-031) e registrar os
achados 2, 4, 5 e 6 como melhorias (M-041 a M-044), sem mudar código.

- [X] T048 Pagamento de cobrança `vencida` já substituída por outra cobrança ativa: `aplicar_evento` responde 200 sem mudar nada, com log de aviso `resultado=conflito`, em vez de 500 pela restrição `cobranca_uma_ativa_por_consulta`; testes em `test_services.py` e `test_webhook.py`; contrato, ADR 0036, `docs/ASAAS.md`, README, E-030 e M-040
  - Commit: `fix(pagamentos): pagamento de cobrança vencida já substituída não derruba o webhook`
- [X] T049 Criar o gateway depois da trava em `criar_cobranca` e `cancelar_cobranca`, para a espera não consumir o prazo de 10 s do sandbox; testes de ordem em `test_services.py` e E-031
  - Commit: `fix(pagamentos): prazo da Asaas começa depois da trava`
- [X] T050 Registrar sem mudar código os achados 2, 4, 5 e 6 da revisão: remarcação com cobrança ativa (M-041, ADR 0035, `docs/ASAAS.md`), evento sem `payment` (M-042), cobrança remota órfã quando o banco recusa a gravação (M-043, ADR 0035) e órfã já paga (M-044, ADR 0035)
  - Commit: `docs(pagamentos): limites conhecidos da revisão do PR #9 (M-041 a M-044)`
- [X] T051 Corrigir o falso positivo intermitente de `test_falha_recusa_e_tempo_esgotado_502_sem_gravar`: procurar os termos proibidos sem o `request_id` aleatório (E-032); README com a contagem de 722 testes
  - Commits: `test(pagamentos): termos proibidos do 502 sem o request_id aleatório` e `docs(readme): contagem de testes depois da revisão do PR #9`
