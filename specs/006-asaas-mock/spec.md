# Feature Specification: Cobrança de consultas com divisão de valores (mock e sandbox da Asaas)

**Feature Branch**: `006-asaas-mock`

**Created**: 2026-12-11

**Status**: Draft

**Input**: User description: "006-asaas-mock — Cobrança com split: mock e sandbox da Asaas. Do ROADMAP ('Cobrança com split: mock e sandbox') e da estrutura-alvo do AGENTS.md (apps/pagamentos/: gateway Asaas com porta, mock e implementação real; webhook; testes; docs/ASAAS.md). O mock é o padrão em desenvolvimento, nos testes e na CI; o sandbox da Asaas só com chave configurada; nenhum teste chama a rede. O webhook é a única rota nova sem JWT e exige token secreto próprio no header (constituição P3). Cobrir a relação da cobrança com a consulta da 004, o split e o que acontece quando a consulta é cancelada (pergunta para o clarify se não estiver decidido). Nenhuma chave, token ou dado de cartão em log, arquivo ou commit. Nenhuma rota, regra ou resposta das specs 001 a 004 muda sem confirmação da pessoa responsável. Dependência nova só no plan.md, com confirmação."

## Contexto

As specs 001 a 005 entregaram a fundação, a segurança (token de acesso, limites, CORS, regra de
texto, logs em JSON), o cadastro de profissionais (003), as consultas (004) e o deploy com
documentação OpenAPI (005). A 004 já previa que "a spec 006 vai cobrar por consulta" e manteve a
consulta cancelada no histórico justamente para servir de base à cobrança (ADR 0022).

Esta spec cria a cobrança de uma consulta, com **divisão de valores (split)**: parte do valor pago
vai para a pessoa profissional que atende, parte fica com a Lacrei Saúde. Quem processa o
pagamento é a Asaas, uma plataforma brasileira de cobrança (boleto, PIX) que oferece a divisão de
valores entre contas. A Asaas tem um ambiente de testes, o **sandbox**, em que nenhum dinheiro
real circula.

A integração fica atrás de uma **porta** (uma interface única do lado da API) com duas
implementações:

- o **mock**: uma imitação local, sem rede, que responde como a Asaas responderia; é o padrão em
  desenvolvimento, nos testes e na CI;
- a **implementação real**, que fala com o **sandbox** da Asaas, e só é usada quando a chave do
  sandbox estiver configurada.

A Asaas avisa a API quando o pagamento muda de situação (pago, vencido, estornado) chamando uma
rota da API, o **webhook**. Pela constituição (P3), o webhook é a única rota nova sem o token de
acesso da 002, e exige um token secreto próprio no cabeçalho.

Esta spec não muda nenhuma rota, regra ou resposta das specs 001 a 004 sem confirmação da pessoa
responsável. Os pontos em que a cobrança encosta nelas (o cancelamento da consulta, os dados da
pessoa profissional para a divisão, a lista de rotas públicas) foram resolvidos no clarify sem
mudar a 003 nem a 004: a conta de recebimento fica no app de pagamentos, e cobrança e consulta
são canceladas por rotas separadas. A única mudança fora do app novo é a lista de rotas públicas
do teste de guarda da 002 (FR-031).

## Clarifications

### Session 2026-12-11

A pessoa responsável respondeu a primeira pergunta delegando as cinco: "siga com o recomendado e
as melhores práticas". Cada resposta abaixo é a recomendação do agente, aceita por essa
delegação; qualquer uma pode ser revista antes do plan.

- Q: Como se define a parte da pessoa profissional na divisão, e onde ficam os dados dela na
  Asaas (carteira, `walletId`)? → A: Cadastro próprio no app de pagamentos: uma **conta de
  recebimento** por pessoa profissional, com a carteira da Asaas, em rota nova protegida por JWT;
  **percentual único** da pessoa profissional definido por configuração de ambiente (inteiro de 1
  a 99; o restante fica com a Lacrei Saúde). A 003 não muda (detalhe em FR-010, FR-033 a FR-035 e
  User Story 5).
