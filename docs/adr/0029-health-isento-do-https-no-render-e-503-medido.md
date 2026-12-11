# ADR 0029 — Health isento do redirecionamento HTTPS mantido no Render, e 503 medido com o Neon

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs (fecha M-008 e a medição do ADR 0006)

## Contexto
O ADR 0015 deixou o health fora do redirecionamento para HTTPS (`SECURE_REDIRECT_EXEMPT`) e pediu
para decidir na 005 se a exceção continua (M-008). O Render confere a saúde com `GET` no caminho
configurado e conta como saudável **qualquer 2xx ou 3xx** respondido em até 5 s; só põe a versão
nova no ar se ela passar, tira a instância do tráfego depois de 15 s de falhas seguidas e a
reinicia depois de 60 s. A documentação não diz se essa verificação manda `X-Forwarded-Proto`. O
ADR 0006 limitou o 503 do health a 4 s (`connect_timeout` de 3 s mais a resolução de nomes) e
deixou a medição com o banco real para a 005.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Retirar a exceção | Redirecionamento sem exceção nenhuma | Sem `X-Forwarded-Proto`, a verificação receberia 301 (saudável) mesmo com o banco fora |
| Verificação por TCP ou por outro caminho | Nada a decidir no Django | O Render Free usa caminho HTTP; um caminho sem banco não prova a versão nova |
| **Manter a exceção do health** | A verificação recebe sempre o 200 ou o 503 verdadeiros | Uma rota responde por HTTP dentro do contêiner |

## Decisão
`SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]` continua em `config/settings/production.py`,
com o motivo no comentário. O caminho da verificação no Render é `/api/v1/health/` (com barra,
`APPEND_SLASH = False`). O 503 é medido em produção trocando a senha do papel no Neon e chamando
o health 5 vezes com `curl -w '%{time_total}'` nos primeiros 15 s (antes de o Render tirar a
instância); o `nslookup` do host do Neon diz quantos endereços multiplicam o `connect_timeout`.
Medido em 2026-12-11, com a senha trocada no Neon: **5 respostas 503 em 0,27 a 0,60 s** (meta do
ADR 0006: até 4 s) e, 13 s depois da primeira, **502** do Render (instância fora do tráfego). O
número de endereços do host do Neon não foi medido (o `nslookup` não foi feito); como o 503 saiu
bem abaixo de 4 s, nenhuma nota entra no ADR 0006.

## Do que abrimos mão
- **O health responde por HTTP interno:** dentro do contêiner, sem `X-Forwarded-Proto`, a rota
  não redireciona. Mitigação: a borda do Render redireciona HTTP para HTTPS antes de chegar ao
  contêiner, então o público não alcança HTTP puro; o corpo do health não tem segredo.
- **Com o banco fora por mais de 15 s, o cliente vê a página de erro do Render, não o 503 da
  API:** o Render tira a instância do tráfego e, depois de 60 s, a reinicia. Mitigação: o README
  avisa; separar "viva" (processo) de "pronta" (banco) no health fica como M-025.
- **A medição prova o banco que recusa a conexão, não o que não responde:** sem resposta, o tempo
  é 3 s por endereço do host do Neon. Mitigação: se o `nslookup` mostrar mais de um endereço, o
  ADR 0006 ganha a nota com o pior caso calculado.

## Quando revisitar
Se o Render passar a mandar `X-Forwarded-Proto` na verificação de saúde (documentado), se o
serviço ganhar domínio próprio com outro proxy na frente, ou se a medição do 503 passar de 4 s
(aí entra `statement_timeout` ou a separação "viva" e "pronta", M-003 e M-025).
