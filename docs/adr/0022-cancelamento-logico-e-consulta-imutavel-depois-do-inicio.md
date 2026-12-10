# ADR 0022 — Cancelamento lógico e consulta imutável depois do início

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 004-consultas

## Contexto
Uma consulta cancelada ainda importa: é histórico da agenda e, na spec 006, base da cobrança. O
clarify decidiu que o cancelamento é lógico (a consulta fica guardada e visível) e que só consulta
agendada que ainda não começou pode ser alterada ou cancelada; também fixou a janela do início
entre 1 minuto e 365 dias à frente. Faltava escolher a rota do cancelamento e o status das
recusas, mantendo as 6 operações no mesmo formato da lista de profissionais (spec 003).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Exclusão física no `DELETE` | Simples | Perde o histórico e o vínculo com a cobrança; descartada no clarify |
| `POST /consultas/<id>/cancelar/` | Nome explícito | Rota extra só para mudar um campo |
| `PATCH` com `situacao` editável | Sem rota nova | Permitiria "descancelar" e misturaria remarcar e cancelar no mesmo pedido |
| 400 para consulta iniciada | Um código a menos | O dado enviado pode estar certo; o problema é o estado gravado |
| **`DELETE` muda `situacao` para `cancelada` (204); estado inválido → 409** | Operação "tirar da agenda" esperada numa API REST; motivo claro em `details` | `DELETE` que não apaga pode surpreender |

## Decisão
`DELETE /api/v1/consultas/<id>/` chama `cancelar_consulta` (`apps/consultas/services.py`), que
trava a linha da consulta e grava `situacao = cancelada` com
`update_fields=["situacao", "atualizado_em"]`; responde 204. A consulta continua na busca (200) e
na lista (`?situacao=cancelada`), e deixa de ocupar a agenda e de impedir a exclusão da pessoa
profissional. `_verificar_alteravel` recusa `PUT`, `PATCH` e `DELETE` com 409 `conflict` quando a
consulta está cancelada ou quando `inicio <= agora`, com o motivo em
`details.non_field_errors`. `validar_inicio` exige `agora + 1 min <= inicio <= agora + 365 dias`
(400), conferido ao agendar e, na remarcação, só quando `inicio` é enviado (refinado pelo
ADR 0024: quando o início ou a pessoa profissional muda). Não existe situação
"realizada": consulta agendada cujo fim passou aconteceu.

## Do que abrimos mão
- **Erro em consulta passada não tem correção pela API:** um nome digitado errado numa consulta
  que já começou fica como está. Mitigação: a correção é feita antes do início; depois, só pelo
  banco, com registro.
- **`DELETE` que não apaga pode surpreender** quem espera 404 em seguida. Mitigação: o contrato e
  o README dizem que a busca continua respondendo 200 com `situacao: "cancelada"`.
- **Sem desfazer cancelamento:** cancelou por engano, agenda-se outra consulta, com outro `id`.
  Mitigação: o horário fica livre na hora; reativar exigiria rever sobreposição e cobrança (006).
- **Sem falta (no-show) nem "realizada":** a API não distingue consulta que aconteceu de consulta
  em que a pessoa não veio. Mitigação: fora do escopo da spec; entra se a cobrança precisar.

## Quando revisitar
Se a spec 006 precisar distinguir consulta realizada, falta ou cancelamento com cobrança, ou se a
equipe pedir correção de consultas passadas: aí entram situações novas e uma rota de ajuste
auditada.
