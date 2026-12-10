# Research: Agendamento de consultas e busca por profissional

Fase 0 do plano. Cada decisão traz o que foi escolhido, por quê e as alternativas. Itens marcados
com **(ADR)** viram ADR no fim da spec. Fatos medidos em 2026-12-10 no ambiente local (Django
5.2, DRF 3.18.3, PostgreSQL 17 `postgres:17-alpine`, `TIME_ZONE = "America/Sao_Paulo"`,
`USE_TZ = True`).

## R1. App, modelo e campos (ADR)

- **Decisão**: app nova `apps/consultas/` com um modelo `Consulta`:
  `id` (UUID4, gerado), `profissional` (chave estrangeira para `Profissional`),
  `inicio` (data e hora com fuso), `duracao_minutos` (inteiro, padrão 50),
  `fim` (data e hora, calculada pelo serviço), `nome_social_pessoa_atendida` (texto até 120),
  `situacao` (`agendada` ou `cancelada`, padrão `agendada`), `criado_em`, `atualizado_em`.
  Detalhe em [data-model.md](data-model.md).
- **Nomes**: `duracao_minutos` leva a unidade no nome, para ninguém mandar horas.
  `nome_social_pessoa_atendida` é longo de propósito: deixa claro que é o nome social (P5) e de
  quem é, sem confundir com o nome social da pessoa profissional, que a resposta também traz
  (`profissional_nome_social`).
- **`fim` guardado, não calculado na hora**: a busca de sobreposição compara intervalos
  (`inicio < fim_novo` e `fim > inicio_novo`); com `fim` numa coluna, a comparação é simples e usa
  o índice. Coluna gerada pelo banco (`GeneratedField`) não serve: o PostgreSQL só aceita
  expressão imutável numa coluna gerada, e `timestamptz + interval` é só estável (depende do fuso
  para intervalos em dias ou meses). O serviço é o único caminho de gravação e recalcula `fim`
  sempre que `inicio` ou `duracao_minutos` mudam; uma restrição `fim > inicio` no banco pega o
  erro grosseiro.
- **Chave estrangeira com `on_delete=PROTECT`**: profissionais nunca são apagados de verdade
  (exclusão lógica, ADR 0018). Com `PROTECT`, um apagamento físico acidental (pelo shell ou por
  uma migration de dados) é recusado pelo ORM com `ProtectedError`, em vez de levar as consultas
  junto; fora do ORM, a chave estrangeira sem cascata faria o banco recusar também.
- **Alternativas**: guardar só `inicio` e `duracao_minutos` e calcular `fim` na consulta
  (descartada: a expressão de sobreposição fica com aritmética de intervalo em toda busca e sem
  índice); cadastro separado de pessoas atendidas (descartada no clarify); `null` em vez de padrão
  na duração (descartada: dois significados para "sem duração").

## R2. Sobreposição e exclusão serializadas por trava na pessoa profissional (ADR)

- **Decisão**: toda gravação que pode criar ou ocupar um horário (agendar, remarcar) e a exclusão
  de profissional travam **a linha da pessoa profissional** com `select_for_update()` dentro de
  `transaction.atomic()`, filtrando `ativo=True`. Com a trava:
  1. agendar e remarcar verificam, pelo ORM, se existe outra consulta `agendada` da mesma pessoa
     profissional com `inicio < fim_novo` e `fim > inicio_novo`; se existir, 409;
  2. a exclusão de profissional verifica se existe consulta `agendada` dela com `fim > agora`; se
     existir, 409; senão, marca inativo.
- **Por que funciona** (nível de isolamento padrão do PostgreSQL, *read committed*): dois pedidos
  para a mesma pessoa profissional esperam um pelo outro na trava. Quando o segundo passa, cada
  comando seguinte enxerga o que o primeiro gravou:
  - dois agendamentos sobrepostos: o segundo vê a consulta do primeiro e responde 409 (SC-004);
  - agendamento e exclusão: se a exclusão ganha, o agendamento relê a linha com `ativo=True`
    depois da espera (o PostgreSQL reavalia o filtro na linha travada), não a encontra e responde
    400; se o agendamento ganha, a exclusão vê a consulta nova e responde 409 (SC-005, FR-016).
