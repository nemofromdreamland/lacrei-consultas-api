# Research: Cadastro de profissionais de saúde

Fase 0 do plano. Cada decisão traz o que foi escolhido, por quê e as alternativas. Itens marcados
com **(ADR)** viram ADR no fim da spec. Fatos medidos em 2026-12-09 no ambiente local (Django
5.2, DRF 3.18.3, PostgreSQL 17 `postgres:17-alpine`).

## R1. App, modelo e campos (ADR)

- **Decisão**: app nova `apps/profissionais/` com um modelo `Profissional`, campos planos (sem
  objeto `endereco` aninhado), nomes em português como na spec:
  `id` (UUID4, gerado), `nome_social`, `pronomes`, `profissao`, `registro_profissional`,
  `logradouro`, `numero`, `complemento`, `bairro`, `cidade`, `uf`, `cep`, `email`, `telefone`,
  `ativo` (interno), `criado_em`, `atualizado_em`. Detalhe em [data-model.md](data-model.md).
- **Profissão e UF** são `TextChoices` no modelo. Os valores guardados e devolvidos são códigos
  sem acento (`terapia_ocupacional`, `servico_social`), para servirem em URL de filtro sem
  codificação. O rótulo com acento fica só no código (`label`), sem sair na API.
- **Opcionais** (`pronomes`, `complemento`, `telefone`) são texto vazio quando ausentes, nunca
  `null`, seguindo a convenção do Django para `CharField`. Assim há um único valor de "vazio".
- **Por quê**: campos planos casam um a um com os filtros (`cidade`, `uf`) e com a tabela de
  FR-005; aninhar o endereço exigiria serializer aninhado e atualização parcial aninhada sem
  ganho para o cliente. Códigos sem acento evitam `profissao=nutri%C3%A7%C3%A3o`.
- **Alternativas**: objeto `endereco` aninhado (descartada: atualização parcial confusa e filtros
  com nome diferente do campo); profissão em tabela própria (descartada: lista fechada e estável,
  uma tabela só para isso seria dado a manter sem regra que a justifique); `null` nos opcionais
  (descartada: dois valores de vazio).

## R2. Unicidade de registro e e-mail (ADR)

- **Decisão**: duas `UniqueConstraint` funcionais e parciais no modelo, garantidas pelo banco:
  - `profissional_registro_unico_ativo`: `Lower(Replace("registro_profissional", " ", ""))`,
    com `condition=Q(ativo=True)`;
  - `profissional_email_unico_ativo`: `Lower("email")`, com `condition=Q(ativo=True)`.

  A camada de serviços (`services.py`) faz uma verificação prévia com as mesmas expressões, para
  responder 409 indicando **todos** os campos em conflito de uma vez. A gravação fica dentro de
  `transaction.atomic()`; se dois pedidos passarem juntos pela verificação, o banco recusa o
  segundo com `IntegrityError`, e o serviço converte pelo nome da restrição
  (`exc.__cause__.diag.constraint_name`, do psycopg 3) no mesmo 409. Nome de restrição
  desconhecido é relançado (vira 500 com log, como hoje), para não esconder outro erro.
- **Só o espaço comum (U+0020) é ignorado** no registro. Tabulação e quebra de linha já são
  recusadas pela regra de texto; espaços Unicode raros (como U+00A0) contam como caractere
  diferente. Registrado como limitação no ADR.
- **Valor guardado como enviado** (FR-008): a normalização só existe nas expressões do índice e
  da consulta, sem coluna extra.
- **Medido**: o DRF 3.18 só cria validador automático para `UniqueConstraint` com `fields`
  (`ModelSerializer.get_unique_together_constraints`, linha `if constraint.fields and ...`);
  restrições só com expressões são ignoradas. Logo não há 400 automático competindo com o 409.
- **Alternativas**: coluna `registro_normalizado` preenchida no `save()` (descartada: dado
  duplicado e um caminho a mais para ficar inconsistente); só verificação na aplicação, sem
  restrição no banco (descartada: dois pedidos simultâneos criariam duplicata, contra o SC-006);
  `citext` para o e-mail (descartada: extensão do PostgreSQL a habilitar por migration, sem ganho
  sobre `Lower`); validação de unicidade no serializer com 400 (descartada: a spec pede 409).

## R3. Exclusão lógica (ADR)

- **Decisão**: campo booleano `ativo` (padrão `True`), nunca exposto na API. O `get_queryset` da
  view filtra `ativo=True`, então lista, busca, atualização e nova exclusão tratam o inativo como
  inexistente (404). A exclusão é uma atualização condicional no serviço:
  `Profissional.objects.filter(pk=..., ativo=True).update(ativo=False, atualizado_em=agora)`;
  0 linhas afetadas vira 404. Dois pedidos simultâneos: um afeta a linha (204), o outro afeta 0
  ou já não encontra (404), nunca 500.
- **Consultas futuras (FR-013)**: a função `excluir_profissional` em `services.py` é o ponto único
  onde a spec 004 acrescenta "recusar com 409 se houver consulta futura". Nada é escrito agora
  para consultas (P8: sem funcionalidade especulativa); a regra fica no ADR e na docstring.
