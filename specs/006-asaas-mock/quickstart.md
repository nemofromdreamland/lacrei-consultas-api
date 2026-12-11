# Quickstart: validar a cobrança com divisão ponta a ponta

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

Roteiro para conferir a spec 006 depois da implementação: o ciclo completo com o **mock** (padrão,
sem rede e sem conta na Asaas) e, opcionalmente, com o **sandbox**. Cada passo diz o resultado
esperado e o requisito que prova. Contratos em [contracts/](contracts/). O `docs/ASAAS.md`, escrito
na implementação, reaproveita estes passos (SC-001: ciclo em até 10 minutos).

## Pré-requisitos

- Serviço no ar: `cp .env.example .env && docker compose up --build` (o entrypoint aplica a
  migration de `pagamentos`). Sem nenhuma variável nova, a API usa o mock.
- Um token do webhook no `.env` local (32 a 255 caracteres, sem espaço). Gere e grave sem exibir:

  ```bash
  echo "ASAAS_WEBHOOK_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
  docker compose up -d web
  ```

- Uma conta da API (spec 002):
  `docker compose exec web python manage.py createsuperuser --username equipe --email ""`.
- `curl`, `python` e GNU `date` (Git Bash no Windows). Corpos sem acento, então `-d` funciona
  (E-013).

## 1. Testes, lint, schema

```bash
poetry run ruff check . && poetry run ruff format --check .
poetry run coverage run manage.py test --noinput && poetry run coverage report
poetry run python manage.py spectacular --validate --fail-on-warn --file schema.yml
```

Esperado: tudo verde, cobertura ≥ 85% (SC-002), schema sem aviso com as rotas novas (FR-029).

## 2. Token, consulta e conta de recebimento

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

Pedir cobrança antes da conta de recebimento → **409** com o motivo da conta (FR-035):

```bash
curl -s -X POST $API/cobrancas/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"consulta\": \"$CONSULTA\", \"valor\": \"150.00\", \"cpf_cnpj_pagador\": \"529.982.247-25\"}"
```

Cadastrar a conta (carteira fictícia no formato UUID) → **201** (User Story 5):

```bash
curl -s -X POST $API/contas-recebimento/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"profissional\": \"$PROF\", \"carteira\": \"7bafd95a-e783-4a62-9be1-23999af742c6\"}"
```

Repetir o mesmo `POST` → **409** (uma conta por pessoa profissional). `DELETE` numa conta → **405**.

## 3. Pedir a cobrança (User Story 1)

```bash
COBRANCA=$(curl -s -X POST $API/cobrancas/ -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"consulta\": \"$CONSULTA\", \"valor\": \"99.99\", \"cpf_cnpj_pagador\": \"529.982.247-25\"}")
echo "$COBRANCA"
ASAAS_ID=$(echo "$COBRANCA" | python -c "import json,sys; print(json.load(sys.stdin)['asaas_id'])")
COB_ID=$(echo "$COBRANCA" | python -c "import json,sys; print(json.load(sys.stdin)['id'])")
```

Esperado: **201**, `situacao: "pendente"`, `forma_pagamento: "pix"`, `percentual_profissional: 80`,
`valor_profissional: "79.99"`, `valor_lacrei: "20.00"` (somam `99.99`, SC-005), `vencimento` em
até 3 dias e não depois da consulta (FR-037), `link_pagamento` do mock, **sem** o CPF (FR-032).

Conferir também:

- O mesmo pedido de novo → **409** (cobrança ativa, FR-002).
- `cpf_cnpj_pagador` `"111.111.111-11"` → **400** `CPF ou CNPJ inválido.`, sem o valor na resposta.
- `valor` `"9.99"`, `"5000.01"` ou `"10.001"` → **400**; `forma_pagamento` `"cartao"` → **400**.
- Campo a mais (`"desconto": 1`) → **400**.
- Sem o `Authorization` → **401**.
- `docker compose logs web | grep -c 52998224725` → `0` (SC-010; nem com pontuação:
  `grep -c 529.982.247-25` → `0`).

## 4. Webhook (User Story 2)

