# ADR 0033 — Porta de pagamentos com mock padrão e sandbox fixo, cliente `urllib` e prazo de 10 s

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
A spec 006 cobra consultas pela Asaas, mas o projeto não pode depender de uma conta na Asaas para
rodar, testar ou passar na CI, e nenhum teste pode chamar a rede (FR-022). A pessoa responsável
quer testar no sandbox (dinheiro fictício) e nunca, nesta spec, na produção da Asaas (FR-024). A
constituição prefere nativo a dependência nova (P8), e o gunicorn mata o worker em 30 s (spec
001), então uma chamada lenta à Asaas não pode prender o pedido por mais que isso. Base: research
R2, R3, R4 e R14.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Chamar a Asaas direto no serviço | Menos arquivos | Regras e HTTP misturados; testes só com patch de rede |
| Mock com estado no banco | Busca e cancelamento "lembram" a cobrança | Tabela só para teste; com 2 workers, estado em memória ficaria num processo só |
| `requests` ou `httpx` | Sessão reaproveitada, API mais curta, reenvio automático | Dependência nova para 4 chamadas |
| Endereço da Asaas por variável | Troca de ambiente sem código | Uma variável errada levaria a cobrança ao dinheiro real |
| **Porta abstrata, mock sem estado como padrão, sandbox com `urllib` e endereço fixo, prazo total de 10 s** | Sem dependência; testes sem rede; produção impossível por engano | Código HTTP próprio a manter; o mock não reproduz regras internas da Asaas |

## Decisão
`apps/pagamentos/gateway/porta.py` define `GatewayPagamentos` com quatro operações em tipos do
próprio app (`criar_cliente`, `buscar_cobranca_por_referencia`, `criar_cobranca`,
`cancelar_cobranca`) e quatro erros (`GatewayIndisponivel`, `GatewayTempoEsgotado`,
`GatewayRecusou`, `CobrancaRemotaInexistente`). `obter_gateway()` escolhe por `ASAAS_AMBIENTE`:
`mock` (padrão; `GatewayMock`, sem estado, ids `pay_mock_`, link `.invalid`) ou `sandbox`
(`GatewayAsaasSandbox`, exige `ASAAS_API_KEY`). `config/settings/test.py` fixa o mock. O sandbox
usa `urllib.request` com o endereço `https://api-sandbox.asaas.com/v3` fixo em
`apps/pagamentos/constants.py`; não existe variável de endereço, e um teste recusa o endereço de
produção em qualquer `.py`. Todas as chamadas de um pedido da API somam no máximo 10 s
(`time.monotonic()`; cada chamada recebe o que resta, mínimo 1 s); falha, recusa, resposta
ilegível ou prazo esgotado viram 502 `payment_gateway_error` (`GatewayError`, R15), sem gravar
nada, e a exceção original nunca vai para log ou mensagem (`from None`).

## Do que abrimos mão
- **Conveniências de `requests`/`httpx`:** sem sessão reaproveitada (uma conexão TLS por chamada,
  até 4 por cobrança) e sem reenvio automático. Mitigação: 14 testes do sandbox com `urlopen`
  substituído conferem método, caminho, cabeçalhos, corpo e o `timeout` de cada chamada.
- **Produção da Asaas só com mudança de código:** ligar o dinheiro real exige trocar a constante,
  revisão e um ADR novo. Mitigação: é exatamente o que se quer nesta fase; o caminho fica
  descrito em `docs/ASAAS.md`.
- **O mock não reproduz regras internas da Asaas** (taxas, recusa de divisão acima do valor
  líquido, carteira inexistente, limites de valor): essas só aparecem no sandbox, como 502.
  Mitigação: roteiro do sandbox no `docs/ASAAS.md` (quickstart, passo 7, da pessoa responsável).
- **O `urlopen` segue redirecionamentos e repete os cabeçalhos, inclusive a chave:** um 30x para
  outro servidor levaria a chave junto. Mitigação: endereço HTTPS fixo, sem redirecionamento
  esperado; recusar redirecionamento é a melhoria M-037.
- **O prazo de 10 s vale por operação de rede, não por relógio:** o `timeout` do `urlopen` limita
  a conexão e cada leitura, não o pedido inteiro. Uma Asaas que responde aos poucos, ou um DNS
  lento, pode passar de 10 s; e o mínimo de 1 s por chamada deixa a última chamada passar até
  1 s do prazo. Mitigação: o gunicorn mata o worker em 30 s; prazo total por relógio (thread ou
  prazo no socket) é a melhoria M-039 (achado do `/speckit-converge`).
- **2 workers com até 10 s cada:** duas cobranças lentas ao mesmo tempo ocupam os 2 workers do
  Render Free. Mitigação: 10 s deixa 20 s de folga ao gunicorn; o 502 diz para tentar de novo.

## Quando revisitar
Ao cobrar com dinheiro real (endereço de produção, chave em cofre, M-037 antes), se o volume
pedir conexões reaproveitadas, ou se a Asaas publicar tempos de resposta que tornem 10 s curto.
