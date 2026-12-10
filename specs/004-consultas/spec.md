# Feature Specification: Agendamento de consultas e busca por profissional

**Feature Branch**: `004-consultas`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "004-consultas — CRUD de consultas e busca por profissional. App apps/consultas/ com modelo, serializers, regras em services.py, viewset, filtros e testes. Rotas em /api/v1/consultas/, PK UUID, todas protegidas por JWT (autenticação da spec 002), sem AllowAny. Cada consulta aponta para uma pessoa profissional da spec 003; consulta nova não pode apontar para cadastro inativo (exclusão lógica, ADR 0018). Regra da 003 (FR-013, ADR 0018): a exclusão de profissional passa a ser recusada com 409 enquanto houver consulta futura ligada; o ponto único é excluir_profissional em apps/profissionais/services.py. Busca de consultas por profissional (pelo id da pessoa profissional). Reutilizar ConflictError e PaginacaoPadrao de apps/core; filtros sem django-filter, validados por serializer e agindo só na ação list (o get_object do DRF também passa pelos filtros). Todo texto com SanitizedCharField; erros no envelope padrão. Campos da consulta, duração e bloqueio de sobreposição (melhoria M-002) a fechar no clarify. Constituição P5: só os dados necessários (LGPD). Testes APITestCase cobrindo caminho feliz, 400, 401, 404 e 409, datas relativas a timezone.now(); cobertura total >= 70%. Fora de escopo: schema OpenAPI e deploy (005, M-004/M-009/M-011), pagamentos (006). Branch 004-consultas (já criada)."

## Contexto

A spec 001 entregou a fundação (serviço no ar, saúde, envelope de erro, CI), a 002 a camada de
segurança (token de acesso, limites, CORS, regra de texto, logs em JSON) e a 003 o cadastro de
profissionais de saúde, com exclusão lógica (ADR 0018).

Esta spec cria as consultas: cada consulta é um horário marcado com uma pessoa profissional do
cadastro da 003. A equipe da Lacrei Saúde (ou um sistema integrado) agenda, consulta, remarca e
cancela consultas, e encontra a agenda de uma pessoa profissional a partir do identificador dela.
A spec 006 (pagamentos) vai cobrar por consulta.

Esta spec também fecha duas pendências da 003:

- a exclusão de uma pessoa profissional passa a ser recusada com 409 enquanto houver consulta
  futura ligada a ela (FR-013 da 003, ADR 0018);
- um cadastro inativo não pode receber consulta nova.

Os dados de consulta são dados de saúde. Pela constituição P5 (LGPD), só entra o que o
agendamento precisa: nenhum campo de texto livre sobre o atendimento, nenhum documento da pessoa
atendida.

## Clarifications

### Session 2026-12-10

- Q: A melhoria M-002 (duração da consulta e bloqueio de sobreposição) entra nesta spec ou
  continua como melhoria? → A: Entra agora: duração em minutos (15 a 240, padrão 50 se omitida);
  intervalos sobrepostos da mesma pessoa profissional respondem 409; consultas encostadas são
  aceitas (detalhe em FR-004 e FR-008). M-002 fica resolvida nesta spec.
- Q: Que dados da pessoa atendida a consulta guarda? → A: Só o nome social da pessoa atendida,
  obrigatório, até 120 caracteres; sem nome civil, documento, contato ou cadastro separado de
  pessoas atendidas (detalhe em FR-004 e FR-005).
- Q: O que acontece quando uma consulta é cancelada? → A: Cancelamento lógico: a consulta fica
  com situação `cancelada`, continua na busca e na lista e deixa de ocupar a agenda; só consulta
  agendada que ainda não começou pode ser cancelada ou alterada, senão 409 (detalhe em FR-009 e
  FR-010).
- Q: Como a pessoa cliente busca as consultas de uma pessoa profissional? → A: Filtro na lista,
  `GET /api/v1/consultas/?profissional=<id>`, combinável com `inicio_de`, `inicio_ate` e `situacao`;
  identificador inexistente devolve 200 com lista vazia, fora do formato responde 400, e cadastro
  inativo continua mostrando o histórico; sem rota aninhada (detalhe em FR-013 e FR-014).
- Q: Com quanta antecedência e até quão longe no futuro uma consulta pode ser agendada ou
  remarcada? → A: Início pelo menos 1 minuto no futuro e no máximo 365 dias à frente; fora
  disso, 400 (detalhe em FR-006).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agendar e consultar uma consulta (Priority: P1)

