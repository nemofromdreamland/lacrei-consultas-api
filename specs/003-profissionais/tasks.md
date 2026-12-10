---

description: "Lista de tarefas da spec 003-profissionais"
---

# Tasks: Cadastro de profissionais de saúde

**Input**: documentos de design em `specs/003-profissionais/` (spec.md, plan.md, research.md,
data-model.md, contracts/, quickstart.md)

**Prerequisites**: constituição 1.2.0 e `/speckit-analyze` sem achados CRITICAL (constituição,
Fluxo de Desenvolvimento). Banco no ar (`docker compose up -d db`).

**Tests**: obrigatórios (constituição P2). Toda tarefa de código traz seus testes `APITestCase` em
`apps/<app>/tests/`, um teste por comportamento, com nome que descreve o comportamento, sempre
contra PostgreSQL (nunca SQLite). Datas relativas a `timezone.now()`.

**Organization**: setup → fundação (envelope 409, paginação, modelo, serviços, serializer) → uma
fase por história. O viewset cresce por história: US1 traz criar e buscar, US2 a lista, US3 a
atualização, US4 a exclusão; US5 prova o 409 pela API e com concorrência real. Ordem igual à
"Ordem sugerida de implementação" do [plan.md](plan.md).

## Formato: `[ID] [P?] [Story] [compartilhado?] Descrição`

- **[P]**: não depende de nenhuma tarefa incompleta e toca arquivos que nenhuma outra tarefa
  aberta toca. Só um agente implementa por vez (AGENTS.md); o [P] só indica ordem livre.
- **[USn]**: história da spec atendida pela tarefa.
- **[compartilhado]**: edita arquivo compartilhado. Nesta spec, **só** `config/settings/base.py`
  (T003) e `config/urls.py` (T010), os dois da tabela "Arquivos compartilhados" do plan.md.
  Sempre em commit separado do código de app e citado no handoff. Qualquer outro arquivo
  compartilhado exige confirmação.

## Regras que valem para todas as tarefas

- **Uma tarefa = um assunto = um commit** em Conventional Commits com escopo, usando a mensagem
  sugerida, com o rodapé `Co-Authored-By` do agente. Marque a tarefa como `[X]` neste arquivo no
  mesmo commit.
- **Antes de cada commit**: `poetry run ruff check .`, `poetry run ruff format --check .` e os
  testes da app alterada (`poetry run python manage.py test apps.profissionais --noinput` e/ou
  `apps.core`), com o banco no ar. **Todo commit deixa a suíte inteira verde**; rode a suíte
  inteira ao fim de cada fase. Nunca duas execuções de teste ao mesmo tempo.
- **Dependências**: nenhuma nova. `django-filter` está fora (R7); qualquer pacote exige
  confirmação.
- **Arquivos com LF** (conferir com `grep -c $'\r' <arquivo>`, esperado 0).
- **Fora de escopo** (não implementar): consultas, chave estrangeira ou verificação de consultas
  futuras (só a docstring do ponto único, T007), reativação de cadastro, permissões por papel,
  rota raiz `/api/v1/`, drf-spectacular/OpenAPI, logs de domínio, mudanças em `Dockerfile`,
  compose, entrypoint, workflows, `.env.example`, `pyproject.toml`.
- **Proibido**: `raw()`, `extra()`, `cursor()`, SQL em string (use `Lower`, `Replace`, `Collate`,
  `Value` do ORM); `AllowAny`; ler `request.data` ou `request.query_params` sem serializer;
  `# noqa` sem justificativa; logar dado do cadastro, corpo ou query string; campo de nome civil;
  expor `ativo` na API.
- Mensagens para pessoas em português do Brasil com linguagem neutra; códigos de erro em inglês;
  nomes de campos em português, como em [data-model.md](data-model.md).

## Armadilhas conhecidas (da pesquisa)

1. **Collation**: o banco do compose usa `en_US.utf8` com provedor `libc` do Alpine, que ordena
   por byte (`Ana Bruno Zé ana carla Álvaro`). Toda ordenação por `nome_social` usa
   `Collate("nome_social", "pt-BR-x-icu")` (R6). Nunca `Meta.ordering` no modelo.
2. **`OrderingFilter` do DRF ignora campo inválido em silêncio**; a spec pede 400. O filtro de
   ordem é próprio (T012), nunca o `OrderingFilter`.
3. **Normalização no banco, não em Python**: a verificação prévia compara
   `Lower(Replace(F("registro_profissional"), Value(" "), Value("")))` com a mesma expressão
   aplicada a `Value(registro)`, e `Lower(F("email"))` com `Lower(Value(email))`. Normalizar em
   Python (`str.lower`) pode divergir do `lower()` do PostgreSQL e da restrição.
4. **`IntegrityError` capturada fora do `transaction.atomic()`**: o `try/except` envolve o bloco
   `with transaction.atomic():`, nunca fica dentro dele (senão a transação fica quebrada). O nome
   da restrição vem de `exc.__cause__.diag.constraint_name` (psycopg 3, conferido); nome
   desconhecido → `raise` de novo.
5. **DRF não cria validador para restrição só com expressões** (R2, conferido): não espere 400 de
   unicidade do serializer; o 409 é todo do serviço.
6. **Optional vazio não roda validadores**: no `CharField` do DRF, `""` com `allow_blank=True`
   retorna antes dos validadores; o `RegexValidator` do telefone só roda quando preenchido
   (comportamento desejado; não "corrigir").
7. **Thread nos testes de concorrência**: cada thread usa a própria conexão do Django; feche com
   `connection.close()` no `finally` da thread, senão o `flush` do `APITransactionTestCase` trava.
   Use `threading.Barrier(2)` para soltar os dois pedidos juntos. Nunca rode esse teste em
   paralelo com outra execução de testes.
8. **Mensagens conferidas no ambiente**: `EmailValidator` → "Insira um endereço de email
   válido."; `ChoiceField` → `"<valor>" não é uma escolha válida.`. Os testes conferem o
   **código** do erro (`invalid`, `invalid_choice`, `blank`, `required`, `max_length`) via
   `response.data` quando possível, e o texto só para as mensagens próprias desta spec.

