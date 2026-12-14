# ADR 0036 — Webhook com token próprio em tempo constante, fora dos limites, idempotente pela máquina de estados

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
A Asaas avisa pagamento, vencimento, remoção e estorno por webhook. Ela não tem o token JWT da
API: identifica-se pelo cabeçalho `asaas-access-token` com o token cadastrado no painel (32 a 255
caracteres). Só HTTP 200 conta como entrega; 15 falhas seguidas interrompem a fila. A entrega é
"pelo menos uma vez", então o mesmo evento chega repetido, e no envio não sequencial pode chegar
fora de ordem (research R1.5). A constituição só admite rota sem JWT com justificativa (P3).
Base: research R9.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Token na URL | Simples de configurar | Aparece em log de proxy; a Asaas usa cabeçalho |
| Tabela de eventos com `id` único (recomendação da Asaas) | Auditoria completa | Cresce sem limite, exige limpeza (P5, P8) |
| Fila assíncrona, 200 antes de processar | Resposta rápida | Exige worker, fora do escopo |
| Limite anônimo da 002 no webhook | Freia abuso | 60/hora por IP faria a Asaas receber 429 e parar a fila |
| **Token próprio comparado em tempo constante, sem limite de requisições, idempotência pelas transições permitidas** | Sem tabela nova; repetido e fora de ordem viram 200 sem efeito | Só o token protege; auditoria só pelo log |

## Decisão
`POST /api/v1/webhooks/asaas/` usa só `TokenWebhookAsaas` (`apps/pagamentos/autenticacao.py`):
lê `asaas-access-token`, compara com `ASAAS_WEBHOOK_TOKEN` por `hmac.compare_digest` e levanta
401 `authentication_failed` sempre que o token falta, difere ou não está configurado (nunca devolve
`None`); `authenticate_header` impede que o DRF troque o 401 por 403. JWT, corpo e query string
não são lidos. A view tem `throttle_classes = []` e confere o `Content-Length` (até 2,5 MB) depois
do token e antes de ler o corpo. O serializer lê só `id`, `event` e os campos de `payment` usados;
a busca é pelo `payment.id` (`asaas_id`) e, só sem ele, pela `externalReference`, para o evento de
uma órfã removida (mesma referência, outro id) não mexer na cobrança atual. O serviço trava a
cobrança e aplica só transição permitida (`TRANSICOES_WEBHOOK`); repetido, fora de ordem, de outro
tipo ou de cobrança desconhecida → 200 sem mudança. A `data_pagamento` só é gravada na transição
para `paga`. Pagamento de uma cobrança `vencida` quando a consulta já tem outra cobrança ativa
esbarra na restrição de uma cobrança ativa por consulta: também é 200 sem mudança, com log de
aviso `resultado=conflito`, para a fila não parar (E-030; o estorno é no painel, M-040).

## Do que abrimos mão
- **Proteção por limite de requisições:** só o token protege a rota. Mitigação: token de 32 a
  255 caracteres, exigido na inicialização; sem token configurado, tudo é 401; 70 chamadas
  seguidas com o token correto não recebem 429 (quickstart, passo 4).
- **Registro auditável dos eventos recebidos:** não há tabela; só o log, com id do evento, tipo,
  cobrança e resultado. Mitigação: logs em JSON com `request_id`; tabela com retenção curta é a
  M-031.
- **Processamento assíncrono:** a Asaas espera o processamento terminar (uma transação curta, sem
  chamada externa). Mitigação: nenhuma chamada à Asaas dentro do webhook.
- **Webhook perdido depois de 14 dias de fila interrompida:** o evento some da Asaas e a cobrança
  fica `pendente`. Mitigação: `docs/ASAAS.md` explica como reativar a fila; reconciliação
  periódica é a M-032.

## Quando revisitar
Se a auditoria pedir mais que o log (M-031), se aparecer abuso na rota, ou se a Asaas passar a
assinar os eventos (aí a assinatura substitui o token).
