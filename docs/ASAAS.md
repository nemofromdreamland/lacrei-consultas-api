# Pagamentos com a Asaas: mock e sandbox

Guia da cobrança de consultas com divisão de valores (spec `006-asaas-mock`). Serve para duas
pessoas: quem quer ver o ciclo completo no próprio computador, sem conta na Asaas (com o
**mock**, em até 10 minutos), e a pessoa responsável pelo projeto, que testa no **sandbox** da
Asaas (ambiente de testes, dinheiro fictício). Rotas e campos completos no README (seções
"Cobranças", "Contas de recebimento" e "Webhook da Asaas") e nos contratos em
[specs/006-asaas-mock/contracts/](../specs/006-asaas-mock/contracts/).

## Como a API fala com a Asaas

Toda conversa com a Asaas passa por uma **porta** (`apps/pagamentos/gateway/porta.py`): uma
interface com quatro operações (criar cliente, buscar cobrança pela referência, criar cobrança,
cancelar cobrança). As regras de negócio (`apps/pagamentos/services.py`) só conhecem a porta, e
a variável `ASAAS_AMBIENTE` escolhe qual implementação atende (ADR 0033):

| Implementação | Arquivo | Rede | Quando |
| --- | --- | --- | --- |
| **Mock** | `gateway/mock.py` | nenhuma | padrão em todos os ambientes e **sempre** nos testes |
| **Sandbox** | `gateway/asaas.py` | `https://api-sandbox.asaas.com/v3`, com `urllib` | só com `ASAAS_AMBIENTE=sandbox` e a chave |

O **mock** responde como a Asaas responderia, sem guardar nada e sem abrir conexão: a cobrança
ganha um identificador `pay_mock_` seguido de 12 caracteres aleatórios e um link de pagamento em
`https://pagamento.mock.invalid/...` (domínio `.invalid`, reservado e que nunca abre). Ele recusa,
como a Asaas, forma de pagamento fora de `pix` e `boleto` e divisão que não deixa nada para a
Lacrei Saúde. Por ser sem estado, funciona igual com os 2 workers do gunicorn.

O **sandbox** fala com o endereço de testes da Asaas, fixo no código. Todas as chamadas de um
pedido da API somam no máximo **10 s**; passou disso, ou a Asaas recusou, ou respondeu algo
ilegível, a API responde **502** `payment_gateway_error` e não grava nada. Não existe opção de
produção (dinheiro real): ligar a Asaas de produção exige mudança de código, decisão e ADR
próprios. O endereço de produção é proibido no código, e um teste confere isso.

## Variáveis

Nenhuma é obrigatória: sem elas, a API sobe com o mock. Valor inválido impede a inicialização,
com uma mensagem que nomeia a variável e nunca repete o valor.

| Variável | Padrão | Regra | Segredo |
| --- | --- | --- | --- |
| `ASAAS_AMBIENTE` | `mock` | `mock` ou `sandbox` | não |
| `ASAAS_API_KEY` | vazia | obrigatória com `sandbox`; ignorada com `mock` | **sim** |
| `ASAAS_WEBHOOK_TOKEN` | vazia | de 32 a 255 caracteres, sem espaço; vazia, o webhook recusa tudo com 401 | **sim** |
| `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` | `80` | inteiro de 1 a 99 | não |

- As chaves da Asaas começam com `$`. No `.env` local, escreva a chave **entre aspas simples**
  (`ASAAS_API_KEY='...'`): sem aspas ou com aspas duplas, o `docker compose` trata o `$` como
  variável e a chave chega **vazia** ao contêiner (conferido na T004, research R4). No painel do
  Render, cole o valor sem aspas.
- Nunca cole a chave ou o token em chat, issue, PR, commit ou print de tela. Se um deles vazar,
  gere outro no painel da Asaas (ou com o comando abaixo) e troque nos lugares onde está.
- Os testes ignoram o `.env`: `config/settings/test.py` fixa o mock e um token fictício, então a
  suíte nunca chama a rede.

## Divisão de valores