A pessoa cliente da API, autenticada com o token da spec 002, agenda uma consulta informando a
pessoa profissional (pelo identificador do cadastro da 003), a data e a hora de início, a duração
e quem será atendido. Recebe a consulta criada, com um identificador próprio, e consegue buscá-la
depois por esse identificador.

**Why this priority**: sem agendar e ler uma consulta não há o que listar, remarcar, cancelar nem
cobrar (spec 006).

**Independent Test**: com um token válido e um cadastro de profissional ativo, criar uma consulta
para amanhã, conferir o 201 com o identificador, buscá-la pelo identificador e conferir que os
dados voltam iguais aos enviados.

**Acceptance Scenarios**:

1. **Given** um token válido e um cadastro de profissional ativo, **When** a pessoa agenda uma
   consulta futura válida, **Then** recebe 201 com a consulta criada, incluindo o identificador
   gerado pelo serviço, o identificador e o nome social da pessoa profissional e o horário de fim
   calculado.
2. **Given** uma consulta existente, **When** a pessoa a busca pelo identificador, **Then** recebe
   200 com os dados da consulta.
3. **Given** um identificador que não corresponde a nenhuma consulta (ou fora do formato de
   identificador), **When** a pessoa o busca, **Then** recebe 404 no envelope (`not_found`).
4. **Given** uma consulta sem campo obrigatório, com início no passado, com duração fora do
   intervalo permitido, com texto com HTML ou caractere de controle, **When** a pessoa a envia,
   **Then** recebe 400 no envelope (`validation_error`), com o campo em `details`, e nada é
   gravado.
5. **Given** um identificador de profissional inexistente, fora do formato ou de cadastro inativo,
   **When** a pessoa agenda uma consulta para ele, **Then** recebe 400 no envelope com o campo
   `profissional` em `details`, com a mesma mensagem nos três casos, e nada é gravado.
6. **Given** nenhuma credencial ou um token inválido, **When** a pessoa tenta agendar ou buscar
   uma consulta, **Then** recebe 401 no envelope, e nada é gravado.
7. **Given** uma consulta com campos que não fazem parte do agendamento (ex.: CPF, observações
   clínicas), **When** a pessoa a envia, **Then** esses campos não são gravados nem devolvidos.

---

### User Story 2 - Impedir dois atendimentos ao mesmo tempo (Priority: P1)

A pessoa cliente que tenta agendar (ou remarcar) uma consulta num horário que se sobrepõe a outra
consulta da mesma pessoa profissional recebe um conflito claro, em vez de gerar dois atendimentos
simultâneos (melhoria M-002).

**Why this priority**: agenda com sobreposição é o erro mais caro de um agendamento: alguém fica
sem atendimento.

**Independent Test**: agendar uma consulta das 10h às 10h50 de amanhã; tentar agendar outra com a
mesma pessoa profissional às 10h30 e conferir o 409; agendar às 10h50 e conferir o 201.

**Acceptance Scenarios**:

1. **Given** uma consulta das 10h00 às 10h50 com uma pessoa profissional, **When** a pessoa agenda
   outra com a mesma pessoa profissional começando às 10h30 (ou começando às 9h30 com 60 min),
   **Then** recebe 409 no envelope (`conflict`) com o campo `inicio` em `details`, e nada é
   gravado.
2. **Given** a mesma consulta, **When** a pessoa agenda outra começando exatamente às 10h50,
   **Then** recebe 201: consultas encostadas não se sobrepõem.
3. **Given** a mesma consulta, **When** a pessoa agenda outra às 10h30 com outra pessoa
   profissional, **Then** recebe 201: a regra vale por pessoa profissional.
4. **Given** uma consulta cancelada das 10h00 às 10h50, **When** a pessoa agenda outra no mesmo
   horário com a mesma pessoa profissional, **Then** recebe 201: consulta cancelada não ocupa a
   agenda.
5. **Given** dois pedidos simultâneos para horários sobrepostos com a mesma pessoa profissional,
   **When** chegam ao serviço, **Then** um recebe 201 e o outro 409, nunca duas consultas
   sobrepostas e nunca 500.

---

### User Story 3 - Buscar a agenda de uma pessoa profissional (Priority: P1)

A pessoa cliente lista as consultas, normalmente as de uma pessoa profissional (pelo identificador
do cadastro) num período, para ver a agenda dela.

