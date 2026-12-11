# Research: Cobrança de consultas com divisão de valores (mock e sandbox da Asaas)

Fase 0 do plano. Cada decisão traz o que foi escolhido, por quê e as alternativas. Itens marcados
com **(ADR)** viram ADR no fim da spec. Fatos da Asaas lidos em 2026-12-11 na documentação
pública (sem conta e sem chave), com a URL de cada um; o que a documentação não diz está marcado
como **não informado** e tem uma decisão conservadora, a conferir no sandbox (User Story 4).

## R1. Fatos da Asaas (documentação pública)

### R1.1 Endereços e autenticação da API

- Sandbox: `https://api-sandbox.asaas.com/v3`. Produção (dinheiro real, **não usado** nesta
  spec): `https://api.asaas.com/v3`. Contas, chaves e dados do sandbox e da produção não se
  misturam: chave do sandbox só funciona no endereço do sandbox.
  Fonte: <https://docs.asaas.com/docs/sandbox>
- A chave vai no cabeçalho `access_token` (esquema de segurança `apiKey`, `in: header`, nas
  páginas de referência).
  Fonte: <https://docs.asaas.com/reference/criar-novo-cliente>,
  <https://docs.asaas.com/reference/listar-clientes>
- `User-Agent`: os exemplos de referência trazem `User-Agent: NomeDaSuaAplicacao/1.0.0`; a
  obrigatoriedade não é informada. A API envia um `User-Agent` próprio mesmo assim (R3).
  Fonte: <https://docs.asaas.com/reference/criar-nova-cobranca>

### R1.2 Cliente (pessoa pagadora)

- `POST /v3/customers` tem como obrigatórios `name` e `cpfCnpj` (`"required": ["name",
  "cpfCnpj"]`, "CPF ou CNPJ do cliente"). **Conclusão: o CPF ou CNPJ é exigido, então o FR-032
  segue como está, sem voltar para a pessoa responsável.**
  Fonte: <https://docs.asaas.com/reference/criar-novo-cliente>
- "A API permite a criação de clientes duplicados"; em tempo esgotado, a orientação é conferir se
  o cadastro foi criado antes de repetir. Fonte: a mesma.
- `GET /v3/customers` aceita o filtro `cpfCnpj`. Fonte:
  <https://docs.asaas.com/reference/listar-clientes>

### R1.3 Cobrança

- `POST /v3/payments`: obrigatórios `customer`, `billingType`, `value`, `dueDate`
  (`AAAA-MM-DD`). `billingType` aceita `UNDEFINED`, `BOLETO`, `CREDIT_CARD`, `PIX` no pedido
  (`UNDEFINED` deixa a pessoa pagadora escolher, inclusive cartão: proibido pelo FR-005).
  `externalReference` é "campo livre para busca" (tamanho máximo não informado); a resposta traz
  `id` (ex.: `pay_080225913252`), `status`, `invoiceUrl` (link da fatura) e `bankSlipUrl`.
  Situações possíveis: `PENDING`, `RECEIVED`, `CONFIRMED`, `OVERDUE`, `REFUNDED`,
  `RECEIVED_IN_CASH`, `REFUND_REQUESTED`, `REFUND_IN_PROGRESS`, `CHARGEBACK_REQUESTED`,
  `CHARGEBACK_DISPUTE`, `AWAITING_CHARGEBACK_REVERSAL`, `DUNNING_REQUESTED`, `DUNNING_RECEIVED`,
  `AWAITING_RISK_ANALYSIS`.
  Fonte: <https://docs.asaas.com/reference/criar-nova-cobranca>