- Q: Que dados da pessoa pagadora a API usa, se a Asaas exige nome e CPF ou CNPJ do cliente para
  criar a cobrança? → A: CPF ou CNPJ informado **no pedido da cobrança**, validado (dígitos
  verificadores), enviado à Asaas e **nunca guardado na API nem registrado em log**; o nome
  enviado é o nome social da pessoa atendida, que a consulta já tem; a API guarda só o
  identificador do cliente na Asaas (detalhe em FR-032).
- Q: O que acontece com a cobrança quando a consulta é cancelada pela rota da 004? → A: **A 004
  não muda** (nem resposta, nem efeito do `DELETE`). A cobrança é cancelada pela própria rota de
  cancelamento de cobranças: `pendente` ou `vencida` é cancelada na Asaas e passa a `cancelada`;
  `paga` responde 409 (estorno fora do escopo, feito no painel da Asaas e refletido pelo
  webhook). Consulta cancelada não aceita cobrança nova (FR-003). O `docs/ASAAS.md` orienta
  cancelar a cobrança junto da consulta (detalhe em FR-021 e FR-036).
- Q: Qual forma de pagamento a cobrança usa? → A: Informada no pedido, **`pix` ou `boleto`**,
  com `pix` como padrão quando omitida; nenhuma opção que abra cartão na página da Asaas (detalhe
  em FR-005).
- Q: Qual é o vencimento da cobrança? → A: Calculado pela API, sem campo no pedido: **3 dias
  corridos depois do pedido, sem passar da data do início da consulta** (no fuso
  `America/Sao_Paulo`); se a consulta é no mesmo dia do pedido, vence no mesmo dia (detalhe em
  FR-037).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gerar a cobrança de uma consulta com divisão de valores (Priority: P1)

A pessoa cliente da API, autenticada com o token da spec 002, pede a cobrança de uma consulta
agendada, informando o valor. A API registra a cobrança, pede à Asaas (ou ao mock) que a crie com
a divisão de valores entre a Lacrei Saúde e a pessoa profissional da consulta, e devolve a
cobrança com a situação inicial e o link de pagamento.

**Why this priority**: é o núcleo da spec; sem criar a cobrança não há pagamento a acompanhar nem
divisão a conferir.

**Independent Test**: com o mock (padrão), um token válido e uma consulta agendada, pedir a
cobrança, conferir o 201 com a situação `pendente`, o valor, a parte de cada lado da divisão e o
link de pagamento; buscar a cobrança pelo identificador e receber os mesmos dados.

**Acceptance Scenarios**:

1. **Given** um token válido e uma consulta agendada que ainda não tem cobrança ativa, cuja pessoa
   profissional tem conta de recebimento, **When** a pessoa pede a cobrança com valor, CPF ou CNPJ
   válido da pessoa pagadora e forma de pagamento (ou sem ela, valendo `pix`), **Then** recebe 201
   com a cobrança: identificador próprio, identificador da consulta, valor, forma de pagamento,
   parte da pessoa profissional, parte da Lacrei Saúde, situação `pendente`, data de vencimento e
   link de pagamento; o CPF ou CNPJ não aparece na resposta.
2. **Given** uma cobrança existente, **When** a pessoa a busca pelo identificador, **Then** recebe
   200 com os mesmos dados.
3. **Given** uma consulta que já tem cobrança ativa, **When** a pessoa pede outra cobrança para
   ela, **Then** recebe 409 no envelope, com o motivo em `details`, e nenhuma cobrança nova é
   criada na Asaas.
4. **Given** uma consulta cancelada (ou que já começou), **When** a pessoa pede a cobrança,
   **Then** recebe 409 no envelope com o motivo.
5. **Given** uma consulta inexistente, um valor fora da faixa aceita ou um campo a mais ou a
   menos, **When** a pessoa pede a cobrança, **Then** recebe 400 no envelope, com o campo em
   `details`.
6. **Given** nenhum token ou um token inválido, **When** a pessoa pede ou busca uma cobrança,
   **Then** recebe 401 no envelope.
7. **Given** a Asaas fora do ar, lenta além do limite ou recusando o pedido, **When** a pessoa
   pede a cobrança, **Then** recebe 502 no envelope, sem a mensagem interna da Asaas, e nenhuma
   cobrança fica registrada como criada.

---

### User Story 2 - Receber da Asaas a mudança de situação do pagamento (Priority: P1)