A cobrança é criada na conta da Lacrei Saúde, e a API manda junto a parte da pessoa profissional
como **valor fixo** em reais para a carteira dela (`walletId`), que vem da conta de recebimento
cadastrada (ADR 0034). A Lacrei Saúde fica com o resto.

- **Cálculo**, em centavos inteiros: parte da pessoa profissional = valor × percentual ÷ 100,
  arredondado **para baixo**; parte da Lacrei Saúde = valor − parte da pessoa profissional. As
  duas somam sempre o valor exato. Exemplo com 80%: R$ 99,99 → R$ 79,99 e R$ 20,00 (a fração de
  centavo vai para a Lacrei Saúde).
- **A taxa da Asaas sai da parte da Lacrei Saúde.** `valor_lacrei` na resposta é a parte bruta,
  antes da taxa; o que a pessoa profissional recebe é exatamente `valor_profissional`.
- O percentual é o mesmo para todas as pessoas profissionais (variável acima) e fica gravado em
  cada cobrança (`percentual_profissional`): mudar a variável só vale para cobranças novas.
- Percentual alto com valor baixo pode deixar a parte fixa acima do que sobra depois da taxa; a
  Asaas recusa e a API responde 502. Com 80% e o mínimo de R$ 10,00, a folga é de R$ 2,00.
- Faixa aceita: **R$ 10,00 a R$ 5.000,00**, com até 2 casas, para PIX e boleto. A documentação
  da Asaas não publica mínimo nem máximo; esses dois números vieram da central de ajuda dela e
  **ainda precisam ser conferidos no sandbox** (passo 7 do roteiro abaixo).
- Vencimento: 3 dias depois do pedido, ou o dia da consulta, se ela for antes.

## Ciclo completo com o mock (até 10 minutos)

Copiado do [quickstart da spec](../specs/006-asaas-mock/quickstart.md), passos 2 a 5. Rode no
Git Bash (Windows) ou em qualquer shell POSIX, com `curl`, `python` e o `date` do GNU. Os corpos
não têm acento, então o `-d` do `curl` funciona no Git Bash (E-013).

### 1. Serviço no ar, token do webhook e conta da API

```bash
cp .env.example .env
```

Gere o token do webhook e grave no `.env` sem exibi-lo na tela:

```bash
echo "ASAAS_WEBHOOK_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
```

```bash
docker compose up --build -d
```

```bash
docker compose exec web python manage.py createsuperuser --username equipe --email ""
```

### 2. Token de acesso, consulta e conta de recebimento

```bash
API=http://localhost:8000/api/v1
ACCESS=$(curl -s -X POST $API/auth/token/ -H "Content-Type: application/json" \
  -d '{"username": "equipe", "password": "<senha da conta>"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['access'])")
AUTH="Authorization: Bearer $ACCESS"
AMANHA=$(date -d tomorrow +%F)
PROF=$(curl -s -X POST $API/profissionais/ -H "$AUTH" -H "Content-Type: application/json" -d '{
    "nome_social": "Ana Souza", "profissao": "psicologia",
    "registro_profissional": "CRP 06/88888", "logradouro": "Rua Augusta", "numero": "1500",
    "bairro": "Centro", "cidade": "Santos", "uf": "SP", "cep": "11010000",
    "email": "ana.cobranca@exemplo.org"}' | python -c "import json,sys; print(json.load(sys.stdin)['id'])")
CONSULTA=$(curl -s -X POST $API/consultas/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"profissional\": \"$PROF\", \"inicio\": \"${AMANHA}T10:00:00-03:00\",
       \"nome_social_pessoa_atendida\": \"Bruno Lima\"}" \
  | python -c "import json,sys; print(json.load(sys.stdin)['id'])")
```

Sem conta de recebimento, a cobrança é recusada com **409**:

```bash
curl -s -X POST $API/cobrancas/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"consulta\": \"$CONSULTA\", \"valor\": \"150.00\", \"cpf_cnpj_pagador\": \"529.982.247-25\"}"
```

Cadastre a conta, com uma carteira fictícia no formato UUID → **201**:

```bash
curl -s -X POST $API/contas-recebimento/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"profissional\": \"$PROF\", \"carteira\": \"7bafd95a-e783-4a62-9be1-23999af742c6\"}"
```

O mesmo `POST` de novo → **409** (uma conta por pessoa profissional); `DELETE` numa conta → **405**.

### 3. Pedir a cobrança

O CPF `529.982.247-25` é um número de teste com dígitos válidos, não de uma pessoa.

```bash
COBRANCA=$(curl -s -X POST $API/cobrancas/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"consulta\": \"$CONSULTA\", \"valor\": \"99.99\", \"cpf_cnpj_pagador\": \"529.982.247-25\"}")
echo "$COBRANCA"
ASAAS_ID=$(echo "$COBRANCA" | python -c "import json,sys; print(json.load(sys.stdin)['asaas_id'])")
COB_ID=$(echo "$COBRANCA" | python -c "import json,sys; print(json.load(sys.stdin)['id'])")
```

Esperado: **201**, `situacao: "pendente"`, `forma_pagamento: "pix"`, `valor_profissional: "79.99"`,
`valor_lacrei: "20.00"`, `link_pagamento` do mock e **nenhum** CPF na resposta. O mesmo pedido de
novo → **409** (a consulta já tem cobrança ativa). CPF `111.111.111-11`, valor `9.99` ou
`5000.01` e forma `cartao` → **400**.

### 4. Avisar o pagamento pelo webhook

O comando lê o token do `.env` para uma variável, sem exibi-lo:

```bash
WEBHOOK_TOKEN=$(grep '^ASAAS_WEBHOOK_TOKEN=' .env | cut -d= -f2-)
EVENTO="{\"id\": \"evt_quickstart_1\", \"event\": \"PAYMENT_RECEIVED\",
  \"payment\": {\"id\": \"$ASAAS_ID\", \"clientPaymentDate\": \"$(date +%F)\"}}"
curl -s -o /dev/null -w "%{http_code}\n" -X POST $API/webhooks/asaas/ \
  -H "Content-Type: application/json" -H "asaas-access-token: $WEBHOOK_TOKEN" -d "$EVENTO"
curl -s $API/cobrancas/$COB_ID/ -H "$AUTH"
```

Esperado: `200`, e a cobrança passa a `paga` com `data_pagamento` de hoje. O mesmo evento 5 vezes
continua dando `200` e uma única mudança. Sem o cabeçalho, com token errado ou só com o
`Authorization` → **401**, e nada muda.

### 5. Listar e cancelar

```bash
curl -s "$API/cobrancas/?situacao=paga" -H "$AUTH"
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE $API/cobrancas/$COB_ID/ -H "$AUTH"
```

Esperado: a lista traz a cobrança paga, e o `DELETE` dela responde **409** (cobrança paga só se
estorna no painel da Asaas). Uma cobrança `pendente` ou `vencida` é cancelada com o mesmo `DELETE`
→ **204**, e a busca passa a mostrar `situacao: "cancelada"`.

Ao terminar, `docker compose down` para o serviço e mantém o banco (nunca use `-v`, que apaga os
dados).

## O que fica no log

Pelo logger `api.pagamentos`, em JSON: identificadores (cobrança, consulta, `asaas_id`, id do
evento), tipo do evento, situação, operação, status HTTP e resultado. **Nunca** CPF/CNPJ, nome,
link de pagamento, chave, token, corpo, endereço ou mensagem da Asaas. Para conferir:
`docker compose logs web | grep -c 52998224725` deve dar `0`.

## Webhook: o que a Asaas espera

- A Asaas manda o token cadastrado no painel no cabeçalho `asaas-access-token`; a API compara com
  `ASAAS_WEBHOOK_TOKEN` em tempo constante. O webhook não usa o token de acesso da API e não
  conta nos limites de requisição.
- Só **HTTP 200** conta como entrega. Qualquer outra resposta (401 por token diferente, 400,
  serviço fora do ar, tempo esgotado) conta como falha, e a Asaas tenta de novo mais tarde.
