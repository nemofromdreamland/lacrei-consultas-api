# ADR 0024 — Janela do início conferida só quando o início muda

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 004-consultas (revisão do PR #5, M-018)

## Contexto
O ADR 0022 fixou a janela do início (de 1 minuto a 365 dias à frente) e mandou conferi-la na
remarcação "só quando `inicio` é enviado", para que corrigir o nome de uma consulta a 30 s do
início não falhasse. Mas o `PUT` sempre envia `inicio` (o campo é obrigatório nele), então a
mesma correção feita por `PUT`, reenviando o horário atual, respondia 400 "O início da consulta
precisa estar no futuro.", enquanto o `PATCH` só com o nome respondia 200. A revisão do PR #5
registrou isso como M-018.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Manter: conferir quando `inicio` é enviado | Nenhuma mudança | `PUT` e `PATCH` com a mesma intenção dão respostas diferentes |
| Documentar que, perto do início, só o `PATCH` corrige | Nenhuma mudança de código | Regra escondida; cliente que só usa `PUT` não corrige |
| **Conferir quando `inicio` é enviado e é diferente do gravado** | `PUT` e `PATCH` iguais; o objetivo do ADR 0022 vale para os dois | Um `PUT` com o horário atual de uma consulta a 30 s passa sem conferir a janela |

## Decisão
`remarcar_consulta` (`apps/consultas/services.py`) chama `validar_inicio` só quando
`"inicio" in dados and dados["inicio"] != consulta.inicio`. O resto do ADR 0022 continua: a
consulta só é alterável antes do início (409 depois), e um início novo precisa estar de 1 minuto
a 365 dias à frente.

## Do que abrimos mão
- **Consulta a menos de 1 minuto do início continua no horário com um `PUT`:** é o horário que
  ela já tinha; nada novo entra fora da janela. Mitigação: começou, qualquer alteração dá 409.
- **A comparação é por instante, não por texto:** `10:00-03:00` e `13:00Z` são o mesmo início e
  não conferem a janela. Mitigação: é o comportamento certo; o teste usa o valor gravado.

## Quando revisitar
Se a janela passar a ter regra que dependa de outros campos (por exemplo, antecedência mínima
por duração ou por pessoa profissional): aí uma mudança só de duração também precisaria
conferir a janela.
