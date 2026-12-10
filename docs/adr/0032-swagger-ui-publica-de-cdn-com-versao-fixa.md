# ADR 0032 — Swagger UI pública, de CDN com versão fixa, e página HTML fora da regra de JSON da P4

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs

## Contexto
A spec pede uma página interativa para ler e experimentar a API (US2, FR-020), pública em todos
os ambientes. A `SpectacularSwaggerView` carrega a Swagger UI do jsDelivr **sem versão fixa**
(`@latest`) e renderiza a página por template com `TemplateHTMLRenderer`, que também renderiza
erros (405, 429) como texto em HTML. O projeto não serve arquivos estáticos (sem `staticfiles`
nem `collectstatic`; o gunicorn não serve estáticos). A P4 exige que toda resposta da API seja
JSON, e a página é HTML.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| CDN padrão (`@latest`) | Nenhuma configuração | Versão nova entra sem revisão |
| `drf-spectacular-sidecar` + `whitenoise` | Nenhum script de terceiro na origem | Duas dependências, `staticfiles`, `collectstatic` e imagem nova só para a página |
| Redoc | Página só de leitura, mais simples | Não executa chamadas (contra a US2, cenário 7) |
| **Swagger UI do jsDelivr com versão fixa (5.33.1)** | Nada novo na imagem; versão revisada | Script de terceiro na nossa origem |

## Decisão
`SPECTACULAR_SETTINGS["SWAGGER_UI_DIST"]` aponta para
`https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.33.1` (e o favicon da mesma versão), com
`persistAuthorization` desligado. As rotas `GET /api/v1/schema/` (JSON) e `GET /api/v1/docs/`
(HTML) usam `SchemaView` e `DocumentacaoView` (`apps/core/views.py`): `SERVE_AUTHENTICATION = []`
(token inválido no cabeçalho é ignorado), limite anônimo de 60 por hora, e, quando há exceção, o
renderizador vira `JSONRenderer`, para o erro sair no envelope. As duas descartam `?lang=` e
`?version=`, que o drf-spectacular lia sem serializer (E-022). **Interpretação da P4, confirmada
pela pessoa responsável em 2026-12-10, sem emenda:** a P4 vale para as respostas de recurso e de
erro da API; só a resposta 200 da página de documentação, feita para pessoas, é HTML.

## Do que abrimos mão
- **A página executa script de terceiro na nossa origem:** se o jsDelivr ou o pacote fossem
  comprometidos, o script poderia ler o token colado na página. A versão fixa evita receber uma
  versão nova sem revisão, mas não protege contra a troca do mesmo arquivo. Mitigação: o token de
  acesso vale 15 min; servir os arquivos pela própria API fica como M-022.
- **O token colado precisa ser colado de novo a cada recarga da página:** é o efeito de não
  guardá-lo no `localStorage`. Preferimos o incômodo a deixar o token no navegador.
- **Cada abertura da página gasta 2 pedidos do limite anônimo** (página e schema): 30 aberturas
  por hora por IP. Mitigação: as chamadas com token usam o limite da conta, não o anônimo.
- **Uma exceção à regra de JSON:** quem lê a P4 ao pé da letra estranha a página. Mitigação: o
  FR-020, este ADR e o teste de erros no envelope das duas rotas deixam o limite explícito.

## Quando revisitar
Se a API passar a mandar política de conteúdo (CSP), se houver motivo para desconfiar do CDN, ou
se a imagem passar a servir estáticos por outro motivo: aí o sidecar (M-022) entra sem custo
extra.