```bash
WEBHOOK_TOKEN=$(grep '^ASAAS_WEBHOOK_TOKEN=' .env | cut -d= -f2-)
EVENTO="{\"id\": \"evt_quickstart_1\", \"event\": \"PAYMENT_RECEIVED\",
  \"payment\": {\"id\": \"$ASAAS_ID\", \"clientPaymentDate\": \"$(date +%F)\"}}"
curl -s -o /dev/null -w "%{http_code}\n" -X POST $API/webhooks/asaas/ \
  -H "Content-Type: application/json" -H "asaas-access-token: $WEBHOOK_TOKEN" -d "$EVENTO"
curl -s $API/cobrancas/$COB_ID/ -H "$AUTH"
```

Esperado: `200`; a cobrança passa a `paga` com `data_pagamento` de hoje.

- Mesmo evento 5 vezes → sempre `200`, cobrança igual (SC-004).
- Sem o cabeçalho, com token errado, com o token no corpo ou só com `-H "$AUTH"` → **401** e nada
  muda (SC-003).
- `PAYMENT_OVERDUE` para a cobrança paga → `200` e continua `paga` (fora de ordem, FR-016).
- `event` de outro tipo (`PAYMENT_CHECKOUT_VIEWED`) ou `payment.id` desconhecido → `200`, nada
  muda (FR-018).
- Corpo `{}` → **400**; corpo `nao-e-json` → **400** `parse_error`.
- 70 chamadas seguidas com o token correto → nenhuma **429** (FR-019).

## 5. Lista e cancelamento (User Story 3)

```bash
curl -s "$API/cobrancas/?situacao=paga" -H "$AUTH"
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE $API/cobrancas/$COB_ID/ -H "$AUTH"
```

Esperado: a lista traz a cobrança paga; o `DELETE` da paga → **409** (estorno é no painel).

Para o caminho feliz do cancelamento, crie outra consulta (mesmo passo 2, outro horário), peça a
cobrança e:

- `DELETE /cobrancas/<id>/` → **204**; a busca mostra `situacao: "cancelada"`; um segundo
  `DELETE` → **409**.
- Uma nova cobrança para a mesma consulta → **201** (a anterior não é mais ativa).
- `DELETE /consultas/<id>/` (004) → **204** como antes, e a cobrança daquela consulta mantém a
  situação que tinha (FR-021).

## 6. Configuração (User Story 4, FR-010, FR-014, FR-023)

Cada linha sobe o serviço uma vez com a variável trocada e espera a recusa com a mensagem que
nomeia a variável, sem repetir valor (`docker compose run --rm web python manage.py check`):

| Variável | Valor | Esperado |
| --- | --- | --- |
| `ASAAS_AMBIENTE` | `producao` | recusa: valores aceitos `mock`, `sandbox` |
| `ASAAS_AMBIENTE` | `sandbox` (sem `ASAAS_API_KEY`) | recusa: `ASAAS_API_KEY` ausente |
| `ASAAS_WEBHOOK_TOKEN` | `curto` | recusa: 32 a 255 caracteres |
| `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` | `100` | recusa: 1 a 99 |

## 7. Sandbox da Asaas (opcional, User Story 4, SC-008)

Exige login da pessoa responsável no sandbox (<https://sandbox.asaas.com>), com a divisão
habilitada e uma segunda conta (subconta) para ter um `walletId` de destino. O passo a passo, com
um comando por vez, fica no `docs/ASAAS.md`. Resumo:

1. No `.env` local: `ASAAS_AMBIENTE=sandbox` e `ASAAS_API_KEY='<chave do sandbox>'` (aspas
   simples por causa do `$`, [R4](research.md#r4-configuração-e-variáveis-novas-adr)), digitados
   pela pessoa responsável, nunca colados no chat.
2. Cadastrar a conta de recebimento com o `walletId` da subconta e pedir uma cobrança (passo 3):
   o painel do sandbox mostra a cobrança com a divisão de valor fixo.
3. O aviso do pagamento só chega a um endereço público: configurar o webhook do sandbox para
   `https://<serviço no Render>/api/v1/webhooks/asaas/`, com o mesmo token do Render, e repetir
   lá; simular o pagamento no painel e conferir `paga` na API.
4. Voltar o `.env` local para `ASAAS_AMBIENTE=mock`.