- **Sem impasse (*deadlock*)**: agendar e excluir travam só a linha da pessoa profissional.
  Remarcar e cancelar travam primeiro a linha da consulta e, se for remarcar, depois só a linha da
  pessoa profissional de destino. Nenhum caminho trava duas pessoas profissionais nem uma pessoa
  profissional antes de uma consulta, então não há ordem cruzada. Cuidado: `select_for_update()`
  com `select_related("profissional")` trava também a linha da pessoa profissional (o PostgreSQL
  trava todas as tabelas do `FOR UPDATE` sem `OF`); a releitura travada da consulta não usa
  `select_related`, ou usa `select_for_update(of=("self",))`.
- **Mudança de pessoa profissional na remarcação**: só a de destino é travada. A de origem perde
  uma consulta, o que nunca quebra a regra; se ela for excluída ao mesmo tempo, a exclusão ainda
  vê a consulta (a mudança não foi gravada) e responde 409, o lado seguro.
- **Alternativas**:
  - restrição de exclusão do PostgreSQL (`ExclusionConstraint` com intervalo `tstzrange` e a
    extensão `btree_gist`): garante a sobreposição no próprio banco, mesmo fora do serviço.
    Descartada nesta spec: exige habilitar uma extensão por migration e incluir
    `django.contrib.postgres`, e não resolve a corrida entre agendamento e exclusão, que precisa
    da trava de qualquer forma. Fica como melhoria (segunda garantia no banco);
  - nível de isolamento *serializable* em toda a API (descartada: muda o comportamento de todas
    as rotas e exige repetir transações que falham por serialização);
  - trava só na aplicação, sem banco (descartada: com mais de um worker não protege nada).

## R3. Regras de horário: futuro, janela de 365 dias e consulta iniciada

- **Decisão** (FR-006, FR-009, FR-015), funções no serviço que recebem `agora`:
  - **janela**: `agora + 1 min <= inicio <= agora + 365 dias`; fora, `ValidationError` no campo
    `inicio` (400). Verificada ao agendar e, na remarcação, só quando `inicio` é enviado (uma
    consulta não iniciada a 30 s do início não pode falhar porque só o nome foi corrigido);
  - **consulta alterável**: `situacao == agendada` e `inicio > agora`; senão `ConflictError`
    (409) com o motivo (iniciada ou cancelada);
  - **consulta que impede a exclusão**: `situacao == agendada` e `fim > agora` (futura ou em
    andamento).
- **`agora` como parâmetro** (padrão `timezone.now()`): os testes de serviço fixam o momento sem
  biblioteca de congelar relógio; os testes de API usam datas relativas a `timezone.now()`. Para
  criar consultas que já começaram, os testes gravam direto pelo ORM (a API recusaria).
- **Alternativas**: regra de janela no serializer (descartada: FR-019 pede as regras no serviço,
  testáveis sem HTTP); exigir minuto cheio (sem segundos) no início (descartada: não foi pedido;
  sobreposição funciona com qualquer precisão).

## R4. Data e hora: fuso e formato

- **Medido**: o `DateTimeField` do DRF 3.18.3, com `USE_TZ = True`, transforma
  `2027-01-10T10:00` (sem fuso) em `2027-01-10T10:00-03:00` (fuso atual, `America/Sao_Paulo`) e
  devolve toda data no fuso atual: `2027-01-10T10:00:00Z` sai como `2027-01-10T07:00:00-03:00`.
  Formato fora do ISO 8601 (`10/01/2027 10:00`) e data impossível (`2027-02-31T10:00`) dão 400
  com a mensagem em português do DRF.
- **Decisão**: usar esse comportamento padrão, sem formato próprio. O banco guarda em UTC
  (`timestamptz`); a API fala no horário de Brasília. O Brasil não tem horário de verão desde
  2019, então não há hora repetida ou inexistente a tratar.
- **Alternativas**: recusar data sem fuso (descartada: obriga toda pessoa cliente a mandar o
  fuso para um serviço que só atende no Brasil); responder em UTC (descartada: a equipe leria
  horários 3 h adiantados).

## R5. Serializer e validação de entrada

