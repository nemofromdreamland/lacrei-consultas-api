# ADR 0039 — Cobrança e consulta canceladas por rotas separadas

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
A spec 004 cancela a consulta com `DELETE /api/v1/consultas/<id>/` (204, cancelamento lógico, ADR
0022), e a spec 006 não pode mudar as respostas nem o efeito das rotas das specs 001 a 004
(FR-021, SC-009). Cancelar a cobrança exige chamar a Asaas, que pode falhar ou demorar até 10 s
(ADR 0033). No clarify, ficou decidido que a 004 não muda e que a cobrança tem a própria rota de
cancelamento (FR-036). Base: research R6 e o clarify 3 da spec.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `DELETE` da consulta cancela também a cobrança | Um passo só para quem usa a API | Muda a 004; o cancelamento da consulta passaria a depender da Asaas e poderia responder 502 |
| `POST /cobrancas/<id>/cancelamento/` | Mais explícito | Foge do padrão da 004 para a mesma ideia |
| **`DELETE /api/v1/cobrancas/<id>/` separado, consulta e cobrança independentes** | 004 intacta; falha da Asaas não impede cancelar a consulta | Duas chamadas; cobrança pode ficar aberta |

## Decisão
`DELETE /api/v1/cobrancas/<id>/` trava a cobrança; `pendente` ou `vencida` → remove na Asaas e,
com a confirmação (ou 404 dela, já removida no painel), passa a `cancelada` e responde 204;
`paga`, `cancelada` ou `estornada` → 409 sem chamar a Asaas; falha da Asaas → 502 e nada muda. A
rota não toca a consulta, e o `DELETE` da consulta não toca a cobrança. Consulta cancelada não
aceita cobrança nova (409). Não existe estorno pela API: cobrança paga só se estorna no painel da
Asaas, e o `PAYMENT_REFUNDED` do webhook a leva a `estornada`.

## Do que abrimos mão
- **Risco aceito: a pessoa pode pagar a cobrança de uma consulta já cancelada**, se ninguém
  cancelar a cobrança. O pagamento é registrado (`paga`) e o estorno é **manual, no painel da
  Asaas**. Mitigação: o `docs/ASAAS.md` e o README orientam cancelar as duas, a cobrança primeiro;
  a lista `GET /cobrancas/?consulta=<id>` mostra o que ficou aberto; juntar os dois cancelamentos
  é a M-034.
- **Duas chamadas para quem cancela uma consulta cobrada:** e a ordem importa (a cobrança paga não
  pode ser cancelada, só estornada). Mitigação: o 409 diz o que fazer em cada caso.
- **Sem estorno pela API:** devolver dinheiro exige alguém com acesso ao painel. Mitigação:
  volume baixo nesta fase; estorno pela API está fora do escopo da spec.

## Quando revisitar
Quando houver uma rota de estorno, quando o volume de consultas canceladas com cobrança aberta
justificar o cancelamento conjunto (M-034), ou se a spec 004 for revista por outro motivo.