- **Manager**: sem manager customizado. Um manager padrão filtrando `ativo=True` esconderia os
  inativos também do admin, das migrations de dados e da futura chave estrangeira da 004 (que
  precisa enxergar quem atendeu no passado). O filtro fica explícito em quem lista.
- **Alternativas**: exclusão física (descartada no clarify); `excluido_em` com data em vez de
  booleano (descartada: a spec não pede quando; um booleano basta e a data de última alteração
  já registra o momento); manager padrão filtrado (descartada, motivo acima).

## R4. Serializer e validação de entrada

- **Decisão**: `ProfissionalSerializer(ModelSerializer)` com todos os campos de texto declarados
  explicitamente como `SanitizedCharField` (constituição P3), inclusive e-mail, CEP e telefone,
  que ganham validadores do Django:
  - e-mail: `EmailValidator` (mensagem pt-BR do Django 5.2, conferida: "Insira um endereço de
    email válido.");
  - CEP: `RegexValidator(r"^\d{8}$")`; telefone: `RegexValidator(r"^\d{10,11}$")`, só quando
    preenchido;
  - profissão: `ChoiceField` com as opções do modelo (fora da lista → 400; mensagem do DRF
    conferida: `"astrologia" não é uma escolha válida.`);
  - UF: `SanitizedCharField(max_length=2)` que converte para maiúsculas antes de conferir a lista
    (aceita `sp` no corpo e guarda `SP`), igual ao filtro.
- `id`, `criado_em` e `atualizado_em` são somente leitura; `ativo` não está no serializer. Campos
  desconhecidos (inclusive `nome_civil`) são ignorados pelo DRF e nunca chegam ao modelo
  (SC-004).
- Opcionais: `required=False, allow_blank=True`. Em `PUT`, um opcional omitido mantém o valor
  atual (comportamento do DRF), e obrigatórios omitidos dão 400.
- **Alternativas**: `serializers.EmailField` (descartada: não passaria pela regra de texto única,
  e a constituição pede `SanitizedCharField` em todo texto); aceitar CEP com hífen (descartada: a
  spec diz 8 dígitos; o cliente remove a máscara).

## R5. Paginação (ADR, junto com R6 e R7)

- **Decisão**: `PaginacaoPadrao(PageNumberPagination)` em `apps/core/paginacao.py`, com
  `page_size = 20`, `page_size_query_param = "page_size"` e `max_page_size = 100`, ligada na view
  por `pagination_class` (sem mudar `REST_FRAMEWORK` nas settings, para não tocar arquivo
  compartilhado; a 004 reutiliza a mesma classe).
- **Medido no DRF 3.18**: `get_page_size` usa `_positive_int(strict=True, cutoff=max_page_size)`
  dentro de `suppress(KeyError, ValueError)`: `page_size=0`, negativo ou não numérico caem no
  padrão (20), e acima de 100 vira 100, exatamente o FR-009. Página inexistente ou não numérica
  levanta `NotFound`, que o handler da 001 já põe no envelope como `not_found`.
- **Alternativas**: `LimitOffsetPagination` e sem paginação (descartadas no clarify);
  `DEFAULT_PAGINATION_CLASS` nas settings (descartada: arquivo compartilhado sem necessidade, e
  paginação global mudaria rotas futuras sem decisão explícita).

## R6. Ordenação com collation ICU

- **Decisão**: filtro de lista próprio que lê `ordering` (um ou mais campos separados por
  vírgula, como no DRF), aceita só `nome_social`, `criado_em` e `atualizado_em` com ou sem `-`, e
  responde 400 `validation_error` com `{"ordering": [...]}` para qualquer outro valor. A ordem
  sempre termina em `id` (desempate estável para a paginação). Padrão: `nome_social`, `id`.
- **Nome social ordenado com `Collate("nome_social", "pt-BR-x-icu")`** (função nativa do Django).
- **Medido**: o banco do compose usa `en_US.utf8` com provedor `libc` do Alpine (musl), que
  ordena por byte: `Ana Bruno Zé ana carla Álvaro`. Com `pt-BR-x-icu` (908 collations ICU
  disponíveis na imagem): `Álvaro ana Ana Bruno carla Zé`, que é a "ordem alfabética" da spec.
- **Por que não o `OrderingFilter` do DRF**: ele descarta em silêncio campos inválidos
  (`remove_invalid_fields`), e a spec pede 400; também não aplica collation.
- **Risco**: a spec 005 precisa confirmar que o PostgreSQL de produção (Neon) tem ICU; se não
  tiver, a consulta falha. Registrado no ADR e como item da 005.
- **Alternativas**: `Lower("nome_social")` (descartada: resolve maiúsculas, não acentos); mudar a
  collation do banco inteiro (descartada: exige recriar o banco e mexer no compose, arquivo
  compartilhado); ordenar em Python (descartada: quebra a paginação no banco).

## R7. Filtros sem django-filter

- **Decisão**: um filtro de lista próprio (`BaseFilterBackend`) em `apps/profissionais/filtros.py`
  que valida `request.query_params` com um serializer (`FiltrosProfissionaisSerializer`), de modo
  que **a query string também passa por serializer e pela regra de texto** (P3):
  - `profissao`: `ChoiceField` (fora da lista → 400);
  - `uf`: mesmo campo de UF do R4 (maiúsculas, fora da lista → 400);
  - `cidade`: `SanitizedCharField(max_length=100)` → `cidade__iexact`;
  - `q`: `SanitizedCharField(max_length=120)` → `nome_social__icontains` (o Django escapa `%` e
    `_` no `LIKE`);
  - `ordering`: validado no mesmo serializer (R6).

  Parâmetro vazio é ignorado. Erros saem como 400 `validation_error` com o nome do parâmetro em
  `details`. Filtros rodam antes da paginação: com filtro inválido e página inválida, vale o 400.
- **Medido**: o `AccessLogMiddleware` registra `request.path`, sem query string; `q` e `cidade`
  nunca chegam ao log.
- **Alternativas**: `django-filter` (descartada: dependência nova para 4 filtros simples, P8, e
  ainda exigiria tratar o 400 de escolha inválida); `SearchFilter` do DRF (descartada: busca em
  várias palavras com semântica própria e sem validação de tamanho nem regra de texto).

## R8. Envelope do 409

- **Decisão**: nova exceção `ConflictError(APIException)` em `apps/core/exceptions.py`, com
  `status_code = 409`, `default_code = "conflict"` e `details` (dicionário campo → lista de
  mensagens). O handler passa a copiar `details` dessa exceção para o envelope; a mensagem
  continua vindo da tabela (`"conflict": "Os dados informados conflitam com um cadastro
  existente."`). A 004 reutiliza para conflito de horário.
- Mensagens de campo: "Já existe um cadastro ativo com este registro profissional." e "Já existe
  um cadastro ativo com este e-mail." Não revelam o identificador do outro cadastro.
- **Alternativas**: `ValidationError` com status 409 (descartada: mudaria o código para
  `validation_error`, que clientes associam a 400); exceção dentro da app de profissionais
  (descartada: a 004 precisaria duplicá-la).

## R9. Rotas

- **Decisão**: `SimpleRouter` (com barra final) em `apps/profissionais/urls.py`, registrado como
  `profissionais` com `ProfissionalViewSet(ModelViewSet)`; `config/urls.py` inclui o módulo sob
  `api/v1/`. `SimpleRouter` em vez de `DefaultRouter` para não criar a página raiz `/api/v1/`.
- **Medido**: `rest_framework.generics.get_object_or_404` captura `ValidationError` do Django; um
  identificador que não é UUID (`/profissionais/abc/`) responde 404, como a spec pede.
- `PUT` e `DELETE` na lista e `POST` no detalhe respondem 405 pelo próprio DRF, no envelope.

## R10. Testes

- **Decisão**: `APITestCase` em `apps/profissionais/tests/`, um arquivo por grupo de
  comportamento (modelo, serviços, criar, buscar, listar, atualizar, excluir, unicidade, logs),
  com helpers em `tests/utils.py` (`dados_validos(**sobrescritos)`, cliente autenticado com token
  real obtido pela rota de token da 002). Reutiliza `EnvelopeAssertionsMixin` e `CapturaJson` de
  `apps/core/tests/utils.py`.
- **Concorrência (SC-006)**: dois testes complementares:
  1. determinístico (`APITestCase`): a verificação prévia é forçada a não achar nada
     (`mock.patch`), e a segunda gravação bate na restrição do banco → 409 com o campo certo;
  2. real (`APITransactionTestCase`): duas threads com `threading.Barrier` criam o mesmo
     registro ao mesmo tempo, cada uma com a própria conexão (fechada no fim); resultado
     conferido: exatamente 1 cadastro e status `{201, 409}`. Sem dependência de ordem.
- **Logs (SC-005)**: captura com `CapturaJson` em todo o ciclo (criar, listar com `q`, atualizar,
  conflito, excluir) e busca dos valores de teste (nome social, e-mail, telefone, logradouro) no
  texto capturado: 0 ocorrências.
- Datas relativas a `timezone.now()`; nada de SQLite (P2).

## R11. Logs do domínio

- **Decisão**: nenhum log novo de domínio. O registro de acesso da 002 já traz método, caminho,
  status e duração de cada operação; um log de "cadastro criado" só repetiria isso ou exigiria
  dado do cadastro. O caminho do detalhe contém o UUID do cadastro, que não é dado pessoal (não
  identifica a pessoa fora do sistema).
- **Alternativas**: logger `api.profissionais` com o UUID em criação e exclusão (descartada:
  duplica o log de acesso; fica para quando houver auditoria pedida em spec).

## Dependências

Nenhuma nova. Tudo com Django 5.2 e DRF 3.18 (P8). `django-filter` foi considerada e descartada
(R7).