- **Decisão**: `ConsultaSerializer(ModelSerializer)`:
  - `profissional`: `UUIDField` de escrita (`source="profissional_id"` na saída), com a mensagem
    de formato inválido igual à de inexistente e de inativo: "Pessoa profissional não encontrada
    ou inativa." (FR-007). Quem confere existência e situação é o serviço, com a trava de R2;
  - `profissional_nome_social`: somente leitura (`source="profissional.nome_social"`);
  - `inicio`: `DateTimeField`; `duracao_minutos`: `IntegerField(min_value=15, max_value=240)`,
    opcional;
  - `nome_social_pessoa_atendida`: `SanitizedCharField(max_length=120)` (P3);
  - `fim`, `situacao`, `id`, `criado_em`, `atualizado_em`: somente leitura.
- **Por que não `PrimaryKeyRelatedField`**: ele valida a existência sozinho, com mensagens
  diferentes para formato inválido e para inexistente (que ecoam o valor enviado), e consultaria
  o cadastro antes da trava, abrindo a corrida com a exclusão. Com `UUIDField` e conferência no
  serviço, há uma consulta só, já travada, e uma mensagem só.
- **`PUT` sem `duracao_minutos`**: mantém a duração atual (o DRF não aplica o padrão do modelo
  numa atualização). Registrado no contrato.
- **Campos desconhecidos** (CPF, observações, `situacao`, `fim`): ignorados pelo serializer, como
  na 003.

## R6. Filtros da lista sem django-filter

- **Decisão**: mesmo padrão da 003 (ADR 0019). `FiltrosConsultasSerializer` com:
  `profissional` (`UUIDField`), `inicio_de` e `inicio_ate` (`DateField`, ISO `AAAA-MM-DD`),
  `situacao` (`ChoiceField` com os 2 valores) e `ordering` (texto validado contra `inicio`,
  `criado_em`, `atualizado_em`, com `-`). `validate` recusa `inicio_de` depois de `inicio_ate`.
  O filtro `FiltroConsultas` só age quando `view.action == "list"` (o `get_object` do DRF também
  passa pelos filtros; armadilha registrada na 003).
- **Medido**: `UUIDField` e `DateField` do DRF recusam string vazia com 400 (`Deve ser um UUID
  válido.`, `Formato de data inválido.`). Como a spec manda ignorar parâmetro vazio, o filtro
  monta os dados a validar só com os parâmetros não vazios.
- **Período**: `inicio_de` vira `inicio >= 00:00 do dia` e `inicio_ate` vira
  `inicio < 00:00 do dia seguinte`, no fuso atual (`timezone.make_aware`); assim uma consulta às
  23h30 do último dia entra.
- **Pessoa profissional inativa**: o filtro usa `profissional_id`, sem olhar `ativo`; o
  histórico de quem saiu aparece (clarify). Identificador inexistente dá lista vazia.
- **Ordem**: padrão `inicio`, sempre com `id` no fim como desempate. `select_related` da pessoa
  profissional para o nome social sair sem uma consulta por linha.
- **Alternativas**: `django-filter` (descartada como na 003: dependência nova sem ganho);
  `OrderingFilter` do DRF (descartada: ignora campo inválido em silêncio, a spec pede 400).

## R7. Erros: 400 do serviço e motivos do 409

- **Decisão**: o serviço levanta `rest_framework.exceptions.ValidationError({campo: [mensagem]})`
  para regras que são erro de dado (janela de horário, pessoa profissional inexistente ou inativa)
  e `ConflictError` (de `apps/core`, spec 003) para conflito com o estado gravado. O handler da
  001 já coloca os dois no envelope (`validation_error` 400, `conflict` 409). Nada muda em
  `apps/core`.
- **`details` do 409** (FR-017), sem dados de outra consulta:

  | Situação | `details` |
  | --- | --- |
  | horário sobreposto | `{"inicio": ["Esta pessoa profissional já tem consulta agendada neste horário."]}` |
  | consulta já iniciada | `{"non_field_errors": ["Esta consulta já começou e não pode ser alterada nem cancelada."]}` |
  | consulta cancelada | `{"non_field_errors": ["Esta consulta está cancelada e não pode ser alterada nem cancelada."]}` |
  | exclusão de profissional | `{"non_field_errors": ["Há consulta agendada com esta pessoa profissional. Cancele ou remarque antes de excluir o cadastro."]}` |

