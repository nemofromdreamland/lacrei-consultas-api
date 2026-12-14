# Data model: Cobrança de consultas com divisão de valores

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md) · **Pesquisa**: [research.md](research.md)

App nova `apps/pagamentos/`, duas tabelas, uma migration (`0001_initial`). Nenhuma migration nova
em `profissionais` ou `consultas`. Nenhuma tabela guarda CPF, CNPJ, chave, token, corpo de evento
ou dado de cartão.

## ContaRecebimento

A carteira da Asaas de uma pessoa profissional (FR-033, FR-034; [R11](research.md#r11-conta-de-recebimento-adr)).

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | UUID4, PK | gerado |
| `profissional` | `OneToOneField(Profissional, on_delete=PROTECT, related_name="conta_recebimento")` | única por pessoa profissional; ativa no cadastro; não muda depois de criada |
| `carteira` | `UUIDField` | `walletId` da Asaas (formato UUID, como o exemplo da documentação) |
| `criado_em` | `DateTimeField(auto_now_add)` | |
| `atualizado_em` | `DateTimeField(auto_now)` | |

- Sem exclusão pela API (405). Unicidade garantida pelo `OneToOne` no banco; o serviço confere
  antes para responder 409 com motivo, e trata o `IntegrityError` da corrida como o mesmo 409.
- `__str__` devolve só o `id`.

## Cobranca

O pedido de pagamento de uma consulta (FR-006).

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | UUID4, PK | gerado |
| `consulta` | `ForeignKey(Consulta, on_delete=PROTECT, related_name="cobrancas")` | consulta `agendada` que não começou, na criação (FR-003) |
| `referencia` | `CharField(max_length=64, unique=True)` | `"<id da consulta>.<n>"`, enviada como `externalReference` ([R7](research.md#r7-uma-cobrança-ativa-por-consulta-corrida-e-tempo-esgotado-adr)) |
| `valor` | `DecimalField(max_digits=8, decimal_places=2)` | R$ 10,00 a R$ 5.000,00 ([R8](research.md#r8-faixa-de-valor-e-forma-de-pagamento)) |
| `forma_pagamento` | `CharField(max_length=10, choices)` | `pix` ou `boleto` |
| `percentual_profissional` | `PositiveSmallIntegerField` | 1 a 99, copiado da configuração na criação |
| `valor_profissional` | `DecimalField(8, 2)` | `floor(valor × percentual / 100)` ao centavo |
| `valor_lacrei` | `DecimalField(8, 2)` | `valor − valor_profissional` (bruto, antes da taxa da Asaas) |
| `carteira_profissional` | `UUIDField` | copiada da conta de recebimento na criação |
| `situacao` | `CharField(max_length=10, choices)` | `pendente` (inicial), `paga`, `vencida`, `cancelada`, `estornada` |
| `vencimento` | `DateField` | `min(hoje + 3, data do início da consulta)` em `America/Sao_Paulo` ([R12](research.md#r12-vencimento)) |
| `link_pagamento` | `URLField(max_length=500)` | `invoiceUrl` da Asaas; nunca em log |
| `asaas_id` | `CharField(max_length=64, unique=True)` | `id` da cobrança na Asaas (`pay_...`) |
| `asaas_cliente_id` | `CharField(max_length=64)` | `id` do cliente na Asaas (`cus_...`); nenhum outro dado da pessoa pagadora |
| `data_pagamento` | `DateField(null=True)` | gravada só na transição para `paga` |
| `criado_em` | `DateTimeField(auto_now_add)` | |
| `atualizado_em` | `DateTimeField(auto_now)` | |

### Restrições no banco

| Nome | Regra |
| --- | --- |
| `cobranca_uma_ativa_por_consulta` | `UniqueConstraint(fields=["consulta"], condition=Q(situacao__in=["pendente", "paga"]))` (FR-002, segunda garantia da trava) |
| `cobranca_partes_somam_valor` | `CheckConstraint(valor_profissional + valor_lacrei = valor)` (FR-011, SC-005) |
| `cobranca_percentual_entre_1_e_99` | `CheckConstraint(1 <= percentual_profissional <= 99)` |
| `cobranca_valor_positivo` | `CheckConstraint(valor > 0, valor_profissional >= 0, valor_lacrei >= 0)` |

Índices: `consulta` (da chave estrangeira), `(situacao, criado_em)` para o filtro da lista;
`referencia` e `asaas_id` já têm índice pela unicidade. Sem `Meta.ordering` (a ordem é da lista:
`-criado_em`, depois `id`).

### Ciclo de vida (FR-016, FR-036)

```text
            webhook: RECEIVED/CONFIRMED
 pendente ──────────────────────────────▶ paga ──▶ estornada
   │  │                                    ▲        (webhook: REFUNDED)
   │  │ webhook: OVERDUE                   │
   │  └──────────────▶ vencida ────────────┘
   │                     │      webhook: RECEIVED/CONFIRMED
   │                     │
   │ rota DELETE         │ rota DELETE
   │ ou webhook DELETED  │ ou webhook DELETED
   ▼                     ▼
 cancelada ◀─────────────┘
```

| De \ Para | `paga` | `vencida` | `cancelada` | `estornada` |
| --- | --- | --- | --- | --- |
| `pendente` | webhook | webhook | rota ou webhook | — |
| `vencida` | webhook | — | rota ou webhook | — |
| `paga` | — | — | — (rota: 409) | webhook |
| `cancelada` | — | — | — (rota: 409) | — |
| `estornada` | — | — | — (rota: 409) | — |

"—" no webhook = ignorado com 200, sem mudança. Estados finais: `cancelada`, `estornada`.
Ativas (FR-002): `pendente`, `paga`. Uma consulta aceita cobrança nova só se todas as anteriores
estão `vencida`, `cancelada` ou `estornada`.

## Valores fora do banco

- **Configuração** (`settings`): `ASAAS_AMBIENTE`, `ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN`,
  `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` ([R4](research.md#r4-configuração-e-variáveis-novas-adr)).
- **Constantes** (`apps/pagamentos/constants.py` ou no topo de `services.py`): `VALOR_MINIMO =
  Decimal("10.00")`, `VALOR_MAXIMO = Decimal("5000.00")`, `DIAS_ATE_VENCIMENTO = 3`,
  `PRAZO_ASAAS_SEGUNDOS = 10`, `ASAAS_URL_SANDBOX = "https://api-sandbox.asaas.com/v3"`.
- **Tipos da porta** (`gateway/porta.py`, dataclasses congeladas): `PedidoCobranca` (cliente,
  forma, valor, vencimento, referência, carteira, valor da parte da pessoa profissional),
  `CobrancaRemota` (`id`, `link`); a situação na Asaas e a marca de removida não entram na porta, porque o serviço não as lê (a busca da órfã já descarta as removidas; T047).

## Serviços (`apps/pagamentos/services.py`)

Funções com type hints e `agora` injetável:

- `calcular_divisao(valor, percentual) → (valor_profissional, valor_lacrei)`: pura, em centavos.
- `calcular_vencimento(inicio_consulta, agora) → date`: pura.
- `criar_cobranca(dados, agora=None, gateway=None) → Cobranca`: trava a consulta, confere estado
  (409), conta de recebimento (409), cobrança ativa (409), calcula divisão, vencimento e
  referência, chama a porta na ordem de [R7](research.md#r7-uma-cobrança-ativa-por-consulta-corrida-e-tempo-esgotado-adr)
  e só então grava. Erro da porta → `GatewayError` (502), nada gravado.
- `cancelar_cobranca(cobranca_id, gateway=None) → None`: trava a cobrança, confere estado (409),
  chama a porta, grava `cancelada`.
- `aplicar_evento(evento, agora=None) → str`: acha a cobrança (por `asaas_id`, senão por
  `referencia`), trava, aplica a transição permitida; devolve `aplicado`, `ignorado` ou
  `desconhecida` (para o log).
- `cadastrar_conta(dados)`, `alterar_conta(conta_id, dados)`: pessoa profissional ativa (400),
  unicidade (409), `profissional` imutável (400).