Quando a pessoa atendida paga (ou o pagamento vence, ou é estornado), a Asaas chama o webhook da
API com o token secreto combinado. A API confere o token, encontra a cobrança e atualiza a
situação. A pessoa cliente da API passa a ver a cobrança como `paga`.

**Why this priority**: sem o webhook a cobrança fica `pendente` para sempre; é a metade que fecha
o ciclo do pagamento. É também a única rota nova sem o token de acesso, então é o maior risco de
segurança da spec.

**Independent Test**: com o mock, criar uma cobrança; chamar o webhook com o token secreto
correto e um evento de pagamento recebido para ela; buscar a cobrança e conferir a situação
`paga`. Repetir a mesma chamada e conferir que nada muda (idempotência).

**Acceptance Scenarios**:

1. **Given** uma cobrança `pendente`, **When** o webhook recebe, com o token correto, o evento de
   pagamento recebido ou confirmado dessa cobrança, **Then** responde 200 e a cobrança passa a
   `paga`, com a data do pagamento.
2. **Given** o mesmo evento já processado, **When** ele chega de novo, **Then** o webhook responde
   200 e a cobrança não muda (nem a data, nem a situação).
3. **Given** uma chamada sem o cabeçalho do token, com token errado ou com o token no lugar
   errado (corpo, parâmetro), **When** ela chega ao webhook, **Then** recebe 401 no envelope e
   nada muda.
4. **Given** um evento de uma cobrança que a API não conhece ou de um tipo que a API não trata,
   **When** ele chega com o token correto, **Then** o webhook responde 200 (para a Asaas não
   reenviar sem fim) e nada muda; o log registra só o tipo do evento e que foi ignorado.
5. **Given** um corpo que não é JSON ou não tem os campos mínimos do evento, **When** ele chega
   com o token correto, **Then** o webhook responde 400 no envelope.
6. **Given** um evento de vencimento ou de estorno, **When** ele chega com o token correto,
   **Then** a cobrança passa a `vencida` ou `estornada`, conforme as transições permitidas
   (FR-016).
7. **Given** o token de acesso da 002 (JWT) e nenhum token do webhook, **When** a chamada chega ao
   webhook, **Then** recebe 401: o JWT não substitui o token do webhook.

---

### User Story 3 - Acompanhar as cobranças (Priority: P2)

A pessoa cliente da API lista as cobranças, filtra pelas de uma consulta ou pela situação, e vê
para cada uma o valor, a divisão e a situação atual.

**Why this priority**: a criação e o webhook já entregam o ciclo; a lista é a forma de a equipe
acompanhar o que está pendente ou pago, mas dá para testar as duas primeiras histórias sem ela.

**Independent Test**: com o mock, criar duas cobranças (de consultas diferentes), marcar uma como
paga pelo webhook, listar com o filtro de situação e conferir que só a paga volta.

**Acceptance Scenarios**:

1. **Given** cobranças existentes, **When** a pessoa lista as cobranças, **Then** recebe 200 com a
   lista paginada no mesmo formato das listas da 003 e da 004.
2. **Given** o filtro pela consulta ou pela situação, **When** a pessoa lista, **Then** só as
   cobranças que atendem aos filtros voltam; filtro fora do formato ou repetido responde 400,
   vazio é ignorado (mesmas regras das listas da 004, ADR 0025).
3. **Given** uma cobrança `pendente` ou `vencida`, **When** a pessoa a cancela pela rota de
   cobranças, **Then** recebe a confirmação, a cobrança é cancelada na Asaas (ou no mock) e passa
   a `cancelada`, continuando visível na busca e na lista.
4. **Given** uma cobrança `paga`, `cancelada` ou `estornada`, **When** a pessoa tenta cancelá-la,
   **Then** recebe 409 com o motivo e nada é enviado à Asaas.

---

### User Story 4 - Usar o sandbox da Asaas quando configurado (Priority: P2)

A pessoa responsável configura a chave do sandbox da Asaas e o token do webhook no ambiente. A
partir daí, as cobranças são criadas de verdade no sandbox (sem dinheiro real), com a divisão de
valores aplicada pela Asaas, e o webhook recebe os avisos do sandbox.

**Why this priority**: mostra que a porta funciona com a Asaas real; o mock sozinho já prova as
regras, então o sandbox vem depois.