---

## Phase 1: Setup

**Purpose**: status do roadmap e a app registrada.

- [X] T001 Atualizar `docs/ROADMAP.md`: linha `003-profissionais` com status "em implementação" (coluna "Branch / PR" continua `003-profissionais`). Antes, confirmar que o `/speckit-analyze` rodou sem achados CRITICAL; se não, PARAR e avisar.
  - Cobre: regra do `docs/ROADMAP.md` ("em implementação" ao começar o `/speckit-implement`).
  - Commit: `docs(roadmap): spec 003 em implementação`
- [X] T002 Criar o esqueleto da app: `apps/profissionais/__init__.py` (vazio), `apps/profissionais/apps.py` com `ProfissionaisConfig(AppConfig)` (`name = "apps.profissionais"`, `verbose_name = "Profissionais"`), `apps/profissionais/migrations/__init__.py` e `apps/profissionais/tests/__init__.py` (vazios). Nada de modelo ainda.
  - Cobre: plan.md (Structure Decision). Verificação: suíte verde (a app ainda não está instalada).
  - Commit: `feat(profissionais): esqueleto da app`
- [X] T003 [compartilhado] Em `config/settings/base.py`, acrescentar `"apps.profissionais"` ao fim de `INSTALLED_APPS` (depois de `"apps.core"`). Nada mais.
  - Cobre: plan.md (Arquivos compartilhados). Verificação: `poetry run python manage.py check` sem problemas; suíte verde.
  - Commit: `build(config): instala a app profissionais`

**Checkpoint**: app instalada, sem modelo nem rota.

---

## Phase 2: Foundational (envelope 409, paginação, modelo, serviços, serializer)

**Purpose**: tudo o que as cinco histórias usam.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase.

- [X] T004 [P] Em `apps/core/exceptions.py`, criar `ConflictError(exceptions.APIException)` com `status_code = 409`, `default_code = "conflict"`, `default_detail = "Conflito."` e `__init__(self, details: dict[str, list[str]] | None = None) -> None` que guarda `self.details = details` (docstring: usada pelos serviços para regra de negócio; `details` escrito pelo serviço, nunca copiado de exceção do banco). Acrescentar `"conflict": "Os dados informados conflitam com um cadastro existente."` a `MENSAGENS`. No `api_exception_handler`, no ramo não-`ValidationError`, passar `details` quando `isinstance(exc, ConflictError)`: `montar_envelope(str(exc.default_code), exc.status_code, exc.details)` ([contracts/erros.md](contracts/erros.md)). Testes em `apps/core/tests/test_erros.py`, com uma view de teste em `apps/core/tests/urls_falha.py` que levanta `ConflictError({"campo": ["Mensagem."]})` (sem autenticação, como as outras views desse arquivo): `test_conflict_error_responde_409_no_envelope_com_details` (`assertEnvelope(..., 409, "conflict")`, `message` da tabela, `details == {"campo": ["Mensagem."]}`) e `test_conflict_error_sem_details_responde_details_nulo`.
  - Cobre: FR-008 (resposta 409), FR-014, R8.
  - Commit: `feat(core): ConflictError responde 409 conflict no envelope com details`
- [X] T005 [P] Criar `apps/core/paginacao.py` com `PaginacaoPadrao(PageNumberPagination)`: `page_size = 20`, `page_size_query_param = "page_size"`, `max_page_size = 100` (docstring citando FR-009 e R5: tamanho inválido cai no padrão, acima de 100 vira 100, página inválida vira 404 `not_found` pelo handler). Testes em `apps/core/tests/test_paginacao.py` com `APIRequestFactory` + `Request` e uma lista Python de 45 itens: `test_pagina_padrao_tem_20_itens`, `test_page_size_escolhido_e_respeitado`, `test_page_size_acima_de_100_vira_100` (lista de 150), `test_page_size_invalido_usa_o_padrao` (subTest `0`, `-1`, `abc`), `test_pagina_inexistente_levanta_not_found` (`page=99` e `page=abc` levantam `rest_framework.exceptions.NotFound`).
  - Cobre: FR-009, R5.
  - Commit: `feat(core): paginação padrão por número de página (20, até 100)`
