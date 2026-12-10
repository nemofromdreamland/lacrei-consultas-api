---

description: "Lista de tarefas da spec 004-consultas"
---

# Tasks: Agendamento de consultas e busca por profissional

**Input**: documentos de design em `specs/004-consultas/` (spec.md, plan.md, research.md,
data-model.md, contracts/, quickstart.md)

**Prerequisites**: constituição 1.2.0 e `/speckit-analyze` sem achados CRITICAL (constituição,
Fluxo de Desenvolvimento). Banco no ar (`docker compose up -d db`). Suíte da `main` verde (310
testes em 2026-12-10).

**Tests**: obrigatórios (constituição P2). Toda tarefa de código traz seus testes em
`apps/consultas/tests/`, um teste por comportamento, com nome que descreve o comportamento, sempre
contra PostgreSQL (nunca SQLite). Datas relativas a `timezone.now()` nos testes de API; `agora`
fixo nos testes de serviço.

**Organization**: setup → fundação (modelo, serviço de agendamento, serializer, rota de criar e
buscar) → uma fase por história. O viewset cresce por história: US1 traz criar e buscar, US3 a
lista, US4 a atualização, US5 o cancelamento; US2 prova a sobreposição pela API; US6 muda a
exclusão de profissionais. Ordem igual à "Ordem sugerida de implementação" do [plan.md](plan.md),
com a exclusão de profissionais na fase da US6.

## Formato: `[ID] [P?] [Story] [compartilhado?] Descrição`

- **[P]**: não depende de nenhuma tarefa incompleta e toca arquivos que nenhuma outra tarefa
  aberta toca. Só um agente implementa por vez (AGENTS.md); o [P] só indica ordem livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[compartilhado]**: edita arquivo compartilhado. Nesta spec, **só** `config/settings/base.py`
  (T003) e `config/urls.py` (T008), os dois da tabela "Arquivos compartilhados" do plan.md.
  Sempre em commit separado do código de app e citado no handoff. Qualquer outro arquivo
  compartilhado exige confirmação.

## Regras que valem para todas as tarefas

- **Uma tarefa = um assunto = um commit** em Conventional Commits com escopo, usando a mensagem
  sugerida, com o rodapé `Co-Authored-By` do agente. Marque a tarefa como `[X]` neste arquivo no
  mesmo commit.
- **Antes de cada commit**: `poetry run ruff check .`, `poetry run ruff format --check .` e os
  testes da app alterada (`poetry run python manage.py test apps.consultas --noinput` e, quando
  tocar profissionais, `apps.profissionais`), com o banco no ar. **Todo commit deixa a suíte
  inteira verde**; rode a suíte inteira ao fim de cada fase. Nunca duas execuções de teste ao
  mesmo tempo.
- **Dependências**: nenhuma nova. `django-filter`, `django.contrib.postgres` e a extensão
  `btree_gist` estão fora (R2, R6); qualquer pacote ou extensão exige confirmação.
- **Arquivos com LF** (conferir com `grep -cU $'\r' <arquivo>` no Git Bash, esperado 0).
- **Fora de escopo** (não implementar): situação "realizada", falta/no-show, agenda de
  disponibilidade ou horário de funcionamento, reativar consulta cancelada, rota aninhada
  `/profissionais/<id>/consultas/`, cobrança (006), drf-spectacular/OpenAPI (005), logs de
  domínio, mudanças em `apps/core/`, `Dockerfile`, compose, entrypoint, workflows,
  `.env.example`, `pyproject.toml`.
- **Proibido**: `raw()`, `extra()`, `cursor()`, SQL em string; `AllowAny`; ler `request.data` ou
  `request.query_params` sem serializer; `# noqa` sem justificativa; logar dado da consulta
  (nome da pessoa atendida, horário), corpo ou query string; campo de nome civil, documento,
  contato ou observações; editar `apps/profissionais/migrations/0001_initial.py`.
- Mensagens para pessoas em português do Brasil com linguagem neutra; códigos de erro em inglês;
  nomes de campos em português, como em [data-model.md](data-model.md). Mensagens próprias
  exatamente como em [contracts/consultas.md](contracts/consultas.md) e
  [contracts/erros.md](contracts/erros.md), guardadas em constantes de `services.py`.

## Armadilhas conhecidas (da pesquisa)

1. **Parâmetro vazio na query string**: `UUIDField` e `DateField` do DRF recusam `""` com 400
   (conferido). O filtro monta os dados a validar só com parâmetros não vazios:
   `{chave: valor for chave, valor in request.query_params.items() if valor != ""}` (R6).
2. **Filtro só na lista**: o `get_object` do DRF também passa pelos `filter_backends`. O filtro
   devolve o queryset sem mudança quando `view.action != "list"` (armadilha da 003).
3. **`select_for_update` com `select_related` trava as duas tabelas** (o PostgreSQL trava todas as
   tabelas do `FOR UPDATE` sem `OF`). A releitura travada da consulta é
   `Consulta.objects.select_for_update().filter(pk=...)` **sem** `select_related` (R2). O
   `get_queryset` da view pode usar `select_related("profissional")`, porque não trava.
4. **Ordem das travas** (R2): agendar e excluir travam só a pessoa profissional; remarcar trava a
   consulta e depois só a pessoa profissional de destino; cancelar trava só a consulta. Nunca
   travar duas pessoas profissionais nem uma pessoa profissional antes de uma consulta.
5. **Releitura com filtro depois da espera**: a trava da pessoa profissional é
   `Profissional.objects.select_for_update().filter(pk=..., ativo=True).first()`; no *read
   committed*, depois de esperar a trava, o PostgreSQL reavalia `ativo=True` na versão nova da
   linha. É isso que transforma "excluída enquanto eu esperava" em `None` → 400.
6. **`fim` não é coluna gerada** (o PostgreSQL recusa `timestamptz + interval` em coluna
   gerada). O serviço calcula `fim = inicio + timedelta(minutes=duracao_minutos)` sempre que
   `inicio` ou `duracao_minutos` mudam; a restrição `fim > inicio` pega esquecimento.
7. **Data sem fuso** vira horário de Brasília pelo `DateTimeField` do DRF, e a saída sai com
   `-03:00` (conferido). Não escrever conversão própria.
8. **`PUT` sem `duracao_minutos`** não aplica o padrão 50 do modelo: o DRF só põe em
   `validated_data` o que veio. O serviço de agendamento usa `dados.get("duracao_minutos", 50)`;
   o de remarcação mantém a atual.