**Independent Test**: com a chave do sandbox e o token configurados no ambiente local, criar uma
cobrança, conferir no painel do sandbox a cobrança com a divisão; simular o pagamento no painel e
conferir que a API mostra a cobrança como `paga` (o aviso chega ao webhook do ambiente que estiver
publicado; ver `docs/ASAAS.md`).

**Acceptance Scenarios**:

1. **Given** nenhuma chave do sandbox configurada, **When** o serviço sobe em qualquer ambiente,
   **Then** usa o mock.
2. **Given** a escolha do sandbox sem a chave (ou com chave vazia), **When** o serviço sobe,
   **Then** recusa subir com mensagem que diz qual variável falta, sem repetir valor nenhum.
3. **Given** a chave do sandbox configurada, **When** a pessoa cria uma cobrança, **Then** a
   cobrança é criada no sandbox com a divisão e o identificador da Asaas é guardado.
4. **Given** qualquer configuração, **When** a API fala com a Asaas, **Then** fala só com o
   endereço do sandbox; o endereço de produção da Asaas (dinheiro real) não é usado nesta spec.

---

### User Story 5 - Registrar a conta de recebimento da pessoa profissional (Priority: P1)

Antes da primeira cobrança de uma pessoa profissional, a pessoa cliente da API registra a conta
de recebimento dela: a carteira da Asaas para onde vai a parte da pessoa profissional na divisão.
O cadastro de profissionais da 003 não muda.

**Why this priority**: é pré-requisito da User Story 1 (sem carteira não há divisão); vem por
último na lista só porque é um cadastro simples.

**Independent Test**: com um token válido e uma pessoa profissional ativa, registrar a conta de
recebimento, buscá-la, alterar a carteira e conferir que a resposta da pessoa profissional na
rota da 003 continua igual.

**Acceptance Scenarios**:

1. **Given** uma pessoa profissional ativa sem conta de recebimento, **When** a pessoa registra a
   carteira, **Then** recebe 201 com a conta de recebimento.
2. **Given** uma pessoa profissional que já tem conta de recebimento, **When** a pessoa tenta
   registrar outra, **Then** recebe 409 com o motivo.
3. **Given** uma pessoa profissional inexistente ou inativa, ou uma carteira fora do formato,
   **When** a pessoa registra a conta, **Then** recebe 400 no campo.
4. **Given** uma conta de recebimento existente, **When** a pessoa altera a carteira, **Then** a
   carteira nova vale para as cobranças seguintes, e as cobranças já criadas mantêm a carteira
   que usaram.
5. **Given** nenhum token, **When** a pessoa chama qualquer rota de conta de recebimento,
   **Then** recebe 401.

---

### Edge Cases

- **Valor com mais de duas casas decimais, negativo, zero ou acima do máximo**: 400 no campo do
  valor.
- **Pedido de cobrança repetido ao mesmo tempo para a mesma consulta** (dois cliques): só um
  cria; o outro recebe 409. A criação na Asaas não pode acontecer duas vezes para a mesma consulta
  por causa da corrida.
- **A Asaas cria a cobrança, mas a resposta não chega** (tempo esgotado depois do envio): a
  cobrança não pode ficar duplicada numa nova tentativa; a API usa uma referência própria
  enviada à Asaas para reconhecer a cobrança já criada. Detalhe no plan.
- **Evento do webhook fora de ordem** (vencida chega depois de paga): transição não permitida é
  ignorada, com 200, e a cobrança mantém a situação mais avançada.
- **Webhook chamado muitas vezes seguidas pela Asaas** (reenvio em fila): não pode ser barrado pelo
  limite de requisições anônimas da 002 (60 por hora), senão a Asaas pausa a fila de avisos.
- **Token do webhook não configurado no ambiente**: o webhook recusa toda chamada; nunca aceita
  sem token.
- **Corpo grande no webhook**: recusado antes de processar (o limite de tamanho do corpo vale
  também aqui).
- **Consulta cancelada com cobrança ativa**: o `DELETE` da 004 não toca a cobrança. A cobrança
  continua visível com a situação que tinha; quem cancelou a consulta cancela a cobrança pela
  rota própria (FR-036). Se a pessoa pagar a cobrança de uma consulta cancelada antes disso, o
  webhook registra `paga` normalmente (o dinheiro entrou); o estorno é feito no painel da Asaas e
  chega pelo webhook como `estornada`. Risco aceito, registrado no ADR.