- **Fila interrompida**: depois de **15 falhas seguidas**, a Asaas para de enviar os eventos
  daquela configuração. Eles continuam guardados por **14 dias** e só voltam a ser enviados
  quando a fila é reativada. Para reativar: corrija a causa (token igual nos dois lados, serviço
  no ar, `curl` do passo 4 devolvendo `200`) e reative a fila na tela de webhooks do painel da
  Asaas. Evento com mais de 14 dias se perde: confira a cobrança no painel e, se preciso, mande o
  evento à mão com o `curl` do passo 4.
- Mesmo evento repetido, fora de ordem, de outro tipo ou de cobrança desconhecida → `200` sem
  mudança, para a fila não parar por isso.
- **Pagamento de cobrança vencida que já foi substituída** (E-030): a consulta ganhou uma cobrança
  nova depois que a anterior venceu, e a pessoa pagou o link antigo. A API responde `200`, não
  muda nenhuma das duas e registra um aviso `evento_webhook ... resultado=conflito` em
  `api.pagamentos`, com o id da cobrança antiga. A pessoa pagou duas vezes se pagar também a
  nova: procure o aviso nos logs, estorne o pagamento repetido no painel da Asaas e cancele a
  cobrança que sobrou pelo `DELETE /api/v1/cobrancas/<id>/`. Configure no painel só os eventos de
  cobrança (`PAYMENT_*`).

## Cancelar a consulta e a cobrança

São rotas separadas (ADR 0039): o `DELETE /api/v1/consultas/<id>/` da spec 004 **não** cancela a
cobrança, e o `DELETE /api/v1/cobrancas/<id>/` não cancela a consulta. Ao cancelar uma consulta
com cobrança `pendente` ou `vencida`, cancele as duas, a cobrança primeiro:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE $API/cobrancas/$COB_ID/ -H "$AUTH"
```

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE $API/consultas/$CONSULTA/ -H "$AUTH"
```

**Risco aceito**: se ninguém cancelar a cobrança, a pessoa ainda pode pagá-la depois de a consulta
ser cancelada. O pagamento é registrado (`paga`), e a devolução do dinheiro é feita **à mão, no
painel da Asaas**: a API não faz estorno. Juntar os dois cancelamentos é a melhoria M-034.

**Remarcar uma consulta cobrada**: a cobrança guarda a carteira e o vencimento do momento em que
foi criada, e a remarcação da spec 004 não a atualiza (ADR 0035). Antes de trocar a pessoa
profissional ou a data de uma consulta com cobrança `pendente`, cancele a cobrança e, depois de
remarcar, peça outra. Recusar a remarcação nesse caso é a melhoria M-041.

## Sandbox da Asaas (pessoa responsável)

Exige login no sandbox, e o aviso de pagamento só chega a um endereço público. Por isso o roteiro
tem duas partes: criar a cobrança no computador local (passos 1 a 6) e fechar o ciclo pelo
serviço no Render (passos 7 a 11), que só roda o código da spec 006 depois do merge na `main`.
**Um passo por vez**, cada comando numa linha só, no Git Bash. Os nomes de telas do painel vêm da
documentação pública da Asaas e podem mudar: se a tela tiver outro nome, siga pelo assunto e
corrija este guia.

**Passo 1 — conta no sandbox.** Crie (ou entre em) uma conta em <https://sandbox.asaas.com>. É a
conta da Lacrei Saúde no teste: as cobranças são criadas nela.

**Passo 2 — habilitar a divisão.** No painel, em **Integrações**, habilite a divisão de pagamentos
(split). Sem isso, a Asaas recusa a cobrança (`invalid_action`) e a API responde 502.

**Passo 3 — carteira de destino.** A divisão precisa de uma **segunda** conta no sandbox, a da
pessoa profissional (a carteira da própria conta não pode ir na divisão). Crie outra conta no
sandbox, com outro e-mail, gere uma chave da API **nela** e veja o `walletId` dela com o comando
abaixo, que pede a chave sem exibi-la (cole e tecle Enter) e mostra só a resposta:

