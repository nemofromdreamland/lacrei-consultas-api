# Contrato: rotas de contas de recebimento

Base: `/api/v1/contas-recebimento/`. Todas as rotas exigem `Authorization: Bearer <token de
acesso>` (spec 002). Erros no envelope da spec 001 (ver [erros.md](erros.md)). Limite de conta
autenticada da 002.

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/contas-recebimento/` | 200 lista paginada | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/contas-recebimento/` | 201 conta | 400, 401, 409, 415, 429 |
| `GET` | `/api/v1/contas-recebimento/<id>/` | 200 conta | 401, 404, 429 |
| `PUT` | `/api/v1/contas-recebimento/<id>/` | 200 conta | 400, 401, 404, 415, 429 |
| `PATCH` | `/api/v1/contas-recebimento/<id>/` | 200 conta | 400, 401, 404, 415, 429 |

`DELETE` responde 405 (`method_not_allowed`): a conta não é apagada nesta spec (FR-034).

## Representação

```json
{
  "id": "1d2e3f4a-5b6c-4d7e-8f90-a1b2c3d4e5f6",
  "profissional": "6f1c0e0a-2b7d-4c55-9a51-0d3b8f6c2e11",
  "carteira": "7bafd95a-e783-4a62-9be1-23999af742c6",
  "criado_em": "2026-12-11T15:00:00.123456-03:00",
  "atualizado_em": "2026-12-11T15:00:00.123456-03:00"
}
```

## Corpo

| Campo | `POST` | `PUT` | `PATCH` | Validação |
| --- | --- | --- | --- | --- |
| `profissional` | obrigatório | opcional, igual ao atual | opcional, igual ao atual | UUID de cadastro ativo (`POST`); na alteração, diferente do atual → 400 |
| `carteira` | obrigatório | obrigatório | opcional | UUID (formato do `walletId` da Asaas). A API não confere na Asaas se existe |

- Mensagens (400): `profissional` inexistente ou inativo → `Pessoa profissional não encontrada ou
  inativa.` (mesma da 004); `profissional` alterado → `A pessoa profissional de uma conta de
  recebimento não pode ser trocada.`; `carteira` fora do formato → `Informe a carteira da Asaas
  (walletId) no formato UUID.`
- 409: pessoa profissional que já tem conta → `{"profissional": ["Esta pessoa profissional já
  tem conta de recebimento. Altere a existente."]}`.
- Trocar a carteira vale para cobranças novas; cobranças existentes mantêm a carteira gravada.
- A conta de uma pessoa profissional que ficou inativa continua visível e alterável.

## Lista

Paginação da 003, ordem por `criado_em` e `id`. Filtro `profissional` (UUID; vazio ignorado,
repetido ou inválido → 400).