- **Cancelar cobrança já paga, cancelada ou estornada**: 409 com o motivo; nada é enviado à
  Asaas.
- **CPF ou CNPJ inválido no pedido** (dígitos verificadores, sequência repetida, tamanho): 400 no
  campo, sem repetir o valor na mensagem.
- **Pessoa profissional sem conta de recebimento**: 409 ao pedir a cobrança, com o motivo, e
  nada é enviado à Asaas (FR-035).
- **Consulta no mesmo dia do pedido**: a cobrança vence no mesmo dia (FR-037).
- **Percentual da pessoa profissional que gera fração de centavo**: a parte dela é arredondada
  para baixo ao centavo e a sobra fica com a Lacrei Saúde (FR-011).
- **Pessoa profissional excluída (exclusão lógica) depois da cobrança**: a cobrança continua
  visível e o webhook continua atualizando a situação; a regra de exclusão da 003/004 não muda.

## Requirements *(mandatory)*

### Functional Requirements

#### Cobrança

- **FR-001**: A API DEVE permitir, a quem tem o token de acesso da 002, pedir a cobrança de uma
  consulta informando o identificador da consulta e o valor, numa rota nova de cobranças sob
  `/api/v1/`. A cobrança nasce só desse pedido explícito: agendar uma consulta (`POST` da 004)
  continua sem criar cobrança (não muda a 004).
- **FR-002**: Uma consulta DEVE ter no máximo uma cobrança ativa (`pendente` ou `paga`). Uma nova
  cobrança só é aceita se a anterior estiver `cancelada`, `vencida` ou `estornada`.
- **FR-003**: Só consulta `agendada` que ainda não começou PODE receber cobrança nova; caso
  contrário, 409 com o motivo em `details`.
- **FR-004**: O valor DEVE ser em reais, com até duas casas decimais, entre um mínimo e um máximo
  definidos no plan (o mínimo respeita o mínimo da Asaas para a forma de pagamento escolhida);
  fora disso, 400.
- **FR-005**: A forma de pagamento DEVE ser informada no pedido, `pix` ou `boleto`, com `pix`
  quando omitida; outro valor responde 400. A API NÃO DEVE criar cobrança em que a pessoa
  pagadora escolhe a forma na página da Asaas (essa opção pode abrir cartão). Pagamento com cartão
  fica fora do escopo: nenhum dado de cartão entra, passa ou é guardado na API.
- **FR-006**: A cobrança DEVE guardar: identificador próprio (UUID), consulta, valor, forma de
  pagamento, parte da pessoa profissional, parte da Lacrei Saúde, percentual aplicado, carteira de
  destino da divisão, situação, data de vencimento, link de pagamento, identificador da cobrança e
  do cliente na Asaas, data do pagamento (quando houver) e datas de criação e atualização. Nenhum
  dado de cartão, CPF, CNPJ, chave ou token. O percentual e a carteira ficam gravados na
  cobrança para que uma mudança de configuração ou de conta de recebimento não altere cobranças
  já criadas.
- **FR-007**: A cobrança DEVE ser registrada como criada só depois que a Asaas (ou o mock)
  confirmar a criação. Falha, recusa ou tempo esgotado da Asaas DEVE responder 502 no envelope,
  com mensagem em português e sem a mensagem, o corpo ou o endereço da Asaas.
- **FR-008**: A espera por resposta da Asaas DEVE ter limite de tempo definido no plan (em
  segundos, menor que o limite do servidor da 001), para um pedido não prender o serviço.
- **FR-009**: A API DEVE enviar à Asaas uma referência própria da cobrança, para reconhecer no
  webhook e numa nova tentativa a cobrança já criada, sem duplicá-la.

#### Divisão de valores (split)

- **FR-010**: Toda cobrança DEVE ser criada com a divisão de valores: a parte da pessoa
  profissional vai para a conta de recebimento dela na Asaas; o restante fica com a conta da
  Lacrei Saúde. A parte da pessoa profissional é um **percentual único** do valor, definido por
  configuração de ambiente (inteiro de 1 a 99; valor padrão definido no plan); a carteira de
  destino vem da conta de recebimento da pessoa profissional (FR-033). Configuração fora da faixa
  impede o serviço de subir, com mensagem que nomeia a variável.
