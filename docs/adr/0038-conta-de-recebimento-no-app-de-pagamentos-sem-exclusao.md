# ADR 0038 — Conta de recebimento no app de pagamentos, sem exclusão

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
A divisão da cobrança precisa da carteira (`walletId`) da pessoa profissional na Asaas (ADR
0034). O cadastro de profissionais é da spec 003, e a spec 006 não pode mudar rotas, regras ou
respostas das specs 001 a 004 (SC-009). Cada cobrança guarda a carteira usada, então apagar a
conta não apagaria o histórico, mas deixaria a pessoa profissional sem conta sem rastro de quem a
tirou. Base: research R11 e o clarify da spec (FR-033 a FR-035).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Campo `carteira` em `Profissional` | Uma rota a menos | Muda o modelo e as respostas da 003 (recusado no clarify) |
| Conta com `DELETE` | CRUD completo | Some a configuração de quem já cobrou; nada na spec pede |
| Conferir a carteira na Asaas no cadastro | Erro aparece cedo | Chamada externa a mais, sem rota documentada para conferir carteira de terceiros |
| **Modelo `ContaRecebimento` no app de pagamentos, `OneToOne` com `Profissional`, sem `DELETE`** | 003 intacta; uma conta por pessoa; histórico preservado | Carteira não conferida; conta de pessoa inativa fica |

## Decisão
`ContaRecebimento` (`apps/pagamentos/models.py`) liga uma pessoa profissional (`OneToOne`,
`PROTECT`) a uma `carteira` UUID. Rotas `/api/v1/contas-recebimento/` com JWT: lista (filtro
`profissional`), criação, busca e alteração (`PUT`/`PATCH`, só a carteira muda; trocar a pessoa
profissional → 400). `DELETE` responde 405. Segunda conta para a mesma pessoa → 409. Pedir
cobrança sem conta → 409 (FR-035). A cobrança grava a carteira e o percentual usados, então
trocar a carteira só vale para cobranças novas. A carteira chega como texto UUID
(`UUIDEmTextoField`): um número no JSON é recusado, em vez de virar uma carteira inventada (E-029).

## Do que abrimos mão
- **A carteira não é conferida na Asaas no cadastro:** uma carteira errada ou da própria conta da
  Lacrei Saúde só aparece como 502 na primeira cobrança. Mitigação: a mensagem do 502 diz para
  tentar de novo, e o `docs/ASAAS.md` mostra como achar o `walletId` certo; conferir no cadastro
  é a M-033.
- **Conta de pessoa profissional inativa continua no banco:** a exclusão lógica da 003 não alcança
  a conta, que continua visível e alterável. Mitigação: a carteira não é dado pessoal sensível e a
  consulta da pessoa inativa não aceita cobrança nova; retenção entra com a M-012.
- **Sem como desfazer um cadastro errado:** só trocando a carteira. Mitigação: `PUT`/`PATCH`
  cobrem o caso real (carteira errada).

## Quando revisitar
Se a Asaas oferecer uma rota para conferir carteira de terceiros (M-033), se a Lacrei Saúde
passar a criar subcontas pela API, ou se uma pessoa profissional precisar de mais de uma carteira.