9. **`ValidationError` do serviço**: `rest_framework.exceptions.ValidationError({campo: [msg]})`
   levantada dentro de `perform_create`/`perform_update` vira 400 `validation_error` pelo handler
   da 001, com `details` = o dicionário (conferir em teste).
10. **Thread nos testes de concorrência**: cada thread com o próprio `APIClient` e a própria
    conexão; `connection.close()` no `finally`; `threading.Barrier(2)`; nenhum `sleep`. Padrão de
    `apps/profissionais/tests/test_concorrencia.py`. Nunca rodar em paralelo com outra execução de
    testes.
11. **Consultas no passado nos testes**: a API recusa; crie pelo ORM com um helper
    (`consulta_no_banco(inicio=..., ...)`) que calcula `fim`.

---

## Phase 1: Setup

**Purpose**: status do roadmap e a app registrada.

- [X] T001 Atualizar `docs/ROADMAP.md`: linha `004-consultas` com status "em implementação" (coluna "Branch / PR" continua `` `004-consultas` ``). Antes, confirmar que o `/speckit-analyze` rodou sem achados CRITICAL; se não, PARAR e avisar.
  - Cobre: regra do `docs/ROADMAP.md` ("em implementação" ao começar o `/speckit-implement`).
  - Commit: `docs(roadmap): spec 004 em implementação`
- [X] T002 Criar o esqueleto da app: `apps/consultas/__init__.py` (vazio), `apps/consultas/apps.py` com `ConsultasConfig(AppConfig)` (`name = "apps.consultas"`, `verbose_name = "Consultas"`), `apps/consultas/migrations/__init__.py` e `apps/consultas/tests/__init__.py` (vazios). Nada de modelo ainda.
  - Cobre: plan.md (Structure Decision). Verificação: suíte verde.
  - Commit: `feat(consultas): esqueleto da app`
- [X] T003 [compartilhado] Em `config/settings/base.py`, acrescentar `"apps.consultas"` ao fim de `INSTALLED_APPS` (depois de `"apps.profissionais"`). Nada mais.
  - Cobre: plan.md (Arquivos compartilhados). Verificação: `poetry run python manage.py check` sem problemas; suíte verde.
  - Commit: `build(config): instala a app consultas`

**Checkpoint**: app instalada, sem modelo nem rota.

---

## Phase 2: Foundational (modelo, serviço de agendamento, serializer, rota)

**Purpose**: o que todas as histórias usam.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase.