- **FR-011**: As partes DEVEM somar exatamente o valor da cobrança, em centavos; a regra de
  arredondamento é única e documentada: a parte da pessoa profissional é arredondada para baixo
  ao centavo, e o centavo que sobra fica com a Lacrei Saúde.
- **FR-012**: A resposta da cobrança DEVE mostrar as duas partes em reais, para quem acompanha
  conferir a divisão sem consultar a Asaas.

#### Webhook

- **FR-013**: O webhook DEVE ser uma rota sob `/api/v1/`, sem o token de acesso da 002, e DEVE
  exigir o token secreto próprio no cabeçalho que a Asaas usa para isso. A comparação DEVE ser
  feita em tempo constante. Sem o cabeçalho, com token errado ou sem token configurado no
  ambiente: 401 no envelope.
- **FR-014**: O token do webhook DEVE vir de variável de ambiente, com no mínimo 32 caracteres; a
  API DEVE recusar subir com um token configurado mais curto que isso.
- **FR-015**: O corpo do webhook DEVE passar por serializer (P3); campos que a API não usa são
  ignorados; faltando os campos mínimos (tipo do evento, identificador da cobrança na Asaas ou
  referência própria), 400.
- **FR-016**: As transições de situação permitidas DEVEM ser: `pendente` → `paga`, `vencida` ou
  `cancelada`; `vencida` → `paga` ou `cancelada`; `paga` → `estornada`. Transição não permitida
  ou repetida é ignorada com 200 e não muda a cobrança. (`vencida` → `cancelada` pelo webhook
  incluída no `/speckit-analyze`, com aprovação da pessoa responsável em 2026-12-11: a remoção de
  uma cobrança vencida no painel da Asaas passa a aparecer na API.)
- **FR-017**: O webhook DEVE ser idempotente: o mesmo evento recebido duas ou mais vezes tem o
  mesmo efeito de recebê-lo uma vez.
- **FR-018**: Evento de cobrança desconhecida ou de tipo não tratado DEVE responder 200 sem mudar
  nada.
- **FR-019**: O webhook NÃO DEVE ser contado no limite de requisições anônimas da 002; a proteção
  dele é o token secreto. O limite de tamanho do corpo continua valendo.
- **FR-020**: Fora o webhook, toda rota nova DEVE exigir o token de acesso da 002 (P3).

#### Cancelamento

- **FR-021**: O cancelamento da consulta (`DELETE` da 004) NÃO DEVE mudar: mesmas respostas
  (204, 404 e os 409 atuais) e nenhum efeito sobre a cobrança. Cobrança e consulta são canceladas
  por rotas separadas.
- **FR-036**: A API DEVE permitir, a quem tem o token de acesso, cancelar uma cobrança pela rota
  de cobranças. Cobrança `pendente` ou `vencida`: cancelada na Asaas (ou no mock) e, depois da
  confirmação, passa a `cancelada` (a cobrança continua visível, como a consulta cancelada da
  004). `paga`, `cancelada` ou `estornada`: 409 com o motivo, nada enviado à Asaas. Falha da
  Asaas: 502 e a cobrança não muda. Estorno de cobrança paga fica fora do escopo (feito no painel
  da Asaas e refletido pelo webhook).

#### Gateway (porta, mock e sandbox)

- **FR-022**: A escolha entre o mock e o sandbox DEVE vir de configuração de ambiente, com o mock
  como padrão em todos os ambientes. Os testes e a CI DEVEM usar sempre o mock; nenhum teste PODE
  chamar a rede.
- **FR-023**: Escolhido o sandbox, a chave da Asaas DEVE estar configurada; sem ela, o serviço
  recusa subir com mensagem que nomeia a variável, sem repetir valor.
- **FR-024**: A implementação real DEVE falar só com o endereço do sandbox da Asaas. O endereço de
  produção da Asaas (dinheiro real) não é configurável nesta spec.
- **FR-025**: O mock DEVE responder como a Asaas responderia para criação, consulta e
  cancelamento de cobrança com divisão, e DEVE permitir simular falha e tempo esgotado nos testes.
