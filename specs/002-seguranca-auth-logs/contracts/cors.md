# Contrato: origens de navegador (CORS)

Requisitos: FR-012 a FR-015. Decisão: [research.md R7](../research.md).

## Configuração

`CORS_ALLOWED_ORIGINS`: origens separadas por vírgula, cada uma no formato
`esquema://host[:porta]`, com esquema `http` ou `https`, sem caminho, barra final, query ou
fragmento. Vazia ou ausente = nenhuma origem autorizada.

| Valor | Resultado na inicialização |
| --- | --- |
| `https://app.lacrei.org,http://localhost:3000` | aceito |
| (vazio) | aceito; nenhuma origem autorizada |
| `*` (sozinho ou na lista) | recusa: `ImproperlyConfigured` "CORS_ALLOWED_ORIGINS não aceita '*'. Liste as origens." |
| `app.lacrei.org` (sem esquema), `https://app.lacrei.org/` (barra final), `https://app.lacrei.org/x` | recusa: `ImproperlyConfigured` com o valor inválido |

## Respostas

| Requisição | Resposta |
| --- | --- |
| Qualquer método com `Origin` listada | `Access-Control-Allow-Origin: <origem>`, `Access-Control-Expose-Headers: X-Request-ID`, `Vary: origin` |
| Qualquer método com `Origin` não listada | sem cabeçalhos `Access-Control-*`; o status da rota não muda (o navegador bloqueia a leitura) |
| Preflight (`OPTIONS` + `Access-Control-Request-Method`) de origem listada, em qualquer rota, inclusive protegida e sem `Authorization` | 200, corpo vazio ([erros.md](erros.md#respostas-sem-corpo)), `Access-Control-Allow-Origin`, `Access-Control-Allow-Methods`, `Access-Control-Allow-Headers` (inclui `authorization`, `content-type`, `x-request-id`), `Access-Control-Max-Age` |
| Preflight de origem não listada | 200 sem `Access-Control-Allow-Origin` |

Nunca: `Access-Control-Allow-Origin: *` nem `Access-Control-Allow-Credentials: true`.
