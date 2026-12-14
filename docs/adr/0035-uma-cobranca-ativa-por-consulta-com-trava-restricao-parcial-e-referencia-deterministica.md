# ADR 0035 — Uma cobrança ativa por consulta: trava na consulta, restrição parcial única e referência determinística

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
Uma consulta pode ter no máximo uma cobrança `pendente` ou `paga` (FR-002), e a cobrança só é
gravada depois de a Asaas confirmar (FR-007). Dois pedidos simultâneos para a mesma consulta não
podem gerar duas cobranças na Asaas. Pior caso: a Asaas cria a cobrança, mas a resposta se perde
no tempo esgotado; nada é gravado, e a próxima tentativa não pode duplicar a cobrança lá (FR-009).
A spec 004 já serializa agendamentos com `select_for_update` na pessoa profissional (ADR 0021).
Base: research R7.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Gravar antes, em situação `processando` | Sem trava longa | Sexta situação, reconciliação de `processando` órfãs, contraria "gravada só depois da confirmação" |
| Só a restrição no banco | Simples | Duas cobranças criadas na Asaas antes de o banco recusar a segunda |
| Referência aleatória por tentativa | Nada a buscar | Cada tempo esgotado duplica a cobrança na Asaas |
| **Trava na linha da consulta durante a criação, restrição parcial única de reserva e referência `<consulta>.<n>`** | Uma chamada de criação por vez por consulta; órfã achada e removida | Remarcar ou cancelar a consulta espera até 10 s |

## Decisão
`criar_cobranca` trava a consulta com `Consulta.objects.select_for_update().filter(pk=...)`, sem
`select_related` (armadilha 3 da 004), lê o relógio depois da trava, confere a consulta, a conta
de recebimento e a cobrança ativa, e só então chama a Asaas, dentro do prazo de 10 s (ADR 0033).
A referência é determinística, `"<id da consulta>.<n>"`, com `n` = cobranças locais da consulta
+ 1, calculado sob a trava. Ordem das chamadas: criar cliente → buscar cobrança pela referência →
remover a órfã, se houver → criar a cobrança. Cancelar e o webhook travam só a cobrança; nenhum
caminho trava cobrança e depois consulta. Segunda garantia: a restrição parcial
`cobranca_uma_ativa_por_consulta` (única em `consulta` para `pendente` e `paga`); se ela disparar,
reconhecida pelo nome da restrição, o serviço responde 409. Dois pedidos simultâneos dão um 201,
um 409 e uma única chamada de criação (`test_concorrencia.py`).

## Do que abrimos mão
- **Durante a criação (até 10 s), remarcar ou cancelar a mesma consulta espera:** o `PUT`,
  `PATCH` e `DELETE` da 004 sobre aquela consulta ficam parados até a trava sair. As respostas da
  004 não mudam, só o tempo. Mitigação: consultas diferentes não se bloqueiam (teste com
  `threading.Barrier`).
- **Uma cobrança órfã de tempo esgotado é removida, não aproveitada:** uma regra só, sem comparar
  valor e divisão. Mitigação: a órfã nunca teve o link exposto e o cliente é criado com
  notificações desligadas, então não pode ter sido paga. Se ainda assim estiver paga (pelo
  painel), a Asaas recusa a remoção e toda nova tentativa daquela consulta dá 502; conferir a
  situação da órfã antes de removê-la é a M-044.
- **Remarcar a consulta não atualiza a cobrança ativa:** a cobrança guarda a carteira e o
  vencimento do momento da criação, e o `PUT`/`PATCH` da 004 continua aceitando outra pessoa
  profissional ou outra data. A divisão vai para a carteira de quem atendia antes, e o vencimento
  pode cair depois do novo início. Mitigação: as regras da 004 não mudam nesta spec; antes de
  remarcar uma consulta cobrada, cancele a cobrança (`DELETE /api/v1/cobrancas/<id>/`) e peça
  outra. Recusar a remarcação com cobrança ativa é a M-041.
- **Cobrança criada na Asaas fica órfã se a restrição do banco recusar a gravação:** só acontece
  num caminho que não passa pela trava, que hoje não existe; a API responde 409 e não cancela a
  cobrança na Asaas. Mitigação: a trava na consulta vem antes de qualquer chamada; cancelar a
  órfã nesse caso é a M-043.
- **Um cliente Asaas novo por cobrança:** a API não guarda o documento (ADR 0037), então não sabe
  se a pessoa pagadora já é cliente; a conta da Lacrei Saúde acumula clientes repetidos.
  Mitigação: a Asaas aceita duplicados; reaproveitar sem guardar o documento é a M-036.

## Quando revisitar
Se a espera de até 10 s na remarcação virar reclamação, se o volume pedir criação assíncrona (aí a
situação `processando` e a reconciliação, M-032, voltam à mesa), ou se a Asaas oferecer chave de
idempotência no pedido de cobrança.