- **FR-026**: As regras (valor, divisão, transições, unicidade por consulta) DEVEM estar no
  serviço de pagamentos e valer igualmente com o mock e com o sandbox; a porta só traduz pedidos e
  respostas.

#### Segurança, logs e documentação

- **FR-027**: Nenhuma chave da Asaas, token do webhook ou dado de pagamento (cartão, CPF/CNPJ da
  pessoa pagadora, link de pagamento) PODE aparecer em log, mensagem de erro, arquivo versionado,
  imagem, commit ou saída da CI. O `.env.example` documenta as variáveis novas com valores
  fictícios.
- **FR-028**: Os logs da cobrança e do webhook DEVEM registrar só identificadores (da cobrança, da
  consulta, da Asaas), tipo do evento, situação e resultado, em JSON com `request_id`.
- **FR-029**: As rotas novas DEVEM aparecer no schema OpenAPI da 005, com as respostas de erro no
  envelope; o webhook aparece como rota sem JWT, com o cabeçalho do token documentado.
- **FR-030**: `docs/ASAAS.md` DEVE explicar a porta, o mock, como ligar o sandbox, as variáveis,
  como configurar o webhook no painel da Asaas e como simular um pagamento em cada caso.
- **FR-031**: Nenhuma rota, regra ou resposta das specs 001 a 004 PODE mudar sem confirmação
  registrada da pessoa responsável. Mudanças esperadas e já autorizadas por esta spec: a lista de
  rotas públicas do teste de guarda da 002 ganha o webhook (como a 005 fez com `schema` e `docs`)
  e o schema OpenAPI ganha as rotas novas.

#### Dados da pessoa pagadora

- **FR-032**: O pedido de cobrança DEVE trazer o CPF ou o CNPJ da pessoa pagadora, só com
  dígitos ou com a pontuação usual, validado pelos dígitos verificadores (sequências repetidas
  recusadas); inválido, 400 sem repetir o valor. A API envia o documento e o nome social da pessoa
  atendida (da consulta) à Asaas para identificar a pessoa pagadora e guarda só o identificador do
  cliente devolvido pela Asaas. O documento NÃO DEVE ser guardado no banco, devolvido em resposta,
  registrado em log nem incluído em mensagem de erro (P3, P5). Nenhum outro dado da pessoa
  pagadora (e-mail, telefone, endereço) é coletado nesta spec.

#### Conta de recebimento e vencimento

- **FR-033**: A API DEVE permitir, a quem tem o token de acesso, cadastrar, consultar, listar e
  alterar a **conta de recebimento** de uma pessoa profissional: a carteira da Asaas para onde vai
  a parte dela. Uma pessoa profissional tem no máximo uma conta de recebimento (segunda: 409).
  Pessoa profissional inexistente ou inativa: 400 no campo. A carteira é validada no formato que a
  Asaas usa (conferido no plan); a API não confere na Asaas se ela existe nesta spec.
- **FR-034**: A conta de recebimento NÃO DEVE ser apagada pela API nesta spec (as cobranças
  guardam a carteira usada, FR-006); trocar a carteira vale só para cobranças novas.
- **FR-035**: Pedido de cobrança para consulta cuja pessoa profissional não tem conta de
  recebimento: 409 com o motivo, nada enviado à Asaas.
- **FR-037**: O vencimento DEVE ser calculado pela API, sem campo no pedido: 3 dias corridos
  depois da data do pedido, limitado à data do início da consulta, as duas no fuso
  `America/Sao_Paulo`; nunca antes da data do pedido.

### Key Entities

- **Cobrança**: o pedido de pagamento de uma consulta. Pertence a uma consulta (uma consulta tem
  no máximo uma cobrança ativa); guarda valor, partes da divisão, situação (`pendente`, `paga`,
  `vencida`, `cancelada`, `estornada`), forma de pagamento, percentual e carteira usados,
  vencimento, link de pagamento, identificadores da cobrança e do cliente na Asaas, referência
  própria e datas. Não guarda CPF nem CNPJ.
- **Conta de recebimento**: a carteira da Asaas de uma pessoa profissional, para onde vai a parte
  dela na divisão. No máximo uma por pessoa profissional; fica no app de pagamentos, ligada ao
  cadastro da 003 sem mudá-lo; não é apagada pela API nesta spec.
