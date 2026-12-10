# Contrato: documentação da API (schema OpenAPI e Swagger UI)

Fonte: [research.md](../research.md) R10 e R11. Os contratos de cada rota continuam nas specs
[001](../../001-fundacao/contracts/), [002](../../002-seguranca-auth-logs/contracts/),
[003](../../003-profissionais/contracts/) e [004](../../004-consultas/contracts/); o schema os
descreve, não os muda (FR-034).

## Rotas novas

| Método e caminho | Resposta | Autenticação | Limite |
| --- | --- | --- | --- |
| `GET /api/v1/schema/` | 200, `application/vnd.oai.openapi+json`, OpenAPI 3.0.3 | nenhuma (token inválido no cabeçalho é ignorado) | anônimo (60/hora por IP) |
| `GET /api/v1/docs/` | 200, HTML da Swagger UI 5.33.1 (arquivos do jsDelivr), que lê `/api/v1/schema/` | nenhuma | anônimo |

- Outros métodos: 405 `method_not_allowed` no envelope. Sem barra final: 404 no envelope
  (`APPEND_SLASH = False`, como as demais rotas). Limite excedido: 429 no envelope.
- Erros sempre no envelope JSON (`application/json`), inclusive na página: as rotas usam views
  próprias (`SchemaView` e `DocumentacaoView` em `apps/core/views.py`), subclasses das do
  drf-spectacular, que trocam o renderizador pelo `JSONRenderer` quando há exceção. Sem isso, a
  `SpectacularSwaggerView` (`TemplateHTMLRenderer`) responderia o erro como texto em HTML.
- Os parâmetros `?lang=` e `?version=`, lidos pelo drf-spectacular, não podem aparecer sem escape
  na página nem causar 500 (teste na T006).
- Públicas em todos os ambientes, inclusive produção (clarify, FR-020). Nenhuma outra rota muda
  de autenticação.
- A página não guarda o token no navegador (`persistAuthorization` desligado): depois de
  recarregar, é preciso autorizar de novo.

## O que o schema descreve

| Rota | Operações | Segurança | Respostas além do sucesso |
| --- | --- | --- | --- |
| `/api/v1/health/` | GET | nenhuma | **503 com o corpo de saúde** (não o envelope), 500 |
| `/api/v1/auth/token/` | POST | nenhuma | 400, 401 (`authentication_failed`), 415, 429, 500 |
| `/api/v1/auth/token/refresh/` | POST | nenhuma | 400, 401 (`token_not_valid`; `authentication_failed` para conta inativa ou apagada), 415, 429, 500 |
| `/api/v1/profissionais/` | GET, POST | Bearer (`jwtAuth`) | GET: 400 (filtro inválido, parâmetro repetido), 401, 404 (página), 429, 500. POST: 400, 401, 409 (e-mail ou registro já cadastrado), 415, 429, 500 |
| `/api/v1/profissionais/{id}/` | GET, PUT, PATCH, DELETE | Bearer | 401, 404, 429, 500; PUT/PATCH: 400, 409 (e-mail ou registro), 415; DELETE: 409 (consulta que ainda não terminou) |
| `/api/v1/consultas/` | GET, POST | Bearer | GET: 400 (filtro inválido, parâmetro repetido), 401, 404 (página), 429, 500. POST: 400, 401, 409 (horário que cruza outra consulta), 415, 429, 500 |
| `/api/v1/consultas/{id}/` | GET, PUT, PATCH, DELETE | Bearer | 401, 404, 429, 500; PUT/PATCH: 400, 409 (horário, consulta já começou, consulta cancelada), 415; DELETE: 409 (já começou, cancelada) |

O 405 vai na descrição geral do schema (com o envelope), não em cada operação (R10).

## Componentes

- `ErroEnvelope`: `{"error": {"code", "message", "details", "request_id"}}`; `code` é um enum com
  exatamente as chaves de `MENSAGENS` de `apps/core/exceptions.py`; `details` é objeto ou `null`;
  `request_id` é texto. Usado em toda resposta de erro, exceto o 503 do health.
- `Saude`: `status`, `database` (`ok` ou `unavailable`), `environment`, `version`. Usado no 200 e no
  503 do health.
- Esquema de segurança `jwtAuth`: HTTP Bearer, formato JWT (do suporte do drf-spectacular ao
  simplejwt).
- Paginação das listas: `count`, `next`, `previous`, `results`; parâmetros `page` e `page_size`
  (até 100).

## Exemplos obrigatórios (escritos à mão, conferidos por teste quando possível)

- 409 de cada rota com o `details` dos contratos [003](../../003-profissionais/contracts/erros.md)
  e [004](../../004-consultas/contracts/erros.md) (FR-025).
- 400 de parâmetro de lista repetido (ADR 0025) nas duas listas (FR-026).
- 503 do health com `database: "unavailable"`.
- Nenhum exemplo com dado pessoal real, segredo ou token válido (FR-027): nomes fictícios,
  e-mails em `exemplo.org`, tokens como `"<token de acesso>"`.

## Garantias automáticas (FR-015, FR-028)

| Onde | O que reprova |
| --- | --- |
| CI, job `lint`: `spectacular --validate --fail-on-warn --format openapi-json --file schema.json` | qualquer aviso do gerador ou schema inválido para OpenAPI 3.0 |
| CI, job `lint`: `check --deploy --fail-level WARNING` | também gera o schema (`ENABLE_DJANGO_DEPLOY_CHECK`) e reprova com aviso |
| `apps/core/tests/test_schema.py` | rota sob `/api/v1/` ausente do schema ou com métodos diferentes; operação com segurança sem 401; operação sem 500; erro fora do envelope (exceto o 503 do health); rota de token com segurança ou sem 401/429; health sem 200/503 de saúde; enum de `code` diferente de `MENSAGENS` |

O arquivo gerado na CI não é versionado: a fonte é o código.

## Linguagem (FR-027, P5)

Título, descrição geral, resumo e descrição de cada operação e parâmetro em português do Brasil,
com linguagem neutra ("pessoa profissional", "pessoa atendida"). Nomes técnicos (`code`, campos)
ficam como no código.