- [X] T006 Criar `apps/profissionais/models.py` conforme [data-model.md](data-model.md#profissional):
  - `Profissao(models.TextChoices)` com exatamente: `MEDICINA = "medicina", "Medicina"`, `PSICOLOGIA = "psicologia", "Psicologia"`, `ENFERMAGEM = "enfermagem", "Enfermagem"`, `NUTRICAO = "nutricao", "Nutrição"`, `FISIOTERAPIA = "fisioterapia", "Fisioterapia"`, `ODONTOLOGIA = "odontologia", "Odontologia"`, `FONOAUDIOLOGIA = "fonoaudiologia", "Fonoaudiologia"`, `TERAPIA_OCUPACIONAL = "terapia_ocupacional", "Terapia ocupacional"`, `SERVICO_SOCIAL = "servico_social", "Serviço social"`, `OUTRA = "outra", "Outra"`.
  - `UF(models.TextChoices)` com as 27 siglas: `AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO` (valor e rótulo iguais à sigla).
  - `Profissional(models.Model)`: `id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`; `nome_social = CharField(max_length=120)`; `pronomes = CharField(max_length=30, blank=True, default="")`; `profissao = CharField(max_length=30, choices=Profissao.choices)`; `registro_profissional = CharField(max_length=30)`; `logradouro = CharField(max_length=200)`; `numero = CharField(max_length=20)`; `complemento = CharField(max_length=100, blank=True, default="")`; `bairro = CharField(max_length=100)`; `cidade = CharField(max_length=100)`; `uf = CharField(max_length=2, choices=UF.choices)`; `cep = CharField(max_length=8)`; `email = CharField(max_length=254)`; `telefone = CharField(max_length=11, blank=True, default="")`; `ativo = BooleanField(default=True)`; `criado_em = DateTimeField(auto_now_add=True)`; `atualizado_em = DateTimeField(auto_now=True)`. Sem `null=True` em nenhum campo, sem `Meta.ordering` (armadilha 1), sem nome civil.
  - `Meta.constraints`: `UniqueConstraint(Lower(Replace("registro_profissional", Value(" "), Value(""))), condition=Q(ativo=True), name="profissional_registro_unico_ativo")` e `UniqueConstraint(Lower("email"), condition=Q(ativo=True), name="profissional_email_unico_ativo")`. Exportar os dois nomes como constantes do módulo (`RESTRICAO_REGISTRO`, `RESTRICAO_EMAIL`), usadas em T007. `__str__` devolve `nome_social`.
  - Gerar `apps/profissionais/migrations/0001_initial.py` com `poetry run python manage.py makemigrations profissionais` (nunca escrever à mão) e conferir `poetry run python manage.py makemigrations --check --dry-run` sem mudanças.
  - Testes em `apps/profissionais/tests/test_modelo.py` (`TestCase`, criando pelo ORM com um helper local de dados mínimos): `test_id_e_uuid_gerado_automaticamente`, `test_opcionais_tem_texto_vazio_por_padrao` (`pronomes`, `complemento`, `telefone` == `""`), `test_cadastro_novo_e_ativo`, `test_banco_recusa_registro_repetido_com_outra_caixa_e_espacos` (`CRP 06/12345` e `crp06/12345` → `IntegrityError` dentro de `transaction.atomic()`), `test_banco_recusa_email_repetido_com_outra_caixa`, `test_cadastro_inativo_nao_bloqueia_registro_nem_email`, `test_registro_com_espaco_unicode_conta_como_diferente` (U+00A0; documenta a limitação de R2).
  - Cobre: FR-003, FR-004, FR-005 (estrutura), FR-007, FR-008 (garantia no banco), FR-012 (campo `ativo`), R1, R2.
  - Commit: `feat(profissionais): modelo Profissional com unicidade parcial de registro e e-mail`
- [X] T007 Criar `apps/profissionais/services.py` (type hints e docstrings; nenhum log) conforme [data-model.md](data-model.md#camada-de-serviços-appsprofissionaisservicespy):
  - Constantes de mensagem: `MENSAGEM_REGISTRO_EM_USO = "Já existe um cadastro ativo com este registro profissional."` e `MENSAGEM_EMAIL_EM_USO = "Já existe um cadastro ativo com este e-mail."`.
  - `conflitos_de_unicidade(registro: str, email: str, ignorar_id: uuid.UUID | None = None) -> dict[str, list[str]]`: consulta só `ativo=True`, exclui `ignorar_id`, compara no banco (armadilha 3); devolve `{"registro_profissional": [...]}` e/ou `{"email": [...]}`, ou `{}`.
  - `criar_profissional(dados: dict[str, Any]) -> Profissional`: chama `conflitos_de_unicidade`; se houver, `raise ConflictError(conflitos)`; senão grava com `Profissional.objects.create(**dados)` dentro de `transaction.atomic()`; `IntegrityError` tratada como na armadilha 4 por um helper privado `_conflito_da_restricao(exc) -> ConflictError | None` que mapeia `RESTRICAO_REGISTRO` → campo `registro_profissional` e `RESTRICAO_EMAIL` → `email`.
  - `atualizar_profissional(profissional: Profissional, dados: dict[str, Any]) -> Profissional`: valores finais = `dados.get(campo, getattr(profissional, campo))` para registro e e-mail; `conflitos_de_unicidade(..., ignorar_id=profissional.pk)`; aplica `dados` com `setattr` e `save()` dentro de `transaction.atomic()`, com o mesmo tratamento de `IntegrityError`.
  - `excluir_profissional(profissional_id: uuid.UUID) -> None`: `Profissional.objects.filter(pk=profissional_id, ativo=True).update(ativo=False, atualizado_em=timezone.now())`; 0 linhas → `raise NotFound()`. Docstring: "Ponto único da regra de exclusão. A spec 004 acrescenta aqui, antes da atualização, a recusa com ConflictError (409) quando houver consulta futura ligada ao cadastro (FR-013, ADR 0018)." Nada sobre consultas no código.
  - Testes em `apps/profissionais/tests/test_services.py` (`TestCase`, sem HTTP): `test_sem_conflito_devolve_dicionario_vazio`, `test_conflito_de_registro_ignora_caixa_e_espacos`, `test_conflito_de_email_ignora_caixa`, `test_conflito_nos_dois_campos_traz_os_dois`, `test_conflito_ignora_cadastro_inativo`, `test_conflito_ignora_o_proprio_cadastro_na_atualizacao`, `test_criar_com_conflito_levanta_conflict_error_e_nao_grava`, `test_criar_quando_o_banco_recusa_converte_em_conflict_error` (com `mock.patch` de `conflitos_de_unicidade` devolvendo `{}` e um cadastro igual já gravado; confere `details` com o campo certo), `test_integrity_error_de_outra_restricao_e_relancada` (mock de `_conflito_da_restricao` devolvendo `None` ou `IntegrityError` sem `diag` → `IntegrityError` propagada), `test_atualizar_com_registro_de_outro_levanta_conflict_error`, `test_atualizar_mantendo_os_proprios_valores_funciona`, `test_excluir_marca_inativo_e_atualiza_data`, `test_excluir_inativo_ou_inexistente_levanta_not_found`.
  - Cobre: FR-008, FR-012, FR-013 (ponto único), FR-016, R2, R3.
  - Commit: `feat(profissionais): serviços de unicidade, criação, atualização e exclusão lógica`
- [X] T008 Criar `apps/profissionais/serializers.py` conforme [contracts/profissionais.md](contracts/profissionais.md#corpo-de-criação-e-atualização) e R4:
  - `CampoUF(SanitizedCharField)`: `__init__` fixa `max_length=2`; `to_internal_value` chama o `super()`, converte com `.upper()` e falha com `"invalida"` se não estiver em `UF.values`; `default_error_messages` acrescenta `"invalida": "Informe a sigla de uma unidade da federação (ex.: SP)."`. Reutilizado pelo filtro em T012.
  - `ProfissionalSerializer(serializers.ModelSerializer)`, `Meta.model = Profissional`, `Meta.fields = ("id", "nome_social", "pronomes", "profissao", "registro_profissional", "logradouro", "numero", "complemento", "bairro", "cidade", "uf", "cep", "email", "telefone", "criado_em", "atualizado_em")`, `read_only_fields = ("id", "criado_em", "atualizado_em")`. Campos declarados explicitamente: `nome_social = SanitizedCharField(max_length=120)`; `pronomes = SanitizedCharField(max_length=30, required=False, allow_blank=True)`; `profissao = ChoiceField(choices=Profissao.choices)`; `registro_profissional = SanitizedCharField(max_length=30)`; `logradouro = SanitizedCharField(max_length=200)`; `numero = SanitizedCharField(max_length=20)`; `complemento = SanitizedCharField(max_length=100, required=False, allow_blank=True)`; `bairro = SanitizedCharField(max_length=100)`; `cidade = SanitizedCharField(max_length=100)`; `uf = CampoUF()`; `cep = SanitizedCharField(max_length=8, validators=[RegexValidator(r"^\d{8}$", "Informe o CEP com 8 dígitos, sem hífen.")])`; `email = SanitizedCharField(max_length=254, validators=[EmailValidator()])`; `telefone = SanitizedCharField(max_length=11, required=False, allow_blank=True, validators=[RegexValidator(r"^\d{10,11}$", "Informe o telefone com DDD, só números (10 ou 11 dígitos).")])`. Sem `create`/`update` próprios: a view chama os serviços (T009).
  - Testes em `apps/profissionais/tests/test_serializers.py` (`TestCase`, só `is_valid()`/`errors`), com `dados_validos()` de `apps/profissionais/tests/utils.py` (criar agora: função `dados_validos(**sobrescritos) -> dict` com os valores do exemplo do contrato, `registro_profissional` e `email` únicos por chamada via contador): `test_dados_validos_passam`, `test_obrigatorios_ausentes_dao_required` (subTest por campo obrigatório), `test_opcionais_podem_faltar_ou_vir_vazios`, `test_texto_so_com_espacos_em_obrigatorio_da_blank`, `test_espacos_nas_pontas_sao_removidos`, `test_html_e_controle_sao_recusados` (subTest `<b>x</b>`, `&lt;script&gt;`, `"a\x07b"` em `nome_social` e `cidade`), `test_tamanho_maximo_por_campo` (subTest com cada limite + 1), `test_profissao_fora_da_lista_da_invalid_choice`, `test_uf_minuscula_vira_maiuscula`, `test_uf_inexistente_e_recusada`, `test_cep_fora_do_formato_e_recusado` (subTest `01310-100`, `1234567`, `abcdefgh`), `test_telefone_fora_do_formato_e_recusado` (subTest `123`, `119999900001`, `(11)99999-0000`), `test_email_invalido_e_recusado`, `test_campos_desconhecidos_e_nome_civil_sao_ignorados` (`validated_data` sem `nome_civil`, `ativo`, `id`, `criado_em`).
  - Cobre: FR-004, FR-005, FR-006, FR-007, SC-004 (parte), R4.
  - Commit: `feat(profissionais): serializer com regra de texto e validação dos campos`

**Checkpoint**: modelo, regras e validação prontos e testados sem HTTP.

---

## Phase 3: User Story 1 - Cadastrar e consultar uma pessoa profissional (Priority: P1) 🎯 MVP

**Goal**: `POST /api/v1/profissionais/` e `GET /api/v1/profissionais/<id>/` com token.

**Independent Test**: criar com token, receber 201 com `id`, buscar pelo `id` e receber os mesmos
dados; sem token, 401; `id` inexistente ou não UUID, 404.

- [X] T009 [US1] Criar `apps/profissionais/views.py` com `ProfissionalViewSet(mixins.CreateModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet)`: `serializer_class = ProfissionalSerializer`; `get_queryset()` devolve `Profissional.objects.filter(ativo=True)`; `perform_create(serializer)` faz `serializer.instance = criar_profissional(serializer.validated_data)`. Sem `permission_classes` nem `authentication_classes` (herdam o padrão global: `IsAuthenticated` + JWT). Criar `apps/profissionais/urls.py` com `SimpleRouter()` (barra final padrão), `router.register("profissionais", ProfissionalViewSet, basename="profissional")` e `urlpatterns = router.urls`. **T009 só fica pronta junto com T010 e T011** (os testes HTTP precisam da rota ligada).
  - Cobre: FR-001 (criar e buscar), FR-002, FR-003, R9.
  - Commit: `feat(profissionais): viewset e rotas de criação e busca`
- [X] T010 [US1] [compartilhado] Em `config/urls.py`, acrescentar `path("api/v1/", include("apps.profissionais.urls"))` depois do include de `apps.core.urls`. Nada mais.
  - Cobre: FR-001, plan.md (Arquivos compartilhados). Verificação: suíte verde; o teste `test_rota_da_lista_e_api_v1_profissionais` de T011 confere `reverse("profissional-list") == "/api/v1/profissionais/"`.
  - Commit: `build(config): rotas de profissionais em /api/v1/`
- [X] T011 [US1] Acrescentar a `apps/profissionais/tests/utils.py` o mixin `ClienteAutenticadoMixin` (cria uma conta com `User.objects.create_user`, obtém o token pela rota `token_obter` da 002 e chama `self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")`; nome da senha sem `password`/`token` em constante, armadilha E-011 da 002) e a função `criar_no_banco(**sobrescritos) -> Profissional`. Testes com `APITestCase` + `EnvelopeAssertionsMixin` (de `apps/core/tests/utils.py`):
  - `apps/profissionais/tests/test_criar.py`: `test_rota_da_lista_e_api_v1_profissionais`, `test_cria_com_dados_validos_retorna_201_com_id_uuid` (confere todos os campos do contrato), `test_cria_remove_espacos_e_guarda_uf_em_maiusculas`, `test_cria_com_opcionais_ausentes_devolve_texto_vazio`, `test_resposta_nao_tem_ativo_nem_nome_civil`, `test_nome_civil_e_campos_desconhecidos_nao_sao_gravados` (SC-004: confere a resposta e o banco), `test_id_e_datas_enviados_sao_ignorados`, `test_cria_sem_campo_obrigatorio_retorna_400_validation_error` (`details` com o campo; nada gravado), `test_cria_com_html_retorna_400`, `test_corpo_que_nao_e_json_retorna_400_parse_error`, `test_corpo_lista_retorna_400`, `test_cria_sem_credencial_retorna_401_e_nao_grava` (`not_authenticated`), `test_cria_com_token_invalido_retorna_401_token_not_valid`.
  - `apps/profissionais/tests/test_buscar.py`: `test_busca_existente_retorna_200_com_os_dados`, `test_busca_id_inexistente_retorna_404_not_found`, `test_busca_id_que_nao_e_uuid_retorna_404`, `test_busca_cadastro_inativo_retorna_404` (inativo criado pelo ORM), `test_busca_sem_credencial_retorna_401`, `test_rota_sem_barra_final_retorna_404`.
  - Cobre: US1-AS1 a AS6, FR-001 a FR-007, FR-014, SC-002 (POST e GET detalhe), SC-003, SC-004.
  - Commit: `test(profissionais): criação e busca pela API`

**Checkpoint**: MVP — criar e buscar com token, com validação e envelope.

---

## Phase 4: User Story 2 - Listar profissionais (Priority: P1)

**Goal**: `GET /api/v1/profissionais/` paginado, ordenado e filtrado.

**Independent Test**: com 25 cadastros, a lista traz `count` 25, 20 itens em ordem alfabética
correta e `next`; filtros e ordem funcionam; parâmetro inválido dá 400; página inexistente 404.

- [X] T012 [US2] Criar `apps/profissionais/filtros.py` conforme [contracts/profissionais.md](contracts/profissionais.md#lista) e R6/R7:
  - `CAMPOS_DE_ORDEM = {"nome_social": Collate("nome_social", "pt-BR-x-icu"), "criado_em": F("criado_em"), "atualizado_em": F("atualizado_em")}` e `ORDEM_PADRAO = "nome_social"`.
  - `FiltrosProfissionaisSerializer(serializers.Serializer)` com todos os campos `required=False`, `allow_blank=True`: `profissao = ChoiceField(choices=Profissao.choices)`, `uf = CampoUF()`, `cidade = SanitizedCharField(max_length=100)`, `q = SanitizedCharField(max_length=120)`, `ordering = SanitizedCharField(max_length=100)` com `validate_ordering` que separa por vírgula, remove espaços nas pontas de cada termo e aceita só termos `campo` ou `-campo` com `campo` em `CAMPOS_DE_ORDEM` (senão `ValidationError("Ordem inválida. Use nome_social, criado_em ou atualizado_em, com '-' para ordem decrescente.")`); devolve a lista de termos.
  - `FiltroProfissionais(BaseFilterBackend)` com `filter_queryset(request, queryset, view)`: valida `FiltrosProfissionaisSerializer(data=request.query_params)` com `is_valid(raise_exception=True)`; ignora valores vazios; aplica `profissao` (igualdade), `uf` (igualdade, já em maiúsculas), `cidade` (`cidade__iexact`), `q` (`nome_social__icontains`); ordena pelos termos pedidos (ou `ORDEM_PADRAO`) convertidos em `expressao.asc()`/`.desc()`, sempre terminando em `"id"` (armadilhas 1 e 2).
  - Na view (T009), acrescentar `mixins.ListModelMixin`, `filter_backends = [FiltroProfissionais]` e `pagination_class = PaginacaoPadrao`.
  - Testes em `apps/profissionais/tests/test_listar.py` (`APITestCase`, `ClienteAutenticadoMixin`, cadastros por `criar_no_banco`): `test_lista_vazia_retorna_count_zero_e_results_vazio`, `test_lista_25_cadastros_traz_20_e_link_da_pagina_2`, `test_segunda_pagina_traz_os_5_restantes`, `test_page_size_escolhido_e_respeitado`, `test_page_size_acima_de_100_vira_100`, `test_pagina_inexistente_retorna_404_not_found` (subTest `99`, `abc`), `test_ordem_padrao_e_alfabetica_com_acento_e_caixa` (`carla`, `Zé`, `Bruno`, `Álvaro`, `Ana`, `ana` → `Álvaro`, `ana`, `Ana`, `Bruno`, `carla`, `Zé`, com `ana`/`Ana` desempatados por `id`), `test_ordering_decrescente_por_criado_em`, `test_ordering_com_varios_campos`, `test_ordering_invalido_retorna_400_com_details_ordering` (subTest `email`, `cpf`, `--nome_social`, `nome_social,`), `test_nomes_iguais_nao_se_repetem_entre_paginas` (25 com o mesmo nome social, `page_size=10`: os 25 `id` aparecem uma vez cada), `test_filtra_por_profissao`, `test_filtra_por_uf_em_minusculas`, `test_filtra_por_cidade_sem_diferenca_de_caixa`, `test_cidade_com_acento_diferente_nao_casa`, `test_busca_q_por_trecho_do_nome_sem_diferenca_de_caixa`, `test_q_com_porcento_e_sublinhado_e_tratado_como_texto` (`q=%` não traz tudo), `test_filtros_combinados_exigem_todos`, `test_profissao_fora_da_lista_retorna_400`, `test_uf_inexistente_retorna_400`, `test_q_com_html_retorna_400`, `test_parametro_vazio_e_ignorado`, `test_filtro_invalido_tem_precedencia_sobre_pagina_invalida`, `test_lista_nao_traz_inativos`, `test_lista_sem_credencial_retorna_401`.
  - Cobre: US2-AS1 a AS6, FR-009, FR-009a, FR-010, FR-011, SC-002 (GET lista), R5–R7.
  - Commit: `feat(profissionais): lista paginada, ordenada e filtrada`

**Checkpoint**: US1 e US2 completas.

---

## Phase 5: User Story 3 - Atualizar um cadastro (Priority: P2)

**Goal**: `PUT` e `PATCH` em `/api/v1/profissionais/<id>/`.

**Independent Test**: `PATCH` de um campo muda só ele; `PUT` completo atualiza; inválido dá 400
sem mudar nada; inexistente ou inativo dá 404; sem token 401.

- [X] T013 [US3] Na view, acrescentar `mixins.UpdateModelMixin` e `perform_update(serializer)` que faz `serializer.instance = atualizar_profissional(serializer.instance, serializer.validated_data)`. Testes em `apps/profissionais/tests/test_atualizar.py`: `test_put_completo_retorna_200_atualizado`, `test_put_sem_obrigatorio_retorna_400_e_nao_muda`, `test_put_omitindo_opcional_mantem_o_valor`, `test_patch_muda_so_o_campo_enviado`, `test_patch_apaga_opcional_com_texto_vazio`, `test_patch_invalido_retorna_400_e_nao_muda`, `test_patch_atualiza_atualizado_em_e_mantem_criado_em`, `test_id_datas_e_ativo_enviados_sao_ignorados`, `test_atualizar_inexistente_retorna_404`, `test_atualizar_inativo_retorna_404`, `test_put_e_patch_sem_credencial_retornam_401` (subTest por método).
  - Cobre: US3-AS1 a AS6, FR-001 (atualização), FR-007, SC-002 (PUT, PATCH).
  - Commit: `feat(profissionais): atualização completa e parcial`

---

## Phase 6: User Story 4 - Excluir um cadastro (Priority: P2)

**Goal**: `DELETE /api/v1/profissionais/<id>/` com exclusão lógica.

**Independent Test**: excluir dá 204; o cadastro some da busca, da lista e da atualização,
continua no banco como inativo, e um cadastro novo com o mesmo registro e e-mail é aceito.

- [X] T014 [US4] Na view, acrescentar `mixins.DestroyModelMixin` e sobrescrever `destroy(request, *args, **kwargs)`: `excluir_profissional(self.get_object().pk)` e `Response(status=204)` (`get_object` garante 404 para inexistente, inativo ou id fora do formato). Testes em `apps/profissionais/tests/test_excluir.py`: `test_excluir_retorna_204_sem_corpo`, `test_excluido_continua_no_banco_como_inativo`, `test_excluido_some_da_busca_da_lista_e_da_atualizacao`, `test_excluir_de_novo_retorna_404`, `test_excluir_inexistente_retorna_404`, `test_recadastro_com_mesmo_registro_e_email_retorna_201_com_outro_id`, `test_excluir_sem_credencial_retorna_401_e_nao_muda`.
  - Cobre: US4-AS1 a AS4, FR-001 (exclusão), FR-012, SC-002 (DELETE).
  - Commit: `feat(profissionais): exclusão lógica`

---

## Phase 7: User Story 5 - Recusar cadastro duplicado (Priority: P2)

**Goal**: 409 `conflict` pela API, inclusive com pedidos simultâneos.

**Independent Test**: segundo cadastro com o mesmo registro (outra grafia) ou e-mail (outra caixa)
dá 409 com o campo em `details`; atualização para dado de outro dá 409; corrida dá 1 cadastro.

- [X] T015 [US5] Testes em `apps/profissionais/tests/test_unicidade.py` (`APITestCase`, `EnvelopeAssertionsMixin`): `test_criar_com_registro_de_outro_em_outra_grafia_retorna_409` (`CRP 06/12345` × `crp06/12345`; `assertEnvelope(..., 409, "conflict")`, `details == {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]}`, nada gravado), `test_criar_com_email_de_outro_em_maiusculas_retorna_409`, `test_criar_com_os_dois_em_uso_traz_os_dois_campos`, `test_atualizar_com_registro_de_outro_retorna_409_e_nao_muda` (PUT e PATCH), `test_atualizar_mantendo_os_proprios_valores_retorna_200`, `test_409_nao_revela_id_nem_dados_do_outro_cadastro` (o texto da resposta não contém o `id` nem o nome social do primeiro), `test_corrida_simulada_retorna_409_e_um_so_cadastro` (`mock.patch("apps.profissionais.services.conflitos_de_unicidade", return_value={})` com um cadastro igual já gravado → 409 com o campo certo; armadilha 4). Ajustar código só se algum teste revelar defeito.
  - Cobre: US5-AS1 a AS4, FR-008, SC-003 (409).
  - Commit: `test(profissionais): 409 de unicidade pela API`
- [X] T016 [US5] Teste em `apps/profissionais/tests/test_concorrencia.py` com `APITransactionTestCase` (armadilha 7): `test_dois_pedidos_simultaneos_com_o_mesmo_registro_criam_um_so_cadastro` e `test_dois_pedidos_simultaneos_com_o_mesmo_email_criam_um_so_cadastro`. Cada um: uma conta e um token criados no `setUp`; duas threads, cada uma com o próprio `APIClient`, esperam no `threading.Barrier(2)` e fazem o `POST`; `connection.close()` no `finally`; depois, `sorted(status) == [201, 409]` e `Profissional.objects.count() == 1`. Nenhum `sleep`.
  - Cobre: US5-AS5, SC-006.
  - Commit: `test(profissionais): pedidos simultâneos criam um só cadastro`

---

## Phase 8: Transversal (rotas, envelope e logs)

- [X] T017 Testes em `apps/profissionais/tests/test_transversal.py` (`APITestCase`, `ClienteAutenticadoMixin`, `EnvelopeAssertionsMixin`, `CapturaJson` de `apps/core/tests/utils.py` presa aos loggers `api` e `django`):
  - `test_metodos_nao_previstos_retornam_405` (subTest: `PUT`, `PATCH` e `DELETE` na lista; `POST` no detalhe; `assertEnvelope(..., 405, "method_not_allowed")`).
  - `test_todas_as_rotas_exigem_credencial` (SC-002: subTest pelos 6 pares método × rota, sem credencial → 401 no envelope).
  - `test_ciclo_completo_nao_registra_dados_do_cadastro_nos_logs` (SC-005, FR-015): criar, buscar, listar com `q` e `cidade`, atualizar, conflito 409, validação 400 e excluir, capturando os logs; o texto capturado não contém nome social, e-mail, telefone, logradouro, registro, `cidade` nem `q` de teste; cada requisição gerou exatamente um registro em `api.access`.
  - Cobre: FR-002, FR-014, FR-015, SC-002, SC-003, SC-005, edge cases (405, sem barra final já em T011).
  - Commit: `test(profissionais): 405, credencial em todas as rotas e logs sem dados do cadastro`

**Checkpoint**: suíte inteira verde; `poetry run coverage run manage.py test --noinput && poetry run coverage report` ≥ 70%.

---

## Phase 9: Polish (documentação, validação e entrega)

**Purpose**: P7 (documentação viva), quickstart, converge e PR.

- [X] T018 [P] Atualizar `README.md`: "O que esta versão entrega" com a spec 003; nova seção "Profissionais" com as 6 operações (tabela do [contrato](contracts/profissionais.md)), campos e regras (nome social principal, sem nome civil, listas fechadas de profissão e UF, formatos de CEP e telefone), unicidade e 409, exclusão lógica, parâmetros da lista (paginação, `ordering`, filtros) e exemplos de curl do [quickstart.md](quickstart.md) (criar, listar com filtro, atualizar, excluir); código de erro novo `conflict` na tabela de erros.
  - Cobre: P7 (README na mesma branch que muda endpoints), SC-001.
  - Commit: `docs(readme): rotas de profissionais`
- [X] T019 Conferir `AGENTS.md` contra o que foi implementado (contexto da 003 entrou em `3b6dd02`): se algum caminho ou comando mudou, atualizar; senão, nenhuma mudança e nenhum commit.
  - Cobre: coordenação entre agentes.
  - Commit (se houver mudança): `docs(agents): ajustes da spec 003`
- [X] T020 [P] Escrever `docs/adr/0016-cadastro-de-profissionais-com-nome-social-e-listas-fechadas.md` (R1, R4: nome social principal, sem nome civil, campos planos, códigos sem acento, opcionais como texto vazio, UF em qualquer caixa; `profissao` com `ChoiceField` em vez de `SanitizedCharField`, exceção à regra de texto citada no Constitution Check (P3) porque só aceita os 10 códigos; "Do que abrimos mão": lista fechada exige nova versão para profissão nova; CEP sem máscara; endereço só brasileiro) e `docs/adr/0017-unicidade-de-registro-e-email-com-restricao-parcial-e-409.md` (R2, R8: restrições parciais funcionais, verificação prévia + conversão da `IntegrityError`, `ConflictError` no core; "Do que abrimos mão": só o espaço U+0020 é ignorado; registro não é validado contra o conselho; mensagens do 409 dizem que o dado existe, o que revela a existência de um cadastro a quem tem token). Modelo `docs/adr/0000-modelo.md`, uma página cada, seções Contexto, Opções consideradas, Decisão, Do que abrimos mão e Quando revisitar; linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7.
  - Commit: `docs(adr): 0016 cadastro de profissionais e 0017 unicidade com 409`
- [X] T021 [P] Escrever `docs/adr/0018-exclusao-logica-e-recusa-por-consultas-futuras.md` (R3 e clarify: `ativo` interno, atualização condicional, sem manager filtrado, sem reativação, **regra para a 004**: recusar com 409 enquanto houver consulta futura e não aceitar consulta nova para inativo; "Do que abrimos mão": dados pessoais de quem saiu continuam guardados sem prazo (P5/LGPD), revisitar com política de retenção; recadastro gera outro `id`) e `docs/adr/0019-lista-paginada-ordenada-com-icu-e-filtrada-sem-dependencias.md` (R5–R7: paginação por número com teto 100, collation `pt-BR-x-icu` com a medição, ordem própria com 400, filtros validados por serializer, sem `django-filter`; leitura da P3 para a query string: filtros e ordem por serializer, `page` e `page_size` convertidos para inteiro pelo paginador do DRF, parâmetros desconhecidos ignorados; "Do que abrimos mão": `COUNT(*)` por página, acentos contam em `cidade` e `q`, dependência de ICU no PostgreSQL de produção). Linhas no índice de `docs/DECISOES_E_ERROS.md`.
  - Cobre: P7, FR-013 (regra registrada em ADR).
  - Commit: `docs(adr): 0018 exclusão lógica e 0019 lista paginada, ordenada e filtrada`
- [X] T022 Atualizar `docs/DECISOES_E_ERROS.md`: "Dependências adicionadas" sem linha nova (registrar numa frase que a 003 não acrescentou dependência e que `django-filter` foi descartada, R7); melhorias novas (confirmar ICU `pt-BR-x-icu` no PostgreSQL de produção, na 005; schema OpenAPI das rotas de profissionais e do 409, na 005, junto de M-004 e M-009; política de retenção dos cadastros inativos; busca sem diferença de acentos, se pedida); erros encontrados durante a implementação (se houver), no formato E-NNN; seção "Desvios do `tasks.md` na spec 003" (se houver).
  - Cobre: P7, P8.
  - Commit: `docs(decisoes): melhorias, erros e desvios da spec 003`
- [X] T023 Validar pelo [quickstart.md](quickstart.md), passos 1 a 11, com `docker compose up --build` (sem sobrescrever o `.env` local; nunca `docker compose down -v`). Conferir a cobertura total (SC-007 ≥ 70%). Se algum passo falhar, corrigir na tarefa responsável com commit próprio e registrar o erro em `docs/DECISOES_E_ERROS.md`.
  - Cobre: SC-001 a SC-007 (validação manual), quickstart.
  - Commit: nenhum, salvo correções.
- [ ] T024 Rodar `/speckit-converge` para conferir o código contra spec, plan e contratos; implementar as tarefas que ele acrescentar antes de seguir.
  - Cobre: fluxo do CLAUDE.md (converge antes do PR).
- [ ] T025 Atualizar `docs/ROADMAP.md` (003 "em revisão", coluna "Branch / PR" com `` `003-profissionais` · [PR #N](link) ``, como a 001 e a 002), rebase na `origin/main` (conflito: PARAR e avisar), push da branch e PR para `main` com `gh`: o que mudou, como testar (curl do quickstart), checklist da Definição de Pronto e o rodapé do Claude Code. Acompanhar a CI até ficar verde; falha vira commit próprio e erro em `docs/DECISOES_E_ERROS.md`. Não fazer merge.
  - Cobre: P6, regra do ROADMAP ("em revisão" ao abrir o PR), CLAUDE.md ("Ao terminar uma spec").
  - Commit: `docs(roadmap): spec 003 em revisão`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (T001–T003)**: T002 → T003.
- **Foundational (T004–T008)**: T004 e T005 independentes de tudo (apps/core); T006 depende de T003; T007 depende de T004 e T006; T008 depende de T006.
- **US1 (T009–T011)**: depende da fase 2. T009 → T010 → T011.
- **US2 (T012)**: depende de T005, T008 (`CampoUF`) e T011 (helpers de teste).
- **US3 (T013)** e **US4 (T014)**: dependem de T011; independentes entre si e de US2 no comportamento, mas editam `views.py` (um por vez).
- **US5 (T015–T016)**: dependem de T013 (atualização) e T011.
- **Transversal (T017)**: depois de T012–T014 (todas as rotas existem).
- **Polish (T018–T025)**: T018, T020, T021 em qualquer ordem; T022 depois de T020–T021 (mesmo arquivo); T023 depois de T018; T024 depois de T023; T025 por último.

### User Story Dependencies

- **US1 (P1)**: base das outras (rota, viewset, helpers de teste).
- **US2 (P1)**: só precisa de US1 para os helpers.
- **US3 (P2)**, **US4 (P2)**: só precisam de US1.
- **US5 (P2)**: usa a atualização de US3 nos testes de 409 em `PUT`/`PATCH`.

### Parallel Opportunities

Um agente por vez (AGENTS.md), então [P] só indica ordem livre:

- T004 e T005 entre si (e antes de T006).
- T018, T020 e T021 entre si.

---

## Parallel Example: Foundational

```bash
# Ordem livre entre si (arquivos diferentes, ambos em apps/core):
Task: "T004 ConflictError no envelope + testes em test_erros.py"
Task: "T005 PaginacaoPadrao + testes em test_paginacao.py"
```

---

## Implementation Strategy

### MVP (até a fase 3)

1. Setup + Foundational (T001–T008).
2. Criar e buscar (T009–T011).
3. **Parar e validar**: criar com token, buscar, 400, 401 e 404 pela API.

### Entrega incremental

Lista (US2) → atualização (US3) → exclusão (US4) → 409 e concorrência (US5) → transversal →
documentação → quickstart → converge → PR. Cada fase termina com a suíte verde e pode ser o
ponto de passagem do bastão.

---

## Rastreabilidade

### Requisitos funcionais

| Requisito | Tarefas |
| --- | --- |
| FR-001 Rotas | T009, T010, T012, T013, T014 |
| FR-002 Token em todas as rotas | T009, T011, T017 |
| FR-003 UUID gerado | T006, T011 |
| FR-004 Nome social, sem nome civil | T006, T008, T011 |
| FR-005 Campos e formatos | T006, T008, T011 |
| FR-006 Regra de texto | T008, T011 |
| FR-007 Datas de controle | T006, T011, T013 |
| FR-008 Unicidade e 409 | T004, T006, T007, T015, T016 |
| FR-009 Paginação | T005, T012 |
| FR-009a Ordem | T012 |
| FR-010 Filtros | T012 |
| FR-011 Parâmetros inválidos | T012 |
| FR-012 Exclusão lógica | T006, T007, T014 |
| FR-013 Regra das consultas futuras (ponto único + ADR) | T007, T021 |
| FR-014 Envelope | T004, T011, T017 |
| FR-015 Logs sem dados do cadastro | T017 |
| FR-016 Serviços separados | T007 |

### Critérios de sucesso

| Critério | Tarefas |
| --- | --- |
| SC-001 Ciclo completo em < 5 min pelo quickstart | T018, T023 |
| SC-002 401 em todas as rotas | T011–T014, T017 |
| SC-003 Erros no envelope | T004, T011, T015, T017 |
| SC-004 Sem nome civil nem campos desconhecidos gravados | T008, T011 |
| SC-005 0 dados do cadastro nos logs | T017 |
| SC-006 Concorrência: 1 cadastro e 1 409 | T015, T016 |
| SC-007 Cobertura ≥ 70% | T017 (checkpoint), T023 |

### Documentação obrigatória

| Item | Tarefa |
| --- | --- |
| ROADMAP "em implementação" / "em revisão" | T001 / T025 |
| README | T018 |
| AGENTS.md | `3b6dd02` (plano); conferido em T019 |
| ADRs 0016–0017 / 0018–0019 + índice | T020 / T021 |
| Melhorias, erros e desvios em `DECISOES_E_ERROS.md` | T022 |
| Quickstart 1–11 | T023 |
| `/speckit-converge` | T024 |
| PR com o que mudou, curl e Definição de Pronto | T025 |

---

## Notes

- Arquivo compartilhado nunca vai no mesmo commit que código de app: por isso T003 e T010 são
  tarefas próprias, e T009 só fica pronta com T010 e T011.
- Ao passar o bastão, parar ao fim de uma tarefa concluída, atualizar
  `specs/003-profissionais/handoff.md` (modelo no AGENTS.md) citando os arquivos compartilhados
  alterados e fazer o commit `chore(handoff): 003 após tarefa TNNN`.
