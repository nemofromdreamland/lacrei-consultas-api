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
pessoa profissional para a divisão, a lista de rotas públicas) estão marcados como perguntas para
o clarify ou como premissas.

## Clarifications

### Session 2026-12-11

(preenchido pelo `/speckit-clarify`)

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

1. **Given** um token válido e uma consulta agendada que ainda não tem cobrança ativa, **When** a
   pessoa pede a cobrança com um valor válido, **Then** recebe 201 com a cobrança: identificador
   próprio, identificador da consulta, valor, parte da pessoa profissional, parte da Lacrei
   Saúde, situação `pendente`, data de vencimento e link de pagamento.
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
- **Consulta cancelada com cobrança ativa**: [NEEDS CLARIFICATION: o que acontece com a cobrança
  quando a consulta é cancelada pela rota da 004? Opções: a cobrança pendente é cancelada junto
  na Asaas (muda o efeito do `DELETE` da 004, sem mudar a resposta); o cancelamento da consulta é
  recusado com 409 enquanto houver cobrança ativa (muda a regra da 004); ou nada muda na 004 e a
  cobrança é cancelada por rota própria. E a cobrança já paga: estorno automático, estorno manual
  ou fora do escopo?]
- **Pessoa profissional sem dados de recebimento para a divisão**: 409 ao pedir a cobrança, com o
  motivo, e nada é enviado à Asaas.
- **Pessoa profissional excluída (exclusão lógica) depois da cobrança**: a cobrança continua
  visível e o webhook continua atualizando a situação; a regra de exclusão da 003/004 não muda.

## Requirements *(mandatory)*

### Functional Requirements

#### Cobrança

- **FR-001**: A API DEVE permitir, a quem tem o token de acesso da 002, pedir a cobrança de uma
  consulta informando o identificador da consulta e o valor, numa rota nova de cobranças sob
  `/api/v1/`. A cobrança nasce só desse pedido explícito: agendar uma consulta (`POST` da 004)
  continua sem criar cobrança. (Padrão desta spec, porque não muda a 004; o clarify pode revê-lo.)
- **FR-002**: Uma consulta DEVE ter no máximo uma cobrança ativa (`pendente` ou `paga`). Uma nova
  cobrança só é aceita se a anterior estiver `cancelada`, `vencida` ou `estornada`.
- **FR-003**: Só consulta `agendada` que ainda não começou PODE receber cobrança nova; caso
  contrário, 409 com o motivo em `details`.
- **FR-004**: O valor DEVE ser em reais, com até duas casas decimais, entre um mínimo e um máximo
  definidos no plan (o mínimo respeita o mínimo da Asaas para a forma de pagamento escolhida);
  fora disso, 400.
- **FR-005**: A forma de pagamento DEVE ser só PIX ou boleto (ou uma cobrança em que a pessoa
  pagadora escolhe entre os dois na página da Asaas). Pagamento com cartão fica fora do escopo:
  nenhum dado de cartão entra, passa ou é guardado na API.
- **FR-006**: A cobrança DEVE guardar: identificador próprio (UUID), consulta, valor, parte da
  pessoa profissional, parte da Lacrei Saúde, situação, data de vencimento, link de pagamento,
  identificador da cobrança na Asaas, data do pagamento (quando houver) e datas de criação e
  atualização. Nenhum dado de cartão, chave ou token.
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
  Lacrei Saúde. [NEEDS CLARIFICATION: como a parte da pessoa profissional é definida (percentual
  único por configuração, percentual por pessoa profissional ou valor fixo) e onde ficam os dados
  de recebimento dela na Asaas (campo novo no cadastro da 003, que muda as respostas da 003, ou
  cadastro próprio no app de pagamentos, sem mexer na 003)?]