```bash
read -rsp "Chave da segunda conta: " K && curl -s https://api-sandbox.asaas.com/v3/wallets -H "access_token: $K"; unset K
```

O `walletId` é o `id` dentro de `data`, no formato UUID. Ele não é segredo.

**Passo 4 — chave da conta principal no `.env` local.** No painel da conta do passo 1, gere a
chave da API. O comando abaixo pede a chave sem exibi-la e grava a linha no `.env` entre aspas
simples (se já houver uma linha da chave sem `#` no `.env`, apague-a antes no editor):

```bash
read -rsp "Chave do sandbox: " K && printf "%s='%s'\n" ASAAS_API_KEY "$K" >> .env; unset K
```

**Passo 5 — ligar o sandbox no local.** Troque o ambiente e suba de novo o serviço (se o `.env`
já tiver uma linha `ASAAS_AMBIENTE=` sem `#`, apague-a antes: fora do contêiner vale a primeira
linha de cada variável, e no `docker compose`, a última):

```bash
printf "%s\n" "ASAAS_AMBIENTE=sandbox" >> .env && docker compose up -d web
```

**Passo 6 — cobrança no sandbox.** Repita os passos 2 e 3 do ciclo com o mock, com o `walletId`
do passo 3 no lugar da carteira fictícia. Esperado: **201**, `asaas_id` começando por `pay_` (sem
`mock`) e, no painel do sandbox, a cobrança com a divisão de valor fixo para a segunda conta.
Confira também a faixa: `"valor": "10.00"` e `"valor": "5000.00"` com `"forma_pagamento":
"boleto"` (cada um numa consulta nova) devem dar 201; se a Asaas recusar, a API responde 502 e a
faixa precisa mudar (registrar como erro em `docs/DECISOES_E_ERROS.md`).

**Passo 7 — variáveis no Render** (depois do merge da spec 006). No painel do Render, em
**Environment** do serviço, defina `ASAAS_AMBIENTE` = `sandbox`, `ASAAS_API_KEY` = a chave do
passo 4 (sem aspas) e `ASAAS_WEBHOOK_TOKEN` = o token do `.env`. Para copiar o token sem
exibi-lo, este comando o põe na área de transferência do Windows:

```bash
grep '^ASAAS_WEBHOOK_TOKEN=' .env | cut -d= -f2- | tr -d '\n' | clip
```

Salve com deploy, como na seção "Variáveis do serviço no Render" do README.

**Passo 8 — webhook no painel do sandbox.** Na tela de webhooks do painel, crie um webhook de
cobranças com a URL `https://lacrei-consultas-api.onrender.com/api/v1/webhooks/asaas/`, o mesmo
token do passo 7 (copiado com o comando `clip` acima), envio **Sequencial** (preserva a ordem dos
eventos) e a fila ativa.

**Passo 9 — cobrança pelo Render.** Repita os passos 2 e 3 do ciclo com o mock contra
`API=https://lacrei-consultas-api.onrender.com/api/v1`, com uma conta da API de produção (README,
"Primeira conta da API em produção") e o `walletId` do passo 3. Antes, chame o health uma vez: o
serviço gratuito dorme depois de 15 min parado e leva cerca de 49 s para acordar.

**Passo 10 — simular o pagamento.** No painel do sandbox, abra a cobrança e confirme o pagamento
(no sandbox não há dinheiro real). Em seguida:

```bash
curl -s $API/cobrancas/$COB_ID/ -H "$AUTH"
```

Esperado: `situacao: "paga"`. Se continuar `pendente`, veja na tela de webhooks do painel se o
envio falhou e por quê (401 = token diferente nos dois lados).

**Passo 11 — voltar ao mock.** No `.env` local, apague as linhas `ASAAS_AMBIENTE=sandbox` e
`ASAAS_API_KEY='...'` no editor e rode `docker compose up -d web`. No Render, troque
`ASAAS_AMBIENTE` para `mock` e apague `ASAAS_API_KEY`, se o sandbox não for mais usado.