**Why this priority**: é a busca pedida pelo desafio e o caminho para encontrar uma consulta sem
saber o identificador dela.

**Independent Test**: com consultas de duas pessoas profissionais em dias diferentes, listar com o
filtro de profissional e conferir que só as dela aparecem, em ordem de início; aplicar o período e
conferir o recorte.

**Acceptance Scenarios**:

1. **Given** 25 consultas, **When** a pessoa lista as consultas, **Then** recebe 200 com o total
   25, as 20 primeiras em ordem de início (a mais próxima primeiro) e o endereço da página 2.
2. **Given** consultas de duas pessoas profissionais, **When** a pessoa lista com
   `profissional=<id>`, **Then** só as consultas dessa pessoa profissional aparecem.
3. **Given** consultas em vários dias, **When** a pessoa lista com `inicio_de` e `inicio_ate`,
   **Then** só aparecem as consultas com início dentro do período (datas incluídas).
4. **Given** uma pessoa profissional excluída com consultas passadas, **When** a pessoa lista com
   `profissional=<id dela>`, **Then** as consultas passadas aparecem: o histórico continua
   disponível.
5. **Given** `profissional=abc`, `inicio_de=31/02/2027`, `situacao=perdida`, `ordering=paciente` ou
   `inicio_de` depois de `inicio_ate`, **When** a pessoa lista, **Then** recebe 400 no envelope
   com o parâmetro em `details`; com `page=999`, recebe 404; nunca 500.
6. **Given** um identificador de profissional que não existe, **When** a pessoa lista com ele,
   **Then** recebe 200 com lista vazia.
7. **Given** nenhuma credencial, **When** a pessoa lista, **Then** recebe 401 no envelope.

---

### User Story 4 - Remarcar ou corrigir uma consulta (Priority: P2)

A pessoa cliente muda o horário, a duração, a pessoa profissional ou os dados de quem será
atendido de uma consulta futura, enviando a consulta inteira ou só os campos alterados.

**Why this priority**: remarcar é rotina de agenda; sem isso, o caminho seria cancelar e criar de
novo, perdendo o identificador (e, na 006, o vínculo com a cobrança).

**Independent Test**: criar uma consulta para amanhã, remarcá-la para depois de amanhã com
atualização parcial e conferir o 200 e que só o horário mudou.

**Acceptance Scenarios**:

1. **Given** uma consulta futura agendada, **When** a pessoa envia a atualização completa ou
   parcial válida, **Then** recebe 200 com a consulta atualizada; campos não enviados ficam como
   estavam.
2. **Given** uma consulta futura, **When** a pessoa a remarca para um horário que se sobrepõe a
   outra consulta da mesma pessoa profissional, **Then** recebe 409 e a consulta fica como estava;
   a sobreposição com ela mesma não conta.
3. **Given** uma consulta futura, **When** a pessoa a passa para uma pessoa profissional inativa ou
   inexistente, ou para um início no passado, **Then** recebe 400 e a consulta fica como estava.
4. **Given** uma consulta que já começou ou uma consulta cancelada, **When** a pessoa tenta
   alterá-la, **Then** recebe 409 no envelope e a consulta fica como estava.
5. **Given** um identificador inexistente, **When** a pessoa tenta alterar, **Then** recebe 404.
6. **Given** nenhuma credencial, **When** a pessoa tenta alterar, **Then** recebe 401.
7. **Given** uma atualização que tentaria trocar o identificador, a situação ou as datas de
   controle, **When** a pessoa a envia, **Then** esses campos não mudam.

---

### User Story 5 - Cancelar uma consulta (Priority: P2)

A pessoa cliente cancela uma consulta futura. A consulta fica guardada como cancelada (para o
histórico e, na 006, para a cobrança), deixa de ocupar a agenda e deixa de impedir a exclusão da
pessoa profissional.

**Why this priority**: cancelamento é a outra metade da rotina de agenda e é o que destrava a
exclusão de uma pessoa profissional (FR-013 da 003).

**Independent Test**: criar uma consulta futura, cancelá-la, conferir o 204, que a busca devolve a
situação cancelada e que o horário fica livre para outra consulta.

**Acceptance Scenarios**:

1. **Given** uma consulta futura agendada, **When** a pessoa a cancela, **Then** recebe 204 sem
   corpo; a consulta continua disponível na busca e na lista, com a situação `cancelada`.
