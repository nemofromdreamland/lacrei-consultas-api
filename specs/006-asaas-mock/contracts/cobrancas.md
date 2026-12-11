# Contrato: rotas de cobranças

Base: `/api/v1/cobrancas/`. Todas as rotas exigem `Authorization: Bearer <token de acesso>`
(spec 002). Corpo e respostas em JSON. Erros no envelope da spec 001 (ver [erros.md](erros.md)).
Limite de conta autenticada da 002 (`THROTTLE_RATE_USER`, padrão 1000/hora).

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/cobrancas/` | 200 lista paginada | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/cobrancas/` | 201 cobrança | 400, 401, 409, 415, 429, 502 |
| `GET` | `/api/v1/cobrancas/<id>/` | 200 cobrança | 401, 404, 429 |
| `DELETE` | `/api/v1/cobrancas/<id>/` | 204 sem corpo (cancela) | 401, 404, 409, 429, 502 |

`PUT` e `PATCH` respondem 405 (`method_not_allowed`): uma cobrança não é alterada pela API; para
mudar valor ou forma, cancele e peça outra. `<id>` que não é UUID ou inexistente → 404.
Cobrança cancelada **não** é 404: a busca responde 200 com `situacao: "cancelada"`.

## Representação da cobrança

```json
{
  "id": "3c9d1e2f-5a6b-4c7d-8e9f-0a1b2c3d4e5f",
  "consulta": "9b2e4c1a-7f3d-4e8b-a1c2-5d6e7f8a9b0c",
  "valor": "150.00",
  "forma_pagamento": "pix",
  "percentual_profissional": 80,
  "valor_profissional": "120.00",
  "valor_lacrei": "30.00",
  "carteira_profissional": "7bafd95a-e783-4a62-9be1-23999af742c6",
  "situacao": "pendente",
  "vencimento": "2026-12-14",
  "link_pagamento": "https://pagamento.mock.invalid/i/pay_mock_4f1a...",
  "asaas_id": "pay_mock_4f1a...",
  "data_pagamento": null,
  "criado_em": "2026-12-11T15:20:00.123456-03:00",
  "atualizado_em": "2026-12-11T15:20:00.123456-03:00"
}
```

- Valores em reais, como texto com duas casas (padrão do `DecimalField` do DRF).
- `valor_lacrei` é a parte **bruta** da Lacrei Saúde: a taxa da Asaas sai dela
  ([R5](../research.md#r5-divisão-por-valor-fixo-calculado-pela-api-adr)).
- Nunca aparecem: CPF/CNPJ da pessoa pagadora, `asaas_cliente_id`, `referencia`, chave ou token.
- Todos os campos são só de leitura, exceto os do corpo abaixo.

## Corpo do pedido (`POST`)

| Campo | Obrigatório | Validação |
| --- | --- | --- |
| `consulta` | sim | UUID de uma consulta existente |
| `valor` | sim | decimal, até 2 casas, de `10.00` a `5000.00` |
| `forma_pagamento` | não (padrão `pix`) | `pix` ou `boleto` |
| `cpf_cnpj_pagador` | sim | 11 dígitos (CPF) ou 14 (CNPJ), só dígitos ou com `.`, `-`, `/`; dígitos verificadores válidos; sequência repetida recusada. Só escrita: nunca volta na resposta |

- Campo desconhecido no corpo → 400 em `non_field_errors` ("Campo não permitido: <nome>."), como
  pede o cenário 5 da User Story 1.
- Ordem dos erros: 400 do formato (serializer, incluindo consulta inexistente) → 409 da consulta
  (cancelada ou já começou) → 409 sem conta de recebimento → 409 cobrança ativa → 502 da Asaas.
  Nada é enviado à Asaas antes de todas as conferências passarem.

### Mensagens de validação (400, `validation_error`)

| Campo | Situação | Mensagem |
| --- | --- | --- |
| `consulta` | inexistente | `Consulta não encontrada.` |
| `valor` | fora da faixa | `O valor deve ficar entre R$ 10,00 e R$ 5.000,00.` |
| `valor` | mais de 2 casas | mensagem padrão do DRF (`max_decimal_places`) |
| `forma_pagamento` | outro valor | `Forma de pagamento inválida. Use pix ou boleto.` |
| `cpf_cnpj_pagador` | tamanho, caractere, dígito ou sequência | `CPF ou CNPJ inválido.` (nunca repete o valor) |

## Lista (`GET /api/v1/cobrancas/`)

- Paginação da 003 (`PaginacaoPadrao`): `count`, `next`, `previous`, `results`; 20 por página,
  `page_size` até 100; página inexistente → 404.
- Ordem: `-criado_em`, depois `id`.
- Filtros (validados por serializer, só na lista; vazio ignorado; repetido → 400, regras de
  `apps/core/parametros.py`, ADR 0025):

  | Parâmetro | Formato | Inválido |
  | --- | --- | --- |
  | `consulta` | UUID | 400 `Informe um UUID válido.` |
  | `situacao` | `pendente`, `paga`, `vencida`, `cancelada`, `estornada` | 400 com a lista de valores |

## Cancelamento (`DELETE /api/v1/cobrancas/<id>/`)

- `pendente` ou `vencida`: cancela na Asaas (ou no mock); com a confirmação, `cancelada` e 204.
  Se a Asaas responde 404 (já removida no painel), também `cancelada` e 204.
- `paga`, `cancelada`, `estornada`: 409, nada enviado à Asaas.
- Falha, recusa ou tempo esgotado da Asaas: 502, a cobrança não muda.
- Não toca a consulta. O `DELETE` da consulta (004) também não toca a cobrança (FR-021).