- **Mensagem geral do 409**: continua a da 003 ("Os dados informados conflitam com um cadastro
  existente."), como a spec assume; o motivo vai em `details`.
- **Alternativas**: código novo no envelope para cada motivo (descartada: o cliente já tem o
  motivo em `details`, e cada código novo é contrato a manter); 400 para consulta iniciada
  (descartada: o dado enviado pode estar certo; o problema é o estado da consulta).

## R8. Exclusão de profissional (pendência da 003)

- **Decisão**: `excluir_profissional` (`apps/profissionais/services.py`) passa a:
  `transaction.atomic()` → `Profissional.objects.select_for_update().filter(pk, ativo=True)`
  → nenhuma linha: `NotFound` (404, como hoje) → `tem_consulta_que_impede_exclusao(pk, agora)`
  (de `apps/consultas/services.py`) → `ConflictError` (409) → senão, `ativo=False` e
  `atualizado_em`.
- **Direção da dependência**: `profissionais.services` importa uma função de
  `consultas.services`, que importa `profissionais.models`. Não há ciclo de importação (o modelo
  de profissionais não importa serviços), e a regra sobre consultas fica na app de consultas.
- **Testes**: os casos de 409 ficam em `apps/consultas/tests/` (precisam criar consultas); os
  testes de exclusão da 003 continuam valendo sem mudança.
- **Alternativa**: consultar `profissional.consultas` direto no serviço de profissionais
  (descartada: espalharia a definição de "consulta que impede a exclusão" por duas apps).

## R9. Cancelamento lógico (ADR)

- **Decisão**: `DELETE /api/v1/consultas/<id>/` chama `cancelar_consulta`, que trava a linha da
  consulta, confere se é alterável (R3) e grava `situacao = cancelada` com
  `update_fields=["situacao", "atualizado_em"]`; responde 204. A consulta continua na busca e na
  lista (`?situacao=cancelada` para ver só elas). Consulta cancelada não ocupa a agenda nem
  impede a exclusão, porque as duas consultas de R2 filtram `situacao = agendada`.
- **Por que `DELETE`**: é a operação "tirar da agenda" que a pessoa cliente espera numa API REST,
  e mantém as 6 operações no mesmo formato da 003. A consulta não some: o contrato deixa explícito
  que a busca continua respondendo 200.
- **Alternativas**: `POST /consultas/<id>/cancelar/` (descartada: rota extra só para mudar um
  campo); `PATCH` com `situacao` editável (descartada: deixaria "descancelar" e misturaria remarcar
  e cancelar no mesmo pedido); exclusão física (descartada no clarify).

## R10. Testes

- **`APITestCase`** para cada operação: caminho feliz, 400, 401, 404 e 409, com datas relativas a
  `timezone.now()` (constituição P2, AGENTS.md).
- **Concorrência real** (SC-004, SC-005), em `APITransactionTestCase` com 2 threads e barreira,
  no mesmo padrão de `apps/profissionais/tests/test_concorrencia.py`: dois agendamentos
  sobrepostos (um 201, um 409, uma consulta no banco) e agendamento contra exclusão (nunca
  consulta agendada futura em cadastro inativo).
- **Logs** (SC-006): captura dos registros dos testes e busca pelo nome da pessoa atendida, como
  na 003.
- **Serviços** testados sem HTTP, com `agora` fixo.

## R11. Logs do domínio

- **Decisão**: nenhum log novo, como na 003. O registro de acesso da 002 já traz método, rota,
  status e `request_id`; um log de domínio precisaria de dados da consulta (horário ligado a
  pessoa), que a constituição P3 proíbe.

## R12. Desempenho e índices

- **Escala esperada**: milhares a dezenas de milhares de consultas. Índice composto
  `(profissional_id, inicio)` atende a busca de sobreposição, a da exclusão e a lista filtrada por
  pessoa profissional em ordem de início; índice em `inicio` atende a lista sem filtro. A lista
  paginada faz um `COUNT(*)` por pedido, aceitável nessa escala (mesma escolha do ADR 0019).