2. **Given** uma consulta já cancelada ou que já começou, **When** a pessoa tenta cancelá-la,
   **Then** recebe 409 no envelope e nada muda.
3. **Given** um identificador inexistente, **When** a pessoa tenta cancelar, **Then** recebe 404.
4. **Given** nenhuma credencial, **When** a pessoa tenta cancelar, **Then** recebe 401 e nada muda.

---

### User Story 6 - Proteger a agenda ao excluir uma pessoa profissional (Priority: P2)

A pessoa cliente que tenta excluir uma pessoa profissional com consulta futura agendada recebe um
conflito, em vez de deixar consultas marcadas com alguém que saiu (FR-013 da 003, ADR 0018).

**Why this priority**: sem esta regra, a exclusão lógica da 003 deixaria consultas futuras
apontando para um cadastro inativo, e as pessoas atendidas apareceriam para uma consulta que não
vai acontecer.

**Independent Test**: criar uma pessoa profissional com uma consulta para amanhã; tentar excluí-la
e conferir o 409; cancelar a consulta e conferir que a exclusão passa a responder 204.

**Acceptance Scenarios**:

1. **Given** uma pessoa profissional com uma consulta futura agendada, **When** a pessoa tenta
   excluir o cadastro, **Then** recebe 409 no envelope (`conflict`) e o cadastro continua ativo.
2. **Given** uma pessoa profissional só com consultas passadas ou canceladas, **When** a pessoa
   exclui o cadastro, **Then** recebe 204, e as consultas continuam disponíveis com o identificador
   e o nome social da pessoa profissional.
3. **Given** um pedido de exclusão e um pedido de agendamento simultâneos para a mesma pessoa
   profissional, **When** chegam ao serviço, **Then** nunca sobra consulta futura agendada para um
   cadastro inativo: ou a exclusão recebe 409, ou o agendamento recebe 400.

---

### Edge Cases

- Identificador fora do formato na rota (ex.: `/consultas/abc/`): 404, como um inexistente, nunca
  500.
- Corpo que não é JSON ou não é um objeto: 400 no envelope (`parse_error` ou `validation_error`).
- Data e hora sem fuso horário: interpretada no horário de Brasília (`America/Sao_Paulo`); toda
  resposta traz o fuso explícito.
- Data e hora inválida (ex.: 31 de fevereiro) ou em formato não reconhecido: 400.
- Início a menos de 1 minuto no futuro ou mais de 365 dias à frente: 400 (ver FR-006).
- Consulta em andamento (começou e não terminou): não pode ser alterada nem cancelada (409) e
  conta como futura para a exclusão da pessoa profissional.
- Remarcar uma consulta para o mesmo horário dela própria: 200, sem conflito.
- Campos desconhecidos no corpo (inclusive identificador, situação e datas de controle): ignorados.
- Método não previsto na rota (ex.: `PUT` na lista): 405 no envelope.
- Rota sem barra final: 404 no envelope, como no resto da API (ADR 0004).
- Parâmetros de lista na busca, atualização ou cancelamento de uma consulta: ignorados, como
  qualquer parâmetro desconhecido (os filtros só valem na lista).
- Excesso de requisições: 429 no envelope, pelo limite de pessoas autenticadas da spec 002.

## Requirements *(mandatory)*

### Functional Requirements

**Rotas e acesso**

- **FR-001**: O serviço DEVE oferecer as consultas em `/api/v1/consultas/` (lista e agendamento) e
  `/api/v1/consultas/<id>/` (busca, atualização completa, atualização parcial e cancelamento).
- **FR-002**: Todas essas rotas DEVEM exigir o token de acesso da spec 002; sem credencial válida,
  401 no envelope de erro (constituição P3).
- **FR-003**: Cada consulta DEVE ter um identificador gerado pelo serviço, no formato UUID, que não
  pode ser escolhido nem alterado pela pessoa cliente.

**Dados da consulta**

- **FR-004**: A consulta DEVE ter exatamente estes campos enviados pela pessoa cliente:

  | Campo | Obrigatório | Regra |
  | --- | --- | --- |
  | profissional | sim | identificador de um cadastro de profissional ativo (spec 003) |
  | início | sim | data e hora de início; com ou sem fuso (sem fuso = horário de Brasília) |
  | duração | não | minutos, inteiro de 15 a 240; padrão 50 quando omitida no agendamento; na atualização, omitida mantém a atual |
  | nome social da pessoa atendida | sim | texto, até 120 caracteres |

  E DEVE devolver, além deles: o identificador; o nome social da pessoa profissional (só
  leitura); o horário de fim (início + duração, só leitura); a situação (`agendada` ou
  `cancelada`, só leitura); as datas de criação e de última alteração (só leitura).