- `GET /v3/payments` aceita o filtro `externalReference` ("Filtrar pelo Identificador do seu
  sistema"), até 100 por página. Fonte: <https://docs.asaas.com/reference/listar-cobrancas>
- `DELETE /v3/payments/{id}` remove a cobrança, responde `{"deleted": true, "id": "pay_..."}`,
  gera o evento `PAYMENT_DELETED` e "não representa estorno"; cobrança inexistente responde 404.
  As situações que aceitam remoção **não são informadas** (a API trata a recusa como 502, R6).
  Fonte: <https://docs.asaas.com/reference/excluir-cobranca>
- **Valor mínimo de PIX e de boleto: não informado** nas páginas lidas
  (<https://docs.asaas.com/docs/cobrancas-via-pix>,
  <https://docs.asaas.com/docs/cobrancas-via-boleto>,
  <https://docs.asaas.com/reference/criar-nova-cobranca>). A busca na central de ajuda da Asaas
  indicou R$ 10,00 por parcela em boleto e PIX e R$ 5.000,00 de limite de boleto para pessoa
  física, mas as páginas da central recusaram a leitura automática (403), então esses números não
  foram confirmados. Decisão em R8.

### R1.4 Divisão de valores (split)

- A divisão vai no próprio pedido da cobrança, na lista `split`, com `walletId` (obrigatório) e
  `fixedValue` (2 casas) ou `percentualValue` (4 casas); `totalFixedValue` só para parcelamento.
  Fonte: <https://docs.asaas.com/reference/criar-nova-cobranca>
- "O Split é calculado sobre o netValue, ou seja, o valor da cobrança após o desconto das
  taxas"; valor fixo mais percentual acima do `netValue` "não pode ser processada"; divergência
  bloqueia o valor por 2 dias úteis (`PAYMENT_SPLIT_DIVERGENCE_BLOCK`) e depois cancela a divisão.
  A regra de arredondamento do percentual **não é informada**.
  Fonte: <https://docs.asaas.com/docs/split-de-pagamentos>
- `walletId` tem formato de UUID no exemplo (`7bafd95a-e783-4a62-9be1-23999af742c6`); a regra de
  formato não é escrita. O `walletId` da própria conta que cria a cobrança **não** pode ir na
  divisão ("não informe o walletId da própria conta"). A divisão precisa estar habilitada na
  conta (Integrações > Segurança), senão a criação responde `invalid_action`.
  Fonte: <https://docs.asaas.com/docs/split-de-pagamentos>

### R1.5 Webhook

- O token configurado no webhook chega no cabeçalho **`asaas-access-token`** em toda notificação;
  a Asaas orienta validá-lo antes de processar e não usar a chave da API como token.
  Fonte: <https://docs.asaas.com/docs/sobre-os-webhooks>
- O token precisa ter **entre 32 e 255 caracteres**, sem espaços, sem sequências simples, e não
  pode ser uma chave da API; o painel tem um botão "Gerar token".
  Fonte: <https://docs.asaas.com/docs/criar-novo-webhook-pela-aplicacao-web>
- Só **HTTP 200** conta como entrega; 201, 204, 3xx, 4xx, 5xx, falha de conexão e tempo esgotado
  contam como falha. Depois de **15 falhas consecutivas** a fila daquela configuração é
  interrompida: os eventos continuam sendo gerados e guardados, mas só são enviados quando a fila
  é reativada (painel ou API); eventos com mais de **14 dias** são apagados. Reenvio em
  "intervalos progressivos" (valores não lidos).
  Fonte: <https://docs.asaas.com/docs/fila-pausada>, <https://docs.asaas.com/docs/sobre-os-webhooks>
- Entrega "at least once": o mesmo evento pode chegar mais de uma vez, com o mesmo `id`
  (ex.: `evt_05b708f961d739ea7eba7e4db318f621&368604920`, com `&`: texto opaco). No envio
  "Sequencial" a ordem é preservada; no "Não Sequencial", não há garantia de ordem.
  Fonte: <https://docs.asaas.com/docs/como-implementar-idempotencia-em-webhooks>,
  <https://docs.asaas.com/docs/fila-pausada>
- O corpo tem `id`, `event`, `dateCreated`, `account` e `payment` (com `id`,
  `externalReference`, `status`, `confirmedDate`, `paymentDate`, `clientPaymentDate`,
  `invoiceUrl`, `split` e outros); campos novos podem surgir e o código não pode falhar com
  atributo desconhecido.
  Fonte: <https://docs.asaas.com/docs/webhook-para-cobrancas>
- Eventos de cobrança e quando chegam (mesma fonte): PIX pago no prazo → `PAYMENT_CREATED`,
  `PAYMENT_RECEIVED`; PIX vencido e pago → `PAYMENT_OVERDUE`, `PAYMENT_RECEIVED`; boleto pago →
  `PAYMENT_CONFIRMED` e depois `PAYMENT_RECEIVED`; estorno → `PAYMENT_REFUNDED`; vencimento →
  `PAYMENT_OVERDUE`; remoção → `PAYMENT_DELETED`. Há ainda `PAYMENT_UPDATED`,
  `PAYMENT_RESTORED`, `PAYMENT_PARTIALLY_REFUNDED`, `PAYMENT_REFUND_IN_PROGRESS`,
  `PAYMENT_REFUND_DENIED`, `PAYMENT_RECEIVED_IN_CASH_UNDONE`, os de chargeback, análise de risco,
  negativação, visualização, `PAYMENT_BANK_SLIP_CANCELLED` ("não indica a remoção da cobrança")
  e os de divisão (`PAYMENT_SPLIT_*`). Mapeamento em R9.
- Limite de requisições da API da Asaas: não informado nas páginas lidas.

## R2. App, porta e implementações (ADR)

- **Decisão**: app nova `apps/pagamentos/`, como a estrutura-alvo do AGENTS.md prevê. A porta é
  uma classe abstrata `GatewayPagamentos` em `gateway/porta.py` com quatro operações, em tipos do
  próprio app (dataclasses), nunca em JSON da Asaas:
  `criar_cliente(nome, documento) → id_cliente`,
  `buscar_cobranca_por_referencia(referencia) → CobrancaRemota | None`,
  `criar_cobranca(PedidoCobranca) → CobrancaRemota`, `cancelar_cobranca(id_asaas) → None`.
  Erros da porta: `GatewayIndisponivel` (rede, 5xx, resposta ilegível), `GatewayTempoEsgotado`,
  `GatewayRecusou` (4xx, exceto 404 no cancelamento, R6) e `CobrancaRemotaInexistente`.
  Implementações: `gateway/mock.py` (`GatewayMock`) e `gateway/asaas.py` (`GatewayAsaasSandbox`).
  `gateway/__init__.py` expõe `obter_gateway()`, que escolhe pela configuração (R4).
- **Regras no serviço** (`services.py`), nunca no gateway (FR-026): valor, divisão, vencimento,
  transições, unicidade. O gateway só traduz pedido e resposta.
- **Mock sem estado** (FR-025): cada resposta é derivada do pedido, com identificadores
  aleatórios (`cus_mock_<hex>`, `pay_mock_<hex>`) e link em domínio reservado
  (`https://pagamento.mock.invalid/i/<id>`); a busca por referência devolve `None`; o
  cancelamento sempre confirma. Sem estado, o mock funciona igual com 2 workers do gunicorn (um
  estado em memória ficaria em um só processo e o cancelamento cairia no outro).
- **Alternativas**: chamar a Asaas direto no serviço (regras e HTTP misturados, testes só com
  patch de rede); mock com estado no banco (tabela só para teste, mais código a manter); biblioteca
  de cliente da Asaas (dependência nova, P8; não há SDK oficial em Python na documentação lida).

## R3. Cliente HTTP com a biblioteca padrão e limite de tempo (ADR)

- **Decisão**: `urllib.request` da biblioteca padrão, **sem dependência nova**. Pedido JSON,
  cabeçalhos `access_token`, `Content-Type: application/json`, `Accept: application/json` e
  `User-Agent: lacrei-consultas-api/<APP_VERSION>`. Endereço base fixo no código,
  `https://api-sandbox.asaas.com/v3`, sem variável (FR-024): não há como apontar para a produção
  da Asaas sem mudar código e passar por revisão.
- **Limite de tempo (FR-008)**: **10 s no total por pedido da API**, somando todas as chamadas à
  Asaas daquele pedido (até 4 na criação, R7); cada chamada recebe como `timeout` o que resta do
  prazo (mínimo 1 s). O gunicorn mata o worker em 30 s (`--timeout 30`, spec 001); 10 s deixa
  20 s de folga para banco e resposta. SC-006 fica: 502 em até 11 s.
- **Tratamento de resposta**: 2xx com JSON → resultado; 4xx → `GatewayRecusou` (só o status vai
  para o log); 5xx, `URLError`, conexão recusada, JSON ilegível → `GatewayIndisponivel`;
  `TimeoutError`/`socket.timeout` → `GatewayTempoEsgotado`. A mensagem e o corpo da Asaas nunca
  vão para a resposta nem para o log (FR-007, FR-027): `HTTPError` e `URLError` carregam o
  endereço e às vezes o corpo, então o log registra só o tipo da exceção e o status.
- **Alternativas**: `requests` ou `httpx` (dependência nova; a pessoa responsável pediu urllib como
  padrão, e os ganhos, sessão reaproveitada e API mais curta, não pagam a dependência para 4
  chamadas); limite por chamada sem prazo total (4 chamadas × 10 s = 40 s passariam do gunicorn).

## R4. Configuração e variáveis novas (ADR)

| Variável | Padrão | Regra | Erro na inicialização (nunca repete o valor) |
| --- | --- | --- | --- |
| `ASAAS_AMBIENTE` | `mock` | `mock` ou `sandbox` | outro valor: "ASAAS_AMBIENTE inválido. Valores aceitos: mock, sandbox." |
| `ASAAS_API_KEY` | vazio | obrigatória com `sandbox`; ignorada com `mock` | "Variáveis de ambiente obrigatórias ausentes: ASAAS_API_KEY" (via `require_env`) |
| `ASAAS_WEBHOOK_TOKEN` | vazio | opcional; se definida, 32 a 255 caracteres e sem espaço (mesma regra do painel da Asaas, R1.5) | "ASAAS_WEBHOOK_TOKEN deve ter de 32 a 255 caracteres, sem espaços." |
| `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` | `80` | inteiro de 1 a 99 | "PAGAMENTOS_PERCENTUAL_PROFISSIONAL deve ser um número inteiro de 1 a 99." |

- Lidas em `config/settings/base.py` (valem em todos os ambientes, sem nada obrigatório: o
  deploy da 005 continua subindo com o mock). `config/settings/test.py` **fixa**
  `ASAAS_AMBIENTE = "mock"` e um `ASAAS_WEBHOOK_TOKEN` de teste, para um `.env` local com
  `sandbox` nunca fazer a suíte chamar a rede (FR-022).
- Sem token configurado, o webhook recusa tudo com 401 (edge case da spec).
- Percentual padrão **80%**: valor de demonstração (não é política comercial, premissa da spec),
  escolhido porque deixa 20% para a parte da Lacrei Saúde, que paga a taxa da Asaas (R5). Com o
  valor mínimo de R$ 10,00 (R8), a parte da Lacrei Saúde é no mínimo R$ 2,00.
- **Armadilha do `$`**: as chaves da Asaas costumam começar com `$`. O `docker compose` interpreta
  `$` no `env_file` (é preciso `$$` ou aspas simples), e o `config/env.py` lê o `.env` sem tirar
  aspas. **Decisão**: `load_env_file` passa a tirar **um par de aspas simples** em volta do valor,
  como o compose faz; o `docs/ASAAS.md` manda escrever `ASAAS_API_KEY='...'`. A conferir na
  tarefa contra o comportamento real do compose (com chave fictícia).
- **Alternativas**: escolha implícita pelo simples fato de haver chave (menos uma variável, mas uma
  chave esquecida no `.env` ligaria a rede sem querer); percentual por pessoa profissional
  (decidido no clarify: único por configuração); token sem tamanho mínimo (o painel da Asaas já
  exige 32).

### Conferência (T004, 2026-12-11)

Feita com `Docker Compose version v2.39.2-desktop.1`, só com chave fictícia e sem subir
contêiner: `teste.env` e um `compose.yml` mínimo (serviço `t`, `image: python:3.13-slim`,
`env_file: teste.env`) no scratchpad da sessão, fora do repositório, lidos com
`docker compose -f compose.yml config`. Os dois arquivos foram apagados depois.

| Linha no `env_file` | Valor que o contêiner recebe |
| --- | --- |
| `SEM_ASPAS=$aact_ficticia_123` | vazio (o compose interpola `$aact_ficticia_123` como variável) |
| `ASPAS_SIMPLES='$aact_ficticia_123'` | `$aact_ficticia_123` (um par de aspas simples tirado, `$` literal) |
| `ASPAS_DUPLAS="$aact_ficticia_123"` | vazio (aspas duplas interpolam) |
| `DOLAR_DUPLO=$$aact_ficticia_123` | `$aact_ficticia_123` (`$$` vira `$`) |
| `ASPAS_NO_MEIO=abc'def'` | `abc'def'` (aspas que não envolvem o valor inteiro ficam) |

Avisos: dois `The "aact_ficticia_123" variable is not set. Defaulting to a blank string.`
(um por `SEM_ASPAS` e outro por `ASPAS_DUPLAS`). Na saída do `config`, o `$` literal aparece
escrito `$$`, que é o escape do próprio YAML do compose, não o valor.

**Resultado**: o compose tira exatamente um par de aspas simples em volta do valor inteiro e
mantém o `$`. A decisão acima vale sem mudança: `load_env_file` faz o mesmo (T007) e o
`docs/ASAAS.md` manda escrever `ASAAS_API_KEY='...'`. Sem aspas ou com aspas duplas, a chave
chegaria vazia ao contêiner, com aviso.

## R5. Divisão por valor fixo calculado pela API (ADR)

- **Decisão**: a API calcula a parte da pessoa profissional em reais e envia
  `split: [{"walletId": <carteira>, "fixedValue": <parte>}]`. Nada vai para a carteira da Lacrei
  Saúde na lista: a cobrança é da conta dela, que fica com o restante.
- **Cálculo (FR-011)**, em centavos inteiros: `parte_profissional = floor(valor_centavos ×
  percentual / 100)`; `parte_lacrei = valor_centavos − parte_profissional`. As duas somam o valor
  exato; a sobra de fração vai para a Lacrei Saúde. Exemplo: R$ 99,99 a 80% → 7999,2 → R$ 79,99
  para a pessoa profissional e R$ 20,00 para a Lacrei Saúde.
- **Por que valor fixo e não `percentualValue`**: a Asaas aplica o percentual sobre o `netValue`
  (valor menos a taxa, R1.4) e não documenta o arredondamento. Com percentual, a parte real da
  pessoa profissional seria menor que a mostrada pela API e dependeria da taxa da conta; com valor
  fixo, o que a API mostra (FR-012) é exatamente o que a Asaas repassa.
- **Consequência**: a taxa da Asaas sai da parte da Lacrei Saúde; `valor_lacrei` na resposta é a
  parte **bruta**, antes da taxa (documentado no contrato e no `docs/ASAAS.md`). Se o percentual
  for alto e o valor baixo a ponto de a parte fixa passar do `netValue`, a Asaas recusa e a API
  responde 502 (risco documentado; com 80% e mínimo de R$ 10,00 a folga é de R$ 2,00).
- **Alternativas**: `percentualValue` (descrito acima); calcular o `netValue` na API (exigiria
  saber a taxa de cada conta e forma de pagamento, que a API não tem).

## R6. Cancelamento da cobrança

- **Decisão**: `DELETE /api/v1/cobrancas/<id>/` (como o cancelamento lógico da consulta na 004,
  ADR 0022): trava a linha da cobrança; `pendente` ou `vencida` → `DELETE /v3/payments/{id}` na
  Asaas; com a confirmação, `cancelada`, 204. `paga`, `cancelada`, `estornada` → 409 sem chamar a
  Asaas. Falha, recusa ou tempo esgotado → 502 e a cobrança não muda. **404 da Asaas** (a cobrança
  já foi removida no painel) conta como cancelada: o resultado desejado já existe.
- O `PAYMENT_DELETED` que a Asaas manda depois chega com a cobrança já `cancelada` e é ignorado
  (transição repetida, FR-016).
- **Alternativas**: `POST /cobrancas/<id>/cancelamento/` (mais explícito, mas foge do padrão da
  004 para a mesma ideia de cancelamento lógico).

## R7. Uma cobrança ativa por consulta, corrida e tempo esgotado (ADR)

- **Corrida (dois pedidos para a mesma consulta)**: como a 004 (ADR 0021), trava por
  `select_for_update` na **linha da consulta**, mantida durante a chamada à Asaas (no máximo
  10 s, R3). O segundo pedido espera, depois vê a cobrança ativa e recebe 409. Segunda garantia
  no banco: **restrição parcial única** em `consulta` para `situacao IN ('pendente', 'paga')`;
  se um caminho futuro esquecer a trava, o banco recusa e o serviço responde 409.
- **Efeito da trava**: enquanto a cobrança é criada, o `PUT`, `PATCH` e `DELETE` da 004 sobre a
  mesma consulta esperam até 10 s (respostas da 004 não mudam, só o tempo). Nenhum caminho trava
  consulta e cobrança em ordem inversa: criar trava a consulta e insere a cobrança; cancelar e o
  webhook travam só a cobrança; não há impasse.
- **Tempo esgotado depois do envio (FR-009)**: a referência própria é **determinística**:
  `externalReference = "<id da consulta>.<n>"`, com `n` = número de cobranças locais da consulta
  + 1 (calculado sob a trava). Se a Asaas criou a cobrança e a resposta se perdeu, nada é gravado
  localmente e `n` não muda; a próxima tentativa usa a mesma referência. Antes de criar, o serviço
  busca na Asaas pela referência (`GET /v3/payments?externalReference=`); achando uma cobrança
  não removida, **remove-a** (`DELETE`) e cria a nova. Uma regra só, sem comparar valor e divisão
  da órfã com o pedido novo. A órfã não pode ter sido paga na prática: o link nunca saiu da API e
  o cliente é criado com notificações desligadas (`notificationDisabled: true`).
- **Ordem das chamadas na criação**: `criar_cliente` → `buscar_cobranca_por_referencia` →
  (`cancelar_cobranca` da órfã) → `criar_cobranca`. Todas dentro do prazo de 10 s.
- **Cliente novo por cobrança**: a API não guarda CPF/CNPJ (FR-032), então não tem como saber se
  a pessoa pagadora já é cliente; buscar por `cpfCnpj` poria o documento na URL. A Asaas aceita
  clientes duplicados (R1.2). Do que abrimos mão: clientes repetidos na conta Asaas da Lacrei
  Saúde (um por cobrança).
- **Alternativas**: gravar a cobrança antes em situação interna `processando` (sem trava longa,
  mas cria uma sexta situação, exige reconciliação de `processando` órfãs e muda o "registrada só
  depois da confirmação" do FR-007); referência aleatória por tentativa (duplicaria a cobrança na
  Asaas a cada tempo esgotado); adotar a órfã quando igual (mais um ramo e uma comparação de
  divisão para um caso raro).

## R8. Faixa de valor e forma de pagamento

- **Decisão**: valor de **R$ 10,00 a R$ 5.000,00**, duas casas decimais, para PIX e boleto. Fixo
  no código (constante), não em variável.
- **Por quê**: a documentação não informa mínimo nem máximo (R1.3). R$ 10,00 é o maior mínimo
  encontrado nas fontes da Asaas (parcela de boleto e PIX, não confirmado), então serve às duas
  formas; R$ 5.000,00 é o limite de boleto para pessoa física citado pela Asaas e cobre com folga
  o preço de uma consulta. Os dois são conferidos no sandbox (User Story 4) e, se a Asaas recusar
  dentro da faixa, a API responde 502 sem gravar nada.
- **Forma**: `pix` (padrão) → `PIX`; `boleto` → `BOLETO`. `UNDEFINED` e `CREDIT_CARD` nunca são
  enviados (FR-005).
- **Alternativas**: faixa por forma de pagamento (sem número confirmado para diferenciar); faixa
  por variável (mais configuração sem necessidade).

## R9. Webhook: token, idempotência e eventos (ADR)

- **Rota**: `POST /api/v1/webhooks/asaas/` (nome de rota `webhook_asaas`), sem JWT.
- **Token (FR-013)**: classe de autenticação própria `TokenWebhookAsaas` que lê o cabeçalho
  `asaas-access-token` (`request.META["HTTP_ASAAS_ACCESS_TOKEN"]`) e compara com
  `hmac.compare_digest` sobre bytes UTF-8. Sem token configurado, sem cabeçalho ou diferente →
  401 `authentication_failed` no envelope. A classe define `authenticate_header`, senão o DRF
  converteria o 401 em 403. Token em outro lugar (corpo, query string) é ignorado → 401. A view
  usa **só** essa autenticação: um JWT no `Authorization` não é lido → 401 (US2-7).
- **Fora do limite anônimo (FR-019)**: `throttle_classes = []` na view. A proteção é o token de
  32+ caracteres. **Limite de corpo (corrigido no `/speckit-analyze`)**: o
  `DATA_UPLOAD_MAX_MEMORY_SIZE` do Django **não** vale para corpo JSON lido pelo DRF
  (`Request._load_stream` usa o próprio `HttpRequest` como fluxo, sem passar por `request.body`;
  conferido no DRF instalado). Por isso o webhook confere o `Content-Length` depois da autenticação e antes de ler o corpo; acima de `DATA_UPLOAD_MAX_MEMORY_SIZE` (2,5 MB, padrão do Django) responde 400 `bad_request`. Corpo sem `Content-Length` (envio em
  partes) chega vazio ao DRF e cai no 400 dos campos mínimos. As outras rotas da API (todas com
  JWT, specs 001 a 004) ficam como estão; a lacuna vira a melhoria M-035.
- **Corpo (FR-015)**: serializer que lê só `id` (do evento, opcional), `event` e `payment.id`,
  `payment.externalReference`, `payment.clientPaymentDate`, `payment.paymentDate`,
  `payment.confirmedDate`; o resto é ignorado (a Asaas avisa que campos novos aparecem). Falta de
  `event` ou de `payment.id` e `payment.externalReference` juntos → 400.
- **Eventos tratados** (os demais respondem 200 sem mudar nada, FR-018):

  | Evento | Situação alvo |
  | --- | --- |
  | `PAYMENT_RECEIVED`, `PAYMENT_CONFIRMED` | `paga` |
  | `PAYMENT_OVERDUE` | `vencida` |
  | `PAYMENT_DELETED` | `cancelada` (de `pendente` ou `vencida`) |
  | `PAYMENT_REFUNDED` | `estornada` |

  Data do pagamento: `clientPaymentDate`, senão `paymentDate`, senão `confirmedDate`, senão a
  data do recebimento do evento em `America/Sao_Paulo`.
- **Idempotência (FR-017) pela máquina de estados**, sem tabela de eventos: o serviço trava a
  linha da cobrança e só aplica transição permitida (FR-016); repetida ou fora de ordem é ignorada
  com 200. Toda transição permitida leva a um estado do qual o mesmo evento não sai de novo, então
  receber o evento N vezes tem o efeito de recebê-lo uma vez (SC-004), e a `data_pagamento` só é
  gravada na transição para `paga`. A busca é pelo `payment.id` (`asaas_id`, único) e, sem ele,
  pela `externalReference`.
- **Por que sem tabela**: a Asaas recomenda guardar o `id` do evento com restrição única
  (<https://docs.asaas.com/docs/como-implementar-idempotencia-em-webhooks>), mas aqui cada evento
  tratado é uma transição de estado que, repetida, não tem efeito. Uma tabela cresceria sem
  limite (P5: guardar o mínimo; P8) e exigiria limpeza. O log registra o `id` do evento, o tipo e
  o resultado para auditoria.
- **Respostas**: 200 com `{"recebido": true}` para evento aplicado, ignorado ou de cobrança
  desconhecida (só 200 conta como entrega, R1.5); 400 para corpo ilegível ou sem os campos
  mínimos; 401 para token. Nenhum 5xx esperado; erro inesperado vira 500 no envelope, que a Asaas
  reenvia.
- **`vencida → cancelada` pelo webhook (decidido no `/speckit-analyze`)**: o FR-016 passou a
  incluir a transição, com aprovação da pessoa responsável. Uma cobrança vencida removida no painel
  da Asaas (`PAYMENT_DELETED`) passa a `cancelada` na API, como a rota de cancelamento já fazia
  (FR-036). Sem efeito na unicidade: nem `vencida` nem `cancelada` contam como ativa (FR-002).
- **Alternativas**: tabela de eventos processados (descrito acima); fila assíncrona respondendo
  200 antes de processar (precisa de worker, fora do escopo da 005); token na URL (aparece em log
  de proxy; a Asaas usa cabeçalho).

## R10. Dados da pessoa pagadora (P3, P5)

- **Decisão**: campo `cpf_cnpj_pagador` no pedido, um campo de serializer próprio
  (`CpfCnpjField`) que aceita só dígitos ou a pontuação usual (`.`, `-`, `/`), tira a pontuação,
  exige 11 ou 14 dígitos, recusa sequência repetida e confere os dígitos verificadores. Mensagens
  fixas, sem repetir o valor. O valor existe só na memória do pedido: vai no corpo do
  `POST /v3/customers` e é descartado. O nome enviado é o `nome_social_pessoa_atendida` da
  consulta.
- **Proteções**: o campo é `write_only`; não entra em `__repr__`, log ou mensagem; o teste do
  SC-010 cria cobranças e procura o documento no banco (todas as tabelas do app), nas respostas e
  nos logs capturados.
- **Alternativas**: guardar o documento cifrado para reaproveitar cliente (dado pessoal guardado
  sem necessidade, P5).

## R11. Conta de recebimento (ADR)

- **Decisão**: modelo `ContaRecebimento` no app de pagamentos, `OneToOne` com `Profissional`
  (`PROTECT`), campo `carteira` (`UUIDField`, o `walletId` da Asaas no formato do exemplo, R1.4).
  Rotas `/api/v1/contas-recebimento/` com `GET` (lista, filtro `profissional`), `POST`, e
  `/<id>/` com `GET`, `PUT`, `PATCH`. **Sem `DELETE`** (405, FR-034). Na alteração, só `carteira`
  muda; `profissional` enviado diferente do atual → 400.
- A cobrança grava a carteira e o percentual usados (FR-006): trocar a carteira não muda cobrança
  já criada.
- A API não confere na Asaas se a carteira existe (FR-033); carteira inexistente ou da própria
  conta é recusada pela Asaas na criação da cobrança → 502.
- **Alternativas**: campo novo em `Profissional` (muda a 003, recusado no clarify).

## R12. Vencimento

- `vencimento = min(hoje + 3 dias, data do início da consulta)`, as duas datas em
  `America/Sao_Paulo` (`timezone.localdate`), nunca antes de hoje. Como a consulta precisa
  estar no futuro (FR-003), a data do início nunca é anterior a hoje. `agora` injetável no serviço,
  como na 004.

## R13. Logs

- Logger `api.pagamentos`. Registra: cobrança criada (id da cobrança, id da consulta,
  `asaas_id`), recusa da Asaas (só o status HTTP e a operação), tempo esgotado, cancelamento,
  evento do webhook (id do evento, tipo, id da cobrança ou "desconhecida", resultado
  `aplicado`/`ignorado`). Nunca: CPF/CNPJ, nome, link de pagamento, valor da chave, token,
  corpo da Asaas, URL chamada (FR-027, FR-028). O formatter JSON da 002 já põe o `request_id`.

## R14. Testes sem rede

- Testes de serviço e de rota usam o `GatewayMock` (configuração de teste fixa). Falha e tempo
  esgotado são simulados com `mock.patch.object` nos métodos do gateway (`side_effect` com as
  exceções da porta), sem mudar o mock de produção.
- `GatewayAsaasSandbox` é testado com `urllib.request.urlopen` substituído por um dublê
  (`mock.patch`), que confere método, caminho, cabeçalhos (`access_token`, `User-Agent`), corpo
  (com `split` e `externalReference`) e o `timeout` passado, e devolve respostas ou levanta
  `HTTPError`, `URLError` e `TimeoutError`.
- Guarda de rede: um teste confere que, nas settings de teste, `obter_gateway()` devolve o mock
  mesmo com `ASAAS_AMBIENTE=sandbox` no ambiente; outro substitui `socket.create_connection` por
  uma função que falha e roda o ciclo completo (criar, webhook, cancelar).
- Corrida: `APITransactionTestCase` com 2 threads pedindo a cobrança da mesma consulta, com o
  mock atrasado por um `threading.Event`; espera-se um 201 e um 409, e uma única chamada a
  `criar_cobranca` (como `test_concorrencia.py` da 004).
- Rotas públicas: `ROTAS_PUBLICAS` de `apps/core/tests/test_autenticacao.py` ganha
  `webhook_asaas` (autorizado pelo FR-031; o tasks.md da 005 esqueceu o equivalente, E-021).

## R15. Erro 502 no envelope

- **Decisão**: código novo `payment_gateway_error` na tabela `MENSAGENS` de
  `apps/core/exceptions.py`, com a mensagem "Não foi possível falar com o serviço de pagamentos.
  Tente novamente em alguns minutos.", e a exceção `GatewayError` (502) no mesmo arquivo, como o
  `ConflictError` (409). Sem `details`.
- **Alternativas**: reutilizar `internal_error` (mistura erro nosso com erro da Asaas; a pessoa
  cliente não saberia que pode tentar de novo).