- [X] T004 Criar `apps/consultas/models.py` conforme [data-model.md](data-model.md#consulta):
  - `SituacaoConsulta(models.TextChoices)`: `AGENDADA = "agendada", "Agendada"`, `CANCELADA = "cancelada", "Cancelada"`.
  - Constantes `DURACAO_PADRAO = 50`, `DURACAO_MINIMA = 15`, `DURACAO_MAXIMA = 240`.
  - `Consulta(models.Model)`: `id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`; `profissional = ForeignKey("profissionais.Profissional", on_delete=models.PROTECT, related_name="consultas")`; `inicio = DateTimeField()`; `duracao_minutos = PositiveSmallIntegerField(default=DURACAO_PADRAO)`; `fim = DateTimeField()`; `nome_social_pessoa_atendida = CharField(max_length=120)`; `situacao = CharField(max_length=10, choices=SituacaoConsulta.choices, default=SituacaoConsulta.AGENDADA)`; `criado_em = DateTimeField(auto_now_add=True)`; `atualizado_em = DateTimeField(auto_now=True)`. Sem `null=True`, sem `Meta.ordering`, sem nome civil, documento, contato ou observações. `verbose_name = "consulta"`, `verbose_name_plural = "consultas"`.
  - `Meta.constraints`: `CheckConstraint(condition=Q(duracao_minutos__gte=15) & Q(duracao_minutos__lte=240), name="consulta_duracao_entre_15_e_240")` e `CheckConstraint(condition=Q(fim__gt=F("inicio")), name="consulta_fim_depois_do_inicio")`. `Meta.indexes`: `Index(fields=["profissional", "inicio"], name="consulta_profissional_inicio_idx")` e `Index(fields=["inicio"], name="consulta_inicio_idx")`. `__str__` devolve só o `id` (nunca o nome da pessoa atendida).
  - Gerar `apps/consultas/migrations/0001_initial.py` com `poetry run python manage.py makemigrations consultas` (nunca à mão; dependência de `profissionais.0001_initial`) e conferir `poetry run python manage.py makemigrations --check --dry-run` sem mudanças.
  - Criar `apps/consultas/tests/utils.py`: `URL_LISTA = "/api/v1/consultas/"`; `url_detalhe(id) -> str`; `consulta_no_banco(profissional=None, inicio=None, duracao_minutos=50, situacao="agendada", nome_social_pessoa_atendida="Bruno Lima") -> Consulta` (sem `profissional`, cria um com `criar_no_banco()` de `apps/profissionais/tests/utils.py`; sem `inicio`, usa `timezone.now() + timedelta(days=1)` em minuto cheio; calcula `fim`; grava pelo ORM, armadilha 11); `dados_validos(profissional, **sobrescritos) -> dict` com o corpo do exemplo do contrato (`inicio` = amanhã às 10:00 no fuso local, em ISO).
  - Testes em `apps/consultas/tests/test_modelo.py` (`TestCase`): `test_id_e_uuid_gerado_automaticamente`, `test_consulta_nova_e_agendada_com_50_minutos`, `test_banco_recusa_duracao_fora_de_15_a_240` (subTest 14 e 241, `IntegrityError` dentro de `transaction.atomic()`), `test_banco_recusa_fim_igual_ou_antes_do_inicio`, `test_banco_recusa_apagar_profissional_com_consulta` (`ProtectedError` ao `delete()` do profissional), `test_str_nao_contem_o_nome_da_pessoa_atendida`.
  - Cobre: FR-003, FR-004 e FR-005 (estrutura), R1, data-model (restrições e índices).
  - Commit: `feat(consultas): modelo Consulta com duração, fim e situação`
- [X] T005 Criar `apps/consultas/services.py` (type hints, docstrings, nenhum log), primeira parte, conforme [data-model.md](data-model.md#camada-de-serviços-appsconsultasservicespy):
  - Constantes de mensagem: `MENSAGEM_PROFISSIONAL_INVALIDO = "Pessoa profissional não encontrada ou inativa."`, `MENSAGEM_INICIO_NO_PASSADO = "O início da consulta precisa estar no futuro."`, `MENSAGEM_INICIO_MUITO_DISTANTE = "O início da consulta pode ser no máximo 365 dias à frente."`, `MENSAGEM_HORARIO_OCUPADO = "Esta pessoa profissional já tem consulta agendada neste horário."`, `MENSAGEM_CONSULTA_INICIADA = "Esta consulta já começou e não pode ser alterada nem cancelada."`, `MENSAGEM_CONSULTA_CANCELADA = "Esta consulta está cancelada e não pode ser alterada nem cancelada."`, `MENSAGEM_EXCLUSAO_COM_CONSULTA = "Há consulta agendada com esta pessoa profissional. Cancele ou remarque antes de excluir o cadastro."`; `ANTECEDENCIA_MINIMA = timedelta(minutes=1)`, `HORIZONTE_MAXIMO = timedelta(days=365)`.
  - `validar_inicio(inicio: datetime, agora: datetime | None = None) -> None`: `agora + 1 min <= inicio <= agora + 365 dias`; senão `ValidationError({"inicio": [mensagem]})` (FR-006).
  - Helpers privados: `_travar_profissional_ativo(profissional_id) -> Profissional` (armadilha 5; `None` → `ValidationError({"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]})`); `_calcular_fim(inicio, duracao_minutos) -> datetime`; `_verificar_horario_livre(profissional_id, inicio, fim, ignorar_id=None) -> None` (consulta `agendada` da mesma pessoa profissional com `inicio__lt=fim` e `fim__gt=inicio`, excluindo `ignorar_id`; existe → `ConflictError({"inicio": [MENSAGEM_HORARIO_OCUPADO]})`).
  - `agendar_consulta(dados: dict[str, Any], agora: datetime | None = None) -> Consulta`: dentro de `transaction.atomic()`: trava a pessoa profissional ativa (`dados["profissional_id"]`) → `validar_inicio` → `duracao = dados.get("duracao_minutos", DURACAO_PADRAO)` (armadilha 8) → `fim` → horário livre → `Consulta.objects.create(...)`. Ordem dos erros como em [contracts/erros.md](contracts/erros.md).
  - `tem_consulta_que_impede_exclusao(profissional_id: uuid.UUID, agora: datetime | None = None) -> bool`: existe consulta `agendada` com `fim > agora` (FR-015).
  - Testes em `apps/consultas/tests/test_services.py` (`TestCase`, sem HTTP, `agora` fixo): `test_inicio_dentro_da_janela_passa` (subTest `agora + 1 min` e `agora + 365 dias`), `test_inicio_no_passado_ou_a_menos_de_1_minuto_e_recusado` (subTest `agora - 1 h`, `agora`, `agora + 59 s`; `details == {"inicio": [MENSAGEM_INICIO_NO_PASSADO]}`), `test_inicio_depois_de_365_dias_e_recusado`, `test_agendar_grava_com_fim_calculado_e_duracao_padrao`, `test_agendar_para_profissional_inexistente_ou_inativo_da_mesma_mensagem` (subTest), `test_agendar_sobreposto_levanta_conflict_error_e_nao_grava` (subTest: começa no meio; envolve a outra; está dentro da outra; começa antes e termina no meio), `test_agendar_encostado_e_aceito` (antes e depois), `test_agendar_sobre_consulta_cancelada_e_aceito`, `test_agendar_mesmo_horario_com_outra_profissional_e_aceito`, `test_impede_exclusao_com_consulta_futura_ou_em_andamento` (subTest), `test_nao_impede_exclusao_com_consulta_passada_ou_cancelada` (subTest).
  - Cobre: FR-006, FR-007, FR-008, FR-015 (regra), FR-019, R2, R3, R7.
  - Commit: `feat(consultas): serviço de agendamento com janela de horário e bloqueio de sobreposição`
- [X] T006 Criar `apps/consultas/serializers.py` conforme [contracts/consultas.md](contracts/consultas.md#corpo-de-agendamento-e-atualização) e R5:
  - `ConsultaSerializer(serializers.ModelSerializer)`, `Meta.model = Consulta`, `Meta.fields = ("id", "profissional", "profissional_nome_social", "inicio", "duracao_minutos", "fim", "nome_social_pessoa_atendida", "situacao", "criado_em", "atualizado_em")`, `read_only_fields = ("id", "fim", "situacao", "criado_em", "atualizado_em")`.
  - Campos declarados: `profissional = serializers.UUIDField(source="profissional_id", error_messages={"invalid": MENSAGEM_PROFISSIONAL_INVALIDO})` (FR-007: mesma mensagem para formato inválido); `profissional_nome_social = serializers.CharField(source="profissional.nome_social", read_only=True)`; `inicio = serializers.DateTimeField()`; `duracao_minutos = serializers.IntegerField(min_value=15, max_value=240, required=False)`; `nome_social_pessoa_atendida = SanitizedCharField(max_length=120)`. Sem `create`/`update` próprios: a view chama os serviços.
  - Testes em `apps/consultas/tests/test_serializers.py` (`TestCase`, só `is_valid()`/`errors`): `test_dados_validos_passam`, `test_obrigatorios_ausentes_dao_required` (subTest `profissional`, `inicio`, `nome_social_pessoa_atendida`), `test_duracao_pode_faltar`, `test_duracao_fora_de_15_a_240_e_recusada` (subTest 14, 241, `"abc"`), `test_profissional_fora_do_formato_da_a_mensagem_unica`, `test_inicio_em_formato_invalido_ou_data_impossivel_e_recusado` (subTest `10/01/2027 10:00`, `2027-02-31T10:00`), `test_inicio_sem_fuso_vira_horario_de_brasilia`, `test_nome_com_html_controle_ou_longo_e_recusado` (subTest), `test_campos_desconhecidos_e_somente_leitura_sao_ignorados` (`cpf`, `observacoes`, `situacao`, `fim`, `id` fora de `validated_data`), `test_representacao_traz_nome_social_da_profissional_e_fuso_de_brasilia`.
  - Cobre: FR-004, FR-005, FR-007 (formato), R4, R5, SC-004 desta spec por analogia (campos ignorados).
  - Commit: `feat(consultas): serializer com regra de texto e validação de horário e duração`
- [X] T007 Criar `apps/consultas/views.py` com `ConsultaViewSet(mixins.CreateModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet)`: `serializer_class = ConsultaSerializer`; `get_queryset()` devolve `Consulta.objects.select_related("profissional")` (todas as situações; cancelada não é 404); `perform_create(serializer)` faz `serializer.instance = agendar_consulta(serializer.validated_data)`. Sem `permission_classes` nem `authentication_classes` (padrão global: `IsAuthenticated` + JWT). Criar `apps/consultas/urls.py` com `SimpleRouter()`, `router.register("consultas", ConsultaViewSet, basename="consulta")` e `urlpatterns = router.urls`. **T007 só fica pronta junto com T008** (a rota precisa estar ligada para os testes HTTP da fase 3); a verificação desta tarefa é `manage.py check` e a suíte verde.
  - Cobre: FR-001 (criar e buscar), FR-002, FR-019.
  - Commit: `feat(consultas): viewset e rotas de agendar e buscar`
- [X] T008 [compartilhado] Em `config/urls.py`, acrescentar `path("api/v1/", include("apps.consultas.urls"))` depois do include de `apps.profissionais.urls`. Nada mais.
  - Cobre: FR-001, plan.md (Arquivos compartilhados).
  - Commit: `build(config): rotas de consultas em /api/v1/`

**Checkpoint**: modelo, regra de agendamento e rota prontos; suíte inteira verde.

---

## Phase 3: User Story 1 - Agendar e consultar uma consulta (Priority: P1) 🎯 MVP

**Goal**: agendar com token e buscar pelo identificador, com validação e envelope.

**Independent Test**: com um cadastro ativo, `POST` de uma consulta para amanhã → 201; `GET` pelo `id` → 200 com os mesmos dados.

- [X] T009 [US1] Usar o `ClienteAutenticadoMixin` de `apps/profissionais/tests/utils.py` por import (não duplicar). Testes em `apps/consultas/tests/test_agendar.py` (`APITestCase`, `ClienteAutenticadoMixin`, `EnvelopeAssertionsMixin` de `apps/core/tests/utils.py`): `test_agendar_retorna_201_com_id_fim_situacao_e_nome_da_profissional`, `test_agendar_sem_duracao_usa_50_minutos`, `test_agendar_sem_fuso_interpreta_horario_de_brasilia` (resposta com `-03:00`), `test_agendar_sem_obrigatorio_retorna_400_e_nao_grava`, `test_agendar_no_passado_retorna_400` (nome do AGENTS.md: `test_cria_consulta_no_passado_retorna_400`), `test_agendar_alem_de_365_dias_retorna_400`, `test_agendar_com_duracao_invalida_retorna_400`, `test_agendar_com_html_no_nome_retorna_400`, `test_agendar_para_profissional_inexistente_inativo_ou_fora_do_formato_retorna_400_com_a_mesma_mensagem` (subTest; `details == {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}`; nada gravado), `test_campos_desconhecidos_e_somente_leitura_sao_ignorados` (`cpf`, `observacoes`, `situacao: "cancelada"`, `fim`, `id`: resposta e banco sem eles, situação `agendada`), `test_corpo_que_nao_e_json_retorna_400`, `test_agendar_sem_credencial_retorna_401_e_nao_grava` (sem credencial e com token inválido).
  - Cobre: US1-AS1, AS4, AS5, AS6, AS7; FR-002 a FR-007; SC-003.
  - Commit: `test(consultas): agendamento pela API (201, 400, 401)`
- [X] T010 [P] [US1] Testes em `apps/consultas/tests/test_buscar.py`: `test_buscar_retorna_200_com_a_consulta`, `test_buscar_consulta_cancelada_retorna_200_com_situacao_cancelada`, `test_buscar_consulta_de_profissional_inativo_retorna_nome_social_dele`, `test_buscar_inexistente_ou_fora_do_formato_retorna_404` (subTest UUID aleatório e `abc`), `test_rota_sem_barra_final_retorna_404`, `test_buscar_sem_credencial_retorna_401`, `test_parametros_de_lista_sao_ignorados_na_busca` (`?situacao=xyz&profissional=abc` no detalhe → 200; armadilha 2).
  - Cobre: US1-AS2, AS3, AS6; FR-001, FR-014 (último item); edge cases (id fora do formato, sem barra final).
  - Commit: `test(consultas): busca de consulta pela API (200, 404, 401)`

**Checkpoint**: MVP — agendar e buscar com token, com validação e envelope.

---

## Phase 4: User Story 2 - Impedir dois atendimentos ao mesmo tempo (Priority: P1)

**Goal**: 409 para horário sobreposto da mesma pessoa profissional, pela API.

**Independent Test**: consulta das 10:00 às 10:50; outra às 10:30 → 409; outra às 10:50 → 201.

- [X] T011 [US2] Testes em `apps/consultas/tests/test_sobreposicao.py` (`APITestCase`): `test_horario_sobreposto_retorna_409_e_nao_grava` (subTest 10:30/50 min e 09:30/60 min contra 10:00–10:50; `assertEnvelope(..., 409, "conflict")`, `details == {"inicio": [MENSAGEM_HORARIO_OCUPADO]}`), `test_consulta_encostada_retorna_201` (10:50 e 09:10/50 min), `test_mesmo_horario_com_outra_profissional_retorna_201`, `test_mesmo_horario_de_consulta_cancelada_retorna_201`, `test_409_nao_revela_dados_da_outra_consulta` (resposta sem o `id`, o nome da pessoa atendida nem o horário da outra), `test_corrida_simulada_nao_grava_duas_consultas` (dois `POST` em sequência para o mesmo horário: 201 e 409; uma consulta no banco). Ajustar código só se algum teste revelar defeito.
  - Cobre: US2-AS1 a AS4; FR-008, FR-017; SC-004 (parte sequencial; a concorrência real fica em T020).
  - Commit: `test(consultas): sobreposição de horário pela API (409)`

**Checkpoint**: US1 e US2 completas.

---

## Phase 5: User Story 3 - Buscar a agenda de uma pessoa profissional (Priority: P1)

**Goal**: lista paginada, em ordem de início, filtrável por pessoa profissional, período e situação.

**Independent Test**: consultas de duas pessoas profissionais; `?profissional=<id>` → só as dela, em ordem de início.

- [X] T012 [US3] Criar `apps/consultas/filtros.py` conforme [contracts/consultas.md](contracts/consultas.md#lista) e R6:
  - `CAMPOS_DE_ORDEM = {"inicio": F("inicio"), "criado_em": F("criado_em"), "atualizado_em": F("atualizado_em")}`, `ORDEM_PADRAO = "inicio"`, `MENSAGEM_ORDEM_INVALIDA = "Ordem inválida. Use inicio, criado_em ou atualizado_em, com '-' para ordem decrescente."`, `MENSAGEM_PERIODO_INVALIDO = "A data final precisa ser igual ou posterior à data inicial."`.
  - `FiltrosConsultasSerializer(serializers.Serializer)`: `profissional = UUIDField(required=False)`; `inicio_de = DateField(required=False)`; `inicio_ate = DateField(required=False)`; `situacao = ChoiceField(choices=SituacaoConsulta.choices, required=False)`; `ordering = SanitizedCharField(max_length=100, required=False)` com `validate_ordering` como na 003 (termos separados por vírgula, `-` opcional, só campos permitidos); `validate(self, dados)` recusa `inicio_de > inicio_ate` com `ValidationError({"inicio_ate": [MENSAGEM_PERIODO_INVALIDO]})`.
  - `FiltroConsultas(BaseFilterBackend).filter_queryset`: se `view.action != "list"`, devolve o queryset sem mudança (armadilha 2); monta os dados só com parâmetros não vazios (armadilha 1); valida com `raise_exception=True`; aplica `profissional_id=`, `inicio__gte=make_aware(datetime.combine(inicio_de, time.min))`, `inicio__lt=make_aware(datetime.combine(inicio_ate + timedelta(days=1), time.min))`, `situacao=`; ordena por `[termos ou ORDEM_PADRAO] + ["id"]` (sempre termina em `id`).
  - Na view: acrescentar `mixins.ListModelMixin`, `filter_backends = [FiltroConsultas]`, `pagination_class = PaginacaoPadrao` (de `apps/core/paginacao.py`).
  - Testes em `apps/consultas/tests/test_listar.py` (`APITestCase`): `test_lista_paginada_com_20_por_pagina_e_total` (25 consultas), `test_lista_vazia_retorna_200_com_total_0`, `test_ordem_padrao_e_por_inicio_crescente_com_desempate_por_id`, `test_ordering_decrescente_e_por_criado_em` (subTest `-inicio`, `criado_em`), `test_ordering_invalido_retorna_400` (subTest `paciente`, `nome_social_pessoa_atendida`), `test_filtro_por_profissional_mostra_so_as_dela`, `test_filtro_por_profissional_inativo_mostra_o_historico` (US3-AS4), `test_filtro_por_profissional_inexistente_retorna_lista_vazia`, `test_filtro_por_periodo_inclui_as_duas_datas` (consulta às 23:30 de `inicio_ate` entra; às 00:00 do dia seguinte não), `test_filtro_por_situacao` (subTest `agendada`, `cancelada`), `test_filtros_combinados`, `test_parametros_invalidos_retornam_400_com_o_parametro_em_details` (subTest `profissional=abc`, `inicio_de=31/02/2027`, `inicio_ate=2027-13-01`, `situacao=perdida`), `test_periodo_invertido_retorna_400`, `test_parametro_vazio_e_ignorado` (subTest `profissional=`, `inicio_de=`, `situacao=`), `test_pagina_inexistente_retorna_404`, `test_page_size_acima_de_100_vira_100`, `test_lista_nao_faz_uma_consulta_por_linha` (conta as consultas ao banco com `CaptureQueriesContext` para uma lista de 2 e outra de 25 consultas: o número tem de ser igual, sem N+1; não fixar o total, que inclui a leitura da conta pelo JWT), `test_listar_sem_credencial_retorna_401`.
  - Cobre: US3-AS1 a AS7; FR-011 a FR-014; R6.
  - Commit: `feat(consultas): lista paginada com busca por profissional, período e situação`

**Checkpoint**: US1, US2 e US3 completas (todas as P1).

---

## Phase 6: User Story 4 - Remarcar ou corrigir uma consulta (Priority: P2)

**Goal**: `PUT` e `PATCH` em consulta agendada que ainda não começou.

**Independent Test**: consulta para amanhã; `PATCH` do início para depois de amanhã → 200 e só o horário (e o fim) mudam.

- [X] T013 [US4] Em `apps/consultas/services.py`, acrescentar `_verificar_alteravel(consulta, agora) -> None` (`situacao == cancelada` → `ConflictError({"non_field_errors": [MENSAGEM_CONSULTA_CANCELADA]})`; `inicio <= agora` → `ConflictError({"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]})`) e `remarcar_consulta(consulta_id: uuid.UUID, dados: dict[str, Any], agora: datetime | None = None) -> Consulta`: em `transaction.atomic()`: `Consulta.objects.select_for_update().filter(pk=consulta_id).first()` sem `select_related` (armadilha 3; `None` → `NotFound`) → `_verificar_alteravel` → trava a pessoa profissional de destino ativa (`dados.get("profissional_id", consulta.profissional_id)`; armadilha 4) → `validar_inicio` só se `"inicio" in dados` → valores finais de `inicio` e `duracao_minutos` (atuais + enviados) → `fim` → `_verificar_horario_livre(..., ignorar_id=consulta.pk)` → `setattr` dos campos enviados + `fim` → `save(update_fields=[*campos_enviados, "fim", "atualizado_em"])` (troca `profissional_id` no `update_fields` por `profissional`). Testes de serviço em `apps/consultas/tests/test_services.py`: `test_remarcar_muda_inicio_e_recalcula_fim`, `test_remarcar_para_o_mesmo_horario_nao_conflita_consigo`, `test_remarcar_sobre_outra_consulta_levanta_conflict_error_e_nao_muda`, `test_remarcar_consulta_iniciada_ou_cancelada_levanta_conflict_error` (subTest), `test_remarcar_para_profissional_inativo_ou_inexistente_levanta_validation_error` (subTest), `test_corrigir_so_o_nome_perto_do_inicio_nao_confere_a_janela` (consulta a 30 s do início, `agora` fixo), `test_remarcar_inexistente_levanta_not_found`.
  - Cobre: FR-006 (remarcação), FR-008 (remarcação), FR-009, R2, R3.
  - Commit: `feat(consultas): serviço de remarcação com trava e consulta alterável só antes do início`
- [X] T014 [US4] Na view, acrescentar `mixins.UpdateModelMixin` e `perform_update(serializer)` que faz `serializer.instance = remarcar_consulta(serializer.instance.pk, serializer.validated_data)`. Testes em `apps/consultas/tests/test_remarcar.py`: `test_put_completo_retorna_200_atualizado`, `test_put_sem_duracao_mantem_a_atual` (armadilha 8), `test_put_sem_obrigatorio_retorna_400_e_nao_muda`, `test_patch_muda_so_o_campo_enviado_e_recalcula_fim`, `test_patch_para_o_passado_retorna_400`, `test_patch_para_profissional_inativo_ou_inexistente_retorna_400` (subTest), `test_patch_sobre_outra_consulta_retorna_409_e_nao_muda`, `test_patch_consulta_iniciada_retorna_409` (criada pelo ORM com início no passado), `test_patch_consulta_cancelada_retorna_409`, `test_id_situacao_fim_e_datas_enviados_sao_ignorados`, `test_patch_atualiza_atualizado_em_e_mantem_criado_em`, `test_atualizar_inexistente_retorna_404`, `test_parametros_de_lista_sao_ignorados_na_atualizacao` (`PATCH` com `?situacao=xyz&profissional=abc` → 200; armadilha 2), `test_put_e_patch_sem_credencial_retornam_401` (subTest).
  - Cobre: US4-AS1 a AS7; FR-009, FR-017.
  - Commit: `feat(consultas): remarcação pela API (PUT e PATCH)`

---

## Phase 7: User Story 5 - Cancelar uma consulta (Priority: P2)

**Goal**: `DELETE` cancela logicamente uma consulta que ainda não começou.

**Independent Test**: consulta futura; `DELETE` → 204; `GET` → 200 com `situacao: "cancelada"`; o horário fica livre.

- [X] T015 [US5] Em `apps/consultas/services.py`, acrescentar `cancelar_consulta(consulta_id: uuid.UUID, agora: datetime | None = None) -> None`: em `transaction.atomic()`: trava a consulta sem `select_related` (`None` → `NotFound`) → `_verificar_alteravel` → `situacao = cancelada` → `save(update_fields=["situacao", "atualizado_em"])`. Na view, acrescentar `mixins.DestroyModelMixin` e sobrescrever `destroy(request, *args, **kwargs)`: `cancelar_consulta(self.get_object().pk)` e `Response(status=204)`. Testes de serviço em `test_services.py` (`test_cancelar_marca_cancelada`, `test_cancelar_iniciada_ou_cancelada_levanta_conflict_error`) e de API em `apps/consultas/tests/test_cancelar.py`: `test_cancelar_retorna_204_sem_corpo`, `test_cancelada_continua_na_busca_e_na_lista`, `test_cancelar_libera_o_horario` (novo `POST` no mesmo horário → 201), `test_cancelar_de_novo_retorna_409`, `test_cancelar_consulta_iniciada_retorna_409`, `test_cancelar_inexistente_retorna_404`, `test_parametros_de_lista_sao_ignorados_no_cancelamento` (`DELETE` com `?situacao=xyz` → 204; armadilha 2), `test_cancelar_sem_credencial_retorna_401_e_nao_muda`.
  - Cobre: US5-AS1 a AS4; FR-009, FR-010.
  - Commit: `feat(consultas): cancelamento lógico pela API`

---

## Phase 8: User Story 6 - Proteger a agenda ao excluir uma pessoa profissional (Priority: P2)

**Goal**: a exclusão de profissional da 003 responde 409 enquanto houver consulta agendada não terminada.

**Independent Test**: profissional com consulta amanhã; `DELETE /profissionais/<id>/` → 409; cancelar a consulta; `DELETE` → 204.

- [X] T016 [US6] Em `apps/profissionais/services.py`, reescrever `excluir_profissional(profissional_id: uuid.UUID) -> None` conforme [R8](research.md#r8-exclusão-de-profissional-pendência-da-003): em `transaction.atomic()`: `Profissional.objects.select_for_update().filter(pk=profissional_id, ativo=True).first()` (`None` → `NotFound`) → `tem_consulta_que_impede_exclusao(profissional_id)` (import de `apps.consultas.services`) → `ConflictError({"non_field_errors": [MENSAGEM_EXCLUSAO_COM_CONSULTA]})` → senão `ativo = False` e `save(update_fields=["ativo", "atualizado_em"])`. Atualizar a docstring (regra aplicada, FR-015 da 004). A view de profissionais não muda. Testes em `apps/consultas/tests/test_exclusao_profissional.py` (`APITestCase`): `test_excluir_profissional_com_consulta_futura_retorna_409_e_continua_ativo`, `test_excluir_profissional_com_consulta_em_andamento_retorna_409`, `test_excluir_profissional_so_com_consultas_passadas_ou_canceladas_retorna_204` (subTest), `test_consultas_continuam_disponiveis_depois_da_exclusao` (busca e lista com `profissional=<id>` trazem o `profissional_nome_social`), `test_agendar_depois_da_exclusao_retorna_400`. Os testes da 003 (`apps.profissionais`) continuam verdes sem mudança.
  - Cobre: US6-AS1, AS2; FR-015, FR-007 (cadastro inativo), FR-017, FR-013 da 003.
  - Commit: `feat(profissionais): exclusão recusada com 409 enquanto houver consulta agendada`

**Checkpoint**: todas as histórias completas; suíte inteira verde.

---

## Phase 9: Concorrência e transversal

- [X] T017 Testes em `apps/consultas/tests/test_concorrencia.py` com `APITransactionTestCase` (armadilha 10): `test_dois_agendamentos_simultaneos_sobrepostos_criam_uma_so_consulta` (resultados `[201, 409]`, 1 consulta no banco) e `test_agendamento_e_exclusao_simultaneos_nao_deixam_consulta_em_cadastro_inativo` (uma thread agenda, a outra exclui a mesma pessoa profissional; resultados `[201, 409]` ou `[400, 204]`; nunca consulta `agendada` futura com profissional inativo; nunca 500). Cada um: conta e token no `setUp`; barreira de 2; `connection.close()` no `finally`.
  - Cobre: US2-AS5, US6-AS3; FR-008, FR-016; SC-004, SC-005; R2.
  - Commit: `test(consultas): corridas reais de agendamento e exclusão`
- [X] T018 Testes em `apps/consultas/tests/test_transversal.py` (`APITestCase`, `ClienteAutenticadoMixin`, `EnvelopeAssertionsMixin`, `capturar_logs` de `apps/core/tests/utils.py` nos loggers `api` e `django`): `test_metodos_nao_previstos_retornam_405` (subTest `PUT`, `PATCH`, `DELETE` na lista; `POST` no detalhe), `test_todas_as_rotas_exigem_credencial` (SC-002: os 6 pares método × rota sem credencial → 401 no envelope), `test_ciclo_completo_nao_registra_dados_da_consulta_nos_logs` (SC-006, FR-018: agendar, buscar, listar com filtros, remarcar, 409, 400, cancelar; o texto capturado não contém o nome da pessoa atendida nem o nome social da pessoa profissional; cada requisição gerou exatamente um registro em `api.access`).
  - Cobre: FR-002, FR-017, FR-018; SC-002, SC-003, SC-006; edge cases (405).
  - Commit: `test(consultas): 405, credencial em todas as rotas e logs sem dados da consulta`

**Checkpoint**: suíte inteira verde; `poetry run coverage run manage.py test --noinput && poetry run coverage report` ≥ 70%.

---

## Phase 10: Polish (documentação, validação e entrega)

**Purpose**: P7 (documentação viva), quickstart, converge e PR.

- [X] T019 [P] Atualizar `README.md`: "O que esta versão entrega" com a spec 004; nova seção "Consultas" com as 6 operações (tabela do [contrato](contracts/consultas.md)), campos (só o nome social da pessoa atendida), duração e sobreposição, consulta alterável só antes do início, cancelamento lógico, parâmetros da lista e busca por profissional, exemplos de curl do [quickstart.md](quickstart.md) (agendar, buscar a agenda, remarcar, cancelar); na seção de profissionais, a exclusão agora responde 409 com consulta agendada; motivos do 409 na tabela de erros.
  - Cobre: P7 (README na mesma branch que muda endpoints), SC-001.
  - Commit: `docs(readme): rotas de consultas e exclusão de profissional com 409`
- [X] T020 Conferir `AGENTS.md` contra o que foi implementado (stack da 004 entrou em `b5fd688`): acrescentar `filtros.py` em `apps/consultas/` na seção Estrutura e ajustar o que tiver mudado.
  - Cobre: coordenação entre agentes.
  - Commit: `docs(agents): estrutura da app consultas`
- [X] T021 [P] Escrever `docs/adr/0020-consulta-com-nome-social-da-pessoa-atendida-duracao-e-fim-guardado.md` (R1, R4, R5 e clarify: só o nome social da pessoa atendida, duração 15–240 com padrão 50, `fim` guardado porque coluna gerada não é aceita, fuso de Brasília, `UUIDField` + mensagem única para profissional; "Do que abrimos mão": sem contato para avisos, `fim` pode divergir se alguém gravar fora do serviço (restrição só pega `fim <= inicio`), sem duração por tipo de atendimento) e `docs/adr/0021-sobreposicao-e-exclusao-serializadas-por-trava-na-pessoa-profissional.md` (R2, R8: `select_for_update` na linha da pessoa profissional, ordem das travas, por que funciona no *read committed*; "Do que abrimos mão": o banco não garante a sobreposição sozinho (escrita fora do serviço passa), agendamentos da mesma pessoa profissional esperam um pelo outro, `profissionais.services` depende de `consultas.services`). Modelo `docs/adr/0000-modelo.md`, uma página cada; linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7.
  - Commit: `docs(adr): 0020 modelo de consulta e 0021 trava na pessoa profissional`
- [X] T022 [P] Escrever `docs/adr/0022-cancelamento-logico-e-consulta-imutavel-depois-do-inicio.md` (R3, R9 e clarify: `DELETE` cancela, consulta continua visível, alterável só antes do início, sem "realizada", janela de 1 min a 365 dias; "Do que abrimos mão": erro em consulta passada não tem correção pela API, `DELETE` que não apaga pode surpreender, sem desfazer cancelamento) e `docs/adr/0023-busca-por-profissional-como-filtro-da-lista.md` (R6 e clarify: filtro `profissional` na lista, histórico de cadastro inativo visível, inexistente = lista vazia, período por datas no fuso de Brasília, parâmetro vazio ignorado; "Do que abrimos mão": sem rota aninhada, identificador inexistente não dá 404, `COUNT(*)` por página). Linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7.
  - Commit: `docs(adr): 0022 cancelamento lógico e 0023 busca por profissional`
- [X] T023 Atualizar `docs/DECISOES_E_ERROS.md`: M-002 "Resolvida na 004" (ADR 0020/0021); melhorias novas a partir de M-014 (restrição de exclusão com `btree_gist` como segunda garantia contra sobreposição; retenção dos dados de consultas antigas, junto da M-012; schema OpenAPI das rotas de consultas e dos motivos do 409, na 005, junto de M-004, M-009 e M-011; mensagem geral do 409 `conflict` mais genérica, porque "Os dados informados conflitam com um cadastro existente." soa estranha num `DELETE` de consulta cancelada, que não envia dados, achado T1 do analyze); "Dependências adicionadas" sem linha nova (uma frase: a 004 não acrescentou dependência nem extensão); erros encontrados durante a implementação, a partir de E-015 (se houver); seção "Desvios do `tasks.md` na spec 004" (se houver).
  - Cobre: P7, P8.
  - Commit: `docs(decisoes): melhorias, erros e desvios da spec 004; M-002 resolvida`
- [X] T024 Validar pelo [quickstart.md](quickstart.md), passos 1 a 13, com `docker compose up --build` (sem sobrescrever o `.env` local; nunca `docker compose down -v`). Conferir a cobertura total (SC-007 ≥ 70%). Se algum passo falhar, corrigir na tarefa responsável com commit próprio e registrar o erro em `docs/DECISOES_E_ERROS.md`.
  - Cobre: SC-001 a SC-007 (validação manual), quickstart.
  - Commit: nenhum, salvo correções.
- [X] T025 Rodar `/speckit-converge` para conferir o código contra spec, plan e contratos; implementar as tarefas que ele acrescentar antes de seguir.
  - Cobre: fluxo do CLAUDE.md (converge antes do PR).
- [X] T026 Atualizar `docs/ROADMAP.md` (004 "em revisão", coluna "Branch / PR" com `` `004-consultas` · [PR #N](link) ``), criar `specs/004-consultas/handoff.md` pelo modelo do AGENTS.md, rebase na `origin/main` (conflito: PARAR e avisar), push da branch e PR para `main` com `gh`: o que mudou, como testar (curl do quickstart), checklist da Definição de Pronto e o rodapé do Claude Code. Acompanhar a CI até ficar verde; falha vira commit próprio e erro em `docs/DECISOES_E_ERROS.md`. Não fazer merge.
  - Cobre: P6, regra do ROADMAP ("em revisão" ao abrir o PR), CLAUDE.md ("Ao terminar uma spec").
  - Commit: `docs(roadmap): spec 004 em revisão`

---

## Phase 11: Revisão do PR #5 (acrescentada depois do T026)

Tarefas que saíram das duas rodadas de `/code-review high` no PR #5, feitas a pedido da pessoa
responsável, cada uma com teste que falha no código antigo (exceto T031, só de testes) e registro
em `docs/DECISOES_E_ERROS.md`.

- [X] T027 [US3] `?inicio_ate=9999-12-31` respondia 500; sem limite superior na maior data (E-017, `766c636`).
- [X] T028 [US4] [US5] Relógio lido depois das travas em agendar, remarcar e cancelar (E-018, `4cc295f`).
- [X] T029 [US4] `PUT` com o mesmo início não confere a janela (M-018, ADR 0024, `e937161`).
- [X] T030 [US3] Parâmetro de lista repetido → 400 e só com espaços → ignorado, em `apps/core/parametros.py`, usado pelas listas de consultas **e de profissionais** (M-019, M-020, ADR 0025, `a556bd7`). Muda o comportamento da lista da spec 003, por pedido explícito da pessoa responsável; contrato da 003 anotado.
- [X] T031 `AGORA` dos testes de serviço relativo a `timezone.now()` (M-021, `24435e4`).
- [X] T032 [US4] Trocar de pessoa profissional perto do início confere a janela (E-019, ADR 0024 ajustado, `84a2554`).
- [X] T033 [US6] Mensagem do 409 na exclusão cobre consulta em andamento (E-020, `ede7277`).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (T001–T003)**: T001 → T002 → T003.
- **Foundational (T004–T008)**: T004 depende de T003; T005 e T006 dependem de T004 (T006 usa a constante de mensagem de T005); T007 depende de T005 e T006; T008 depende de T007.
- **US1 (T009–T010)**: dependem da fase 2; independentes entre si (o mixin de cliente autenticado vem da 003 por import).
- **US2 (T011)**: depende de T009.
- **US3 (T012)**: depende de T009.
- **US4 (T013–T014)** e **US5 (T015)**: dependem de T009; editam `services.py` e `views.py` (um por vez); T015 usa `_verificar_alteravel` de T013.
- **US6 (T016)**: depende de T005 (`tem_consulta_que_impede_exclusao`) e de T015 (o teste cancela consultas pela API).
- **Concorrência e transversal (T017–T018)**: depois de T016 (todas as rotas e regras existem).
- **Polish (T019–T026)**: T019, T021, T022 em qualquer ordem; T020 depois de T019; T023 depois de T021–T022 (mesmo arquivo); T024 depois de T019; T025 depois de T024; T026 por último.

### User Story Dependencies

- **US1 (P1)**: base das outras (rota, viewset, helpers de teste).
- **US2 (P1)**, **US3 (P1)**: só precisam de US1.
- **US4 (P2)**: só precisa de US1.
- **US5 (P2)**: usa `_verificar_alteravel` de US4.
- **US6 (P2)**: usa o cancelamento de US5 nos testes.

### Parallel Opportunities

Um agente por vez (AGENTS.md), então [P] só indica ordem livre:

- T010 em relação às fases 4 e 5 (arquivo próprio).
- T019, T021 e T022 entre si.

---

## Parallel Example: Polish

```bash
# Ordem livre entre si (arquivos diferentes):
Task: "T019 README com rotas de consultas"
Task: "T021 ADRs 0020 e 0021"
Task: "T022 ADRs 0022 e 0023"
```

---

## Implementation Strategy

### MVP (até a fase 3)

1. Setup + Foundational (T001–T008).
2. Agendar e buscar (T009–T010).
3. **Parar e validar**: agendar com token, buscar, 400, 401 e 404 pela API.

### Entrega incremental

Sobreposição (US2) → lista e busca por profissional (US3) → remarcar (US4) → cancelar (US5) →
exclusão de profissional (US6) → concorrência e transversal → documentação → quickstart →
converge → PR. Cada fase termina com a suíte verde e pode ser o ponto de passagem do bastão.

---

## Rastreabilidade

### Requisitos funcionais

| Requisito | Tarefas |
| --- | --- |
| FR-001 Rotas | T007, T008, T012, T014, T015 |
| FR-002 Token em todas as rotas | T007, T009, T018 |
| FR-003 UUID gerado | T004, T009 |
| FR-004 Campos | T004, T006, T009 |
| FR-005 Sem dados além do nome social; regra de texto | T004, T006, T009 |
| FR-006 Janela de horário | T005, T009, T013, T014 |
| FR-007 Profissional inexistente, fora do formato ou inativo | T005, T006, T009, T016 |
| FR-008 Sobreposição | T005, T011, T013, T017 |
| FR-009 Alterável só antes do início | T013, T014, T015 |
| FR-010 Cancelamento lógico | T015 |
| FR-011 Paginação | T012 |
| FR-012 Ordem | T012 |
| FR-013 Filtros | T012 |
| FR-014 Parâmetros inválidos; filtros só na lista | T010, T012 |
| FR-015 Exclusão de profissional com 409 | T005, T016 |
| FR-016 Agendamento x exclusão simultâneos | T016, T017 |
| FR-017 Envelope e motivos do 409 | T009, T011, T014, T016, T018 |
| FR-018 Logs sem dados da consulta | T018 |
| FR-019 Serviços separados | T005, T013, T015, T016 |

### Critérios de sucesso

| Critério | Tarefas |
| --- | --- |
| SC-001 Ciclo completo em < 5 min pelo quickstart | T019, T024 |
| SC-002 401 em todas as rotas | T009, T010, T012, T014, T015, T018 |
| SC-003 Erros no envelope | T009, T011, T014, T018 |
| SC-004 0 consultas sobrepostas, inclusive em paralelo | T005, T011, T017 |
| SC-005 0 consultas futuras em cadastro inativo | T016, T017 |
| SC-006 0 nomes da pessoa atendida nos logs | T018 |
| SC-007 Cobertura ≥ 70% | T018 (checkpoint), T024 |

### Documentação obrigatória

| Item | Tarefa |
| --- | --- |
| ROADMAP "em implementação" / "em revisão" | T001 / T026 |
| README | T019 |
| AGENTS.md | `b5fd688` (plano); estrutura em T020 |
| ADRs 0020–0021 / 0022–0023 + índice | T021 / T022 |
| Melhorias, erros e desvios em `DECISOES_E_ERROS.md`; M-002 resolvida | T023 |
| Quickstart 1–13 | T024 |
| `/speckit-converge` | T025 |
| Handoff, PR com o que mudou, curl e Definição de Pronto | T026 |
| Revisão do PR #5: E-017 a E-020, M-018 a M-021, ADRs 0024 e 0025 | T027–T033 |

---

## Notes

- Toda tarefa termina com ruff, testes da app, tarefa marcada e commit (CLAUDE.md).
- Se a sessão chegar perto do limite: parar ao fim da tarefa atual, atualizar
  `specs/004-consultas/handoff.md` pelo modelo do AGENTS.md e fazer o commit
  `chore(handoff): 004 após tarefa <ID>`.
- Ao assumir depois de outro agente: rotina de assumir do AGENTS.md antes de qualquer código.