- **FR-005**: A consulta NÃO DEVE ter nome civil, documento (CPF, RG, cartão SUS), endereço,
  contato nem campo de texto livre sobre o atendimento (constituição P5). Campos de texto DEVEM
  passar pela regra de texto da spec 002 (espaços nas pontas removidos; HTML, caracteres de
  controle e excesso de tamanho recusados com 400).
- **FR-006**: O início DEVE estar no futuro (pelo menos 1 minuto depois do momento do pedido) e no
  máximo 365 dias à frente, tanto no agendamento quanto na remarcação; fora disso, 400 com o campo
  `inicio` em `details`. Na atualização, a regra vale quando o início ou a pessoa profissional muda:
  reenviar os dois sem mudança (como num `PUT`) não é remarcação (ADR 0024, revisão do PR #5).
- **FR-007**: Agendar ou remarcar uma consulta para um identificador de profissional inexistente,
  fora do formato ou de cadastro inativo DEVE responder 400 com o campo `profissional` em
  `details`, com a mesma mensagem nos três casos (para não revelar quais cadastros existem
  inativos).

**Regras de agenda**

- **FR-008**: Duas consultas `agendada` da mesma pessoa profissional NÃO DEVEM se sobrepor: o
  intervalo de uma (do início, incluído, ao fim, excluído) não pode cruzar o de outra. Agendar ou
  remarcar uma consulta que cruze outra DEVE responder 409 no envelope (`conflict`), com o campo
  `inicio` em `details`, sem gravar nada, inclusive com pedidos simultâneos. Consultas encostadas
  (uma termina quando a outra começa) não se sobrepõem. Consultas canceladas não contam. A própria
  consulta não conta na remarcação. A regra não olha para a pessoa atendida.
- **FR-009**: Só uma consulta `agendada` cujo início ainda não chegou PODE ser alterada ou
  cancelada. Tentar alterar ou cancelar uma consulta que já começou ou que está cancelada DEVE
  responder 409 no envelope, sem mudar nada.
- **FR-010**: O cancelamento DEVE responder 204 sem corpo e mudar a situação para `cancelada`, sem
  apagar a consulta. Uma consulta cancelada continua disponível na busca e na lista. Não há rota
  para desfazer o cancelamento: agenda-se uma consulta nova.

**Lista e busca por profissional**

- **FR-011**: A lista DEVE usar a mesma paginação da lista de profissionais (spec 003, FR-009):
  `page` a partir de 1, 20 por página, `page_size` de 1 a 100, total, endereços da página seguinte
  e da anterior; página inexistente ou fora do formato responde 404.
- **FR-012**: A ordem padrão DEVE ser por início crescente (a mais próxima primeiro), com desempate
  pelo identificador. `ordering` PODE escolher `inicio`, `criado_em` ou `atualizado_em`, crescente
  ou decrescente (prefixo `-`); campo fora da lista responde 400 com o parâmetro em `details`.
- **FR-013**: A lista DEVE aceitar, combináveis entre si:
  - `profissional`: identificador de um cadastro de profissional, ativo ou inativo (o histórico de
    quem saiu continua disponível); identificador que não existe devolve lista vazia;
  - `inicio_de` e `inicio_ate`: datas (sem hora) no horário de Brasília, incluídas, que limitam o
    início da consulta;
  - `situacao`: `agendada` ou `cancelada`.
  Parâmetro vazio ou só com espaços é ignorado (ADR 0025). O nome da pessoa atendida NÃO DEVE ser filtro, para não levar dado
  de saúde à URL.
- **FR-014**: `profissional` fora do formato de identificador, data inválida, `inicio_de` depois de
  `inicio_ate`, `situacao` fora da lista ou parâmetro de lista repetido (ADR 0025) DEVEM responder 400 com o parâmetro em `details`. Nenhum
  parâmetro de lista PODE resultar em 500. Os parâmetros de lista só valem na lista; na busca, na
  atualização e no cancelamento de uma consulta são ignorados.

**Exclusão de profissional (pendência da spec 003)**

- **FR-015**: A exclusão de uma pessoa profissional DEVE ser recusada com 409 no envelope
  (`conflict`) enquanto houver consulta `agendada` dela cujo fim ainda não chegou (futura ou em
  andamento); o cadastro continua ativo. Consultas passadas ou canceladas não impedem a exclusão e
  continuam disponíveis depois dela.
- **FR-016**: Um agendamento e uma exclusão simultâneos para a mesma pessoa profissional NÃO DEVEM
  deixar consulta `agendada` futura ligada a um cadastro inativo.

**Erros, registros e organização**

- **FR-017**: Todo erro DEVE sair no envelope `{"error": {"code", "message", "details",
  "request_id"}}` (constituição P4), com mensagens em português do Brasil e linguagem neutra; o
  `details` do 409 diz o motivo em palavras (horário ocupado, consulta já iniciada, consulta
  cancelada, consulta futura ligada) sem revelar dados de outra consulta.
- **FR-018**: Os registros (logs) NÃO DEVEM conter dados da consulta (nome da pessoa atendida,
  horário ligado a pessoa) nem o corpo da requisição (constituição P3); o registro de acesso da
  spec 002 já traz método, rota e status.
- **FR-019**: As regras de negócio (horário futuro, sobreposição, situação, recusa da exclusão de
  profissional) DEVEM ficar numa camada de serviços separada das rotas, testável sem requisição
  HTTP; a recusa da exclusão entra no ponto único de exclusão de profissionais da spec 003.

### Key Entities

- **Consulta**: horário marcado com uma pessoa profissional. Identificador UUID gerado pelo
  serviço; pessoa profissional (cadastro da 003, obrigatório); início; duração em minutos; fim
  (calculado); nome social da pessoa atendida; situação (`agendada` ou `cancelada`), mudada só
  pelo cancelamento; datas de criação e de última alteração. Sem nome civil, documento, contato ou
  texto livre sobre o atendimento.
- **Profissional** (spec 003): ganha a relação "tem consultas". Um cadastro inativo não recebe
  consulta nova; um cadastro com consulta agendada não terminada não pode ser excluído.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Uma pessoa com token válido, seguindo só o quickstart, agenda, busca, lista pela
  pessoa profissional, remarca e cancela uma consulta em menos de 5 minutos.
- **SC-002**: 100% das rotas de consultas respondem 401 sem credencial, verificado por testes para
  cada método.
- **SC-003**: 100% das respostas de erro das rotas de consultas (400, 401, 404, 405, 409) seguem o
  envelope padrão com `request_id`, verificado por testes.
- **SC-004**: 0 consultas sobrepostas da mesma pessoa profissional, inclusive com 2 pedidos
  simultâneos, verificado por teste.
- **SC-005**: 0 consultas agendadas futuras ligadas a um cadastro inativo, inclusive com exclusão e
  agendamento simultâneos, verificado por teste.
- **SC-006**: 0 ocorrências do nome da pessoa atendida nos registros gerados pelos testes de
  consultas, verificado por busca automática nos registros capturados.
- **SC-007**: Cobertura de testes total continua igual ou acima de 70% (meta: 85%).

## Assumptions

- Quem usa as consultas são as contas da API criadas pela equipe (spec 002); toda conta autenticada
  pode ler e alterar todas as consultas. A pessoa atendida e a pessoa profissional não acessam a
  API.
- O serviço trabalha no horário de Brasília (`America/Sao_Paulo`), o mesmo das settings desde a
  spec 001; as respostas trazem o fuso explícito.
- A situação "realizada" não existe: uma consulta `agendada` cujo fim passou é uma consulta que
  aconteceu. Falta, no-show e prontuário ficam fora desta spec.
- Sem horário de funcionamento nem agenda de disponibilidade da pessoa profissional: qualquer
  horário futuro sem sobreposição é aceito.
- Os limites de requisição, a regra de texto, o envelope de erro e o registro de acesso são os das
  specs 001 e 002, sem mudança. A mensagem genérica do 409 (`conflict`) é a da spec 003; o motivo
  específico vai em `details`.
- O schema OpenAPI das rotas de consultas fica para a spec 005 (constituição P7, seção Vigência;
  melhorias M-004, M-009 e M-011); até lá o contrato vive em `specs/004-consultas/contracts/`.
- Fora de escopo: schema OpenAPI, deploy e rollback (spec 005), cobrança e divisão de valores
  (spec 006), notificações à pessoa atendida, retenção dos dados de consultas antigas (segue a
  melhoria M-012 da 003).