- **FR-011**: As partes DEVEM somar exatamente o valor da cobrança, em centavos; a regra de
  arredondamento é única e documentada (por exemplo, o centavo que sobra fica com a Lacrei Saúde).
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
  `cancelada`; `vencida` → `paga`; `paga` → `estornada`. Transição não permitida ou repetida é
  ignorada com 200 e não muda a cobrança.
- **FR-017**: O webhook DEVE ser idempotente: o mesmo evento recebido duas ou mais vezes tem o
  mesmo efeito de recebê-lo uma vez.
- **FR-018**: Evento de cobrança desconhecida ou de tipo não tratado DEVE responder 200 sem mudar
  nada.
- **FR-019**: O webhook NÃO DEVE ser contado no limite de requisições anônimas da 002; a proteção
  dele é o token secreto. O limite de tamanho do corpo continua valendo.
- **FR-020**: Fora o webhook, toda rota nova DEVE exigir o token de acesso da 002 (P3).

#### Cancelamento

- **FR-021**: [NEEDS CLARIFICATION: ver o caso "Consulta cancelada com cobrança ativa" em Edge
  Cases.] Qualquer que seja a decisão, a resposta do `DELETE` da 004 (204, 404 e os 409 atuais)
  NÃO PODE mudar sem confirmação da pessoa responsável.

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

- **FR-032**: [NEEDS CLARIFICATION: a Asaas exige um cliente (pessoa pagadora) com nome e CPF ou
  CNPJ para criar a cobrança, e a 004 guarda da pessoa atendida só o nome social (P5). Opções:
  CPF/CNPJ informado no pedido, enviado à Asaas e não guardado na API (só o identificador do
  cliente na Asaas fica); uma pessoa pagadora única configurada no ambiente (demonstração, sem dado
  pessoal na API); ou guardar o documento na API (contra a P5).]

### Key Entities

- **Cobrança**: o pedido de pagamento de uma consulta. Pertence a uma consulta (uma consulta tem
  no máximo uma cobrança ativa); guarda valor, partes da divisão, situação (`pendente`, `paga`,
  `vencida`, `cancelada`, `estornada`), vencimento, link de pagamento, identificador na Asaas,
  referência própria e datas.
- **Dados de recebimento da pessoa profissional**: o que a Asaas precisa para mandar a parte da
  pessoa profissional para a conta dela (o identificador da carteira na Asaas). Onde ficam é
  pergunta do clarify (FR-010).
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

## Assumptions

- A divisão de valores segue o modelo da Asaas: a cobrança é criada na conta da Lacrei Saúde e a
  parte da pessoa profissional vai para a carteira (`walletId`) de outra conta Asaas. No sandbox,
  testar a divisão de verdade exige uma segunda conta (subconta) no sandbox: ação da pessoa
  responsável, com login dela.
- A Asaas avisa o webhook com um token configurado no painel e enviado num cabeçalho próprio; o
  nome exato do cabeçalho, os tipos de evento, os campos obrigatórios do cliente e o valor mínimo
  por forma de pagamento são conferidos na documentação pública da Asaas no plan (research).
- O vencimento padrão da cobrança é definido no plan (por exemplo, a data da consulta ou alguns
  dias depois do pedido), sem campo de vencimento no pedido nesta spec.
- Produção (Render) continua com o mock enquanto a pessoa responsável não configurar a chave do
  sandbox lá; nenhuma variável nova é obrigatória para o deploy da 005 continuar funcionando.
- Um cliente HTTP novo, se o plan precisar, só entra com confirmação da pessoa responsável; o
  padrão é a biblioteca padrão do Python.
- Fora do escopo: pagamento com cartão; Asaas de produção (dinheiro real); parcelamento;
  assinaturas; notas fiscais; reembolso parcial; criação de subcontas da Asaas pela API; painel de
  conciliação; mudança nas rotas de profissionais e consultas além do que o clarify decidir com
  confirmação; a melhoria M-030 (decisão da pessoa responsável); página estática de CORS (spec
  007).
- Próximos números livres: ADR **0033**, E-029, M-031.