- **Evento do webhook**: o aviso da Asaas sobre a mudança de situação de uma cobrança. A API usa
  só o tipo, o identificador da cobrança na Asaas, a referência própria e a data do pagamento;
  guarda o necessário para a idempotência (FR-017), sem o corpo.
- **Porta de pagamentos**: a interface única com que o serviço fala com a Asaas; duas
  implementações, mock e sandbox.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com o mock, o ciclo completo (agendar consulta, pedir cobrança, receber o aviso de
  pagamento, ver a cobrança paga) é feito por quem lê só o `docs/ASAAS.md` em até 10 minutos, com
  comandos `curl` copiados do documento.
- **SC-002**: 100% dos testes da spec rodam sem rede (conferido na CI e com a rede desligada
  localmente); a suíte inteira continua verde e a cobertura total continua acima de 85%.
- **SC-003**: 0 chamadas ao webhook sem o token correto mudam uma cobrança, em todos os cenários
  de teste (sem cabeçalho, token errado, token no corpo, JWT no lugar do token, token não
  configurado).
- **SC-004**: O mesmo evento enviado 5 vezes ao webhook resulta em 1 mudança de situação.
- **SC-005**: Em 100% das cobranças criadas, a parte da pessoa profissional mais a parte da Lacrei
  Saúde é igual ao valor, ao centavo.
- **SC-006**: Com a Asaas fora do ar ou lenta, o pedido de cobrança responde 502 dentro do limite
  de tempo do FR-008 mais 1 s, e o serviço continua respondendo às outras rotas.
- **SC-007**: 0 ocorrências de chave da Asaas, token do webhook ou dado de pagamento nos logs da
  API, no repositório e nos logs da CI (mesma busca da 005, com os padrões novos).
- **SC-008**: Com o sandbox configurado (ação da pessoa responsável), uma cobrança com divisão é
  criada no sandbox e passa a `paga` na API depois do pagamento simulado no painel da Asaas.
- **SC-009**: 0 mudanças nas respostas das rotas das specs 001 a 004 sem confirmação (os testes
  existentes passam sem alteração, fora as autorizadas no FR-031).
- **SC-010**: 0 CPFs ou CNPJs guardados no banco, devolvidos em resposta ou registrados em log,
  conferido por teste que cria cobranças e procura o documento enviado nessas três saídas.

## Assumptions

- A divisão de valores segue o modelo da Asaas: a cobrança é criada na conta da Lacrei Saúde e a
  parte da pessoa profissional vai para a carteira (`walletId`) de outra conta Asaas. No sandbox,
  testar a divisão de verdade exige uma segunda conta (subconta) no sandbox: ação da pessoa
  responsável, com login dela.
- A Asaas avisa o webhook com um token configurado no painel e enviado num cabeçalho próprio; o
  nome exato do cabeçalho, os tipos de evento, os campos obrigatórios do cliente e o valor mínimo
  por forma de pagamento são conferidos na documentação pública da Asaas no plan (research).
- O percentual padrão da pessoa profissional (FR-010) é definido no plan e registrado em ADR; é
  um valor de demonstração, não uma política comercial da Lacrei Saúde.
- Se a research do plan mostrar que a Asaas não exige CPF ou CNPJ para criar o cliente, o FR-032
  volta para decisão da pessoa responsável antes das tasks (o dado só é coletado se for exigido).
- Produção (Render) continua com o mock enquanto a pessoa responsável não configurar a chave do
  sandbox lá; nenhuma variável nova é obrigatória para o deploy da 005 continuar funcionando.
- Um cliente HTTP novo, se o plan precisar, só entra com confirmação da pessoa responsável; o
  padrão é a biblioteca padrão do Python.
- Fora do escopo: pagamento com cartão; Asaas de produção (dinheiro real); parcelamento;
  assinaturas; notas fiscais; reembolso parcial; criação de subcontas da Asaas pela API; painel de
  conciliação; estorno pela API; qualquer mudança nas rotas de profissionais (003) e consultas
  (004); a melhoria M-030 (decisão da pessoa responsável); página estática de CORS (spec
  007).
- Próximos números livres: ADR **0033**, E-029, M-031.
