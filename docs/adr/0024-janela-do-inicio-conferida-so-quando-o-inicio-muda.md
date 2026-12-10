# ADR 0024 — Janela do início conferida só quando o início ou a pessoa profissional muda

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
| Conferir só quando `inicio` é enviado e é diferente do gravado | `PUT` e `PATCH` iguais | Trocar de pessoa profissional a 30 s do início passaria (E-019) |
| **Conferir quando o início ou a pessoa profissional muda** | `PUT` e `PATCH` iguais; nenhuma agenda ganha horário novo fora da janela | Um `PUT` com o horário e a pessoa profissional atuais de uma consulta a 30 s passa sem conferir a janela |

## Decisão
`remarcar_consulta` (`apps/consultas/services.py`) chama `validar_inicio` com o início final
quando ele é diferente do gravado ou quando a pessoa profissional muda: para a pessoa
profissional de destino, a consulta é um horário novo (E-019, achado da segunda revisão). Mudar
só o nome ou a duração não confere a janela. O resto do ADR 0022 continua: a
consulta só é alterável antes do início (409 depois), e um início novo precisa estar de 1 minuto
a 365 dias à frente.

## Do que abrimos mão
- **Consulta a menos de 1 minuto do início pode mudar de nome ou de duração:** o horário e a
  pessoa profissional são os que ela já tinha; nenhuma agenda ganha horário novo fora da janela.
  Mitigação: começou, qualquer alteração dá 409. Aumentar a duração ainda passa pela regra de
  sobreposição (409).
- **A comparação é por instante, não por texto:** `10:00-03:00` e `13:00Z` são o mesmo início e
  não conferem a janela. Mitigação: é o comportamento certo; o teste usa o valor gravado.

## Quando revisitar
Se a janela passar a ter regra que dependa de outros campos (por exemplo, antecedência mínima
por duração ou por pessoa profissional): aí uma mudança só de duração também precisaria
conferir a janela.
