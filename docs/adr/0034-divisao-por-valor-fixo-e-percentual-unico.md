# ADR 0034 — Divisão por valor fixo calculado pela API, percentual único por configuração

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
Cada cobrança divide o valor entre a pessoa profissional e a Lacrei Saúde (FR-010 a FR-012). A
Asaas aceita a divisão como valor fixo (`fixedValue`) ou percentual (`percentualValue`), mas
aplica o percentual sobre o valor líquido, depois da taxa dela, e não documenta o arredondamento
(research R1.4). A resposta da API precisa mostrar as duas partes, e elas precisam somar o valor
(SC-005). No clarify, ficou decidido um percentual único por configuração, não por pessoa
profissional. Base: research R5 e R8.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `percentualValue` da Asaas | Nada a calcular | Parte real menor que a mostrada, dependente da taxa de cada conta; arredondamento desconhecido |
| Calcular o valor líquido na API | Divisão "justa" depois da taxa | Exige saber a taxa de cada conta e forma de pagamento, que a API não tem |
| Percentual por pessoa profissional | Flexível | Campo novo e regra comercial que a spec não pede (clarify) |
| **Valor fixo em centavos, calculado pela API, com percentual único em `PAGAMENTOS_PERCENTUAL_PROFISSIONAL`** | O que a API mostra é o que a Asaas repassa; soma exata | Taxa sai só da parte da Lacrei Saúde |

## Decisão
`calcular_divisao` (`apps/pagamentos/services.py`) trabalha em centavos inteiros: parte da pessoa
profissional = `floor(valor × percentual / 100)`, parte da Lacrei Saúde = valor − essa parte (a
fração de centavo fica com a Lacrei Saúde; R$ 99,99 a 80% → 79,99 e 20,00). A cobrança vai à Asaas
com `split: [{"walletId": <carteira>, "fixedValue": <parte>}]`; nada vai para a carteira da
própria Lacrei Saúde. O percentual vem de `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` (inteiro de 1 a 99,
padrão 80, valor de demonstração) e fica gravado em cada cobrança com as duas partes e a carteira.
O banco confere a soma (`cobranca_partes_somam_valor`) e a faixa (`cobranca_percentual_entre_1_e_99`).
Faixa do valor: R$ 10,00 a R$ 5.000,00, fixa em `constants.py`.

## Do que abrimos mão
- **Percentual por pessoa profissional:** todas recebem o mesmo percentual. Mitigação: o
  percentual usado fica gravado em cada cobrança, então um modelo por pessoa pode vir depois sem
  mudar o histórico.
- **A taxa da Asaas sai só da parte da Lacrei Saúde, e `valor_lacrei` mostrado é bruto:** o que a
  Lacrei Saúde recebe de fato é menor que o número da resposta. Mitigação: contrato, README e
  `docs/ASAAS.md` dizem isso com essas palavras.
- **Percentual alto com valor baixo pode ser recusado pela Asaas (502):** se a parte fixa passar
  do valor líquido, a Asaas recusa. Mitigação: com 80% e o mínimo de R$ 10,00, a folga é de
  R$ 2,00; a recusa vira 502 sem gravar nada.
- **Faixa de valor não confirmada:** R$ 10,00 e R$ 5.000,00 vieram da central de ajuda da Asaas,
  que recusou leitura automática. Mitigação: conferir no sandbox (`docs/ASAAS.md`, passo 6).

## Quando revisitar
Se a Lacrei Saúde definir percentuais por pessoa profissional ou por tipo de atendimento, se a
taxa precisar ser dividida entre as partes, ou se o sandbox recusar valores dentro da faixa.
