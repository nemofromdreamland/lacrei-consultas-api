# ADR 0004 — Envelope de erro único para DRF e Django

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
A constituição (P4) exige que todo erro saia como
`{"error": {"code", "message", "details", "request_id"}}`, em JSON, sem stack trace, SQL ou
caminhos. Erros nascem em dois lugares: dentro das views do DRF (validação, permissão, método) e
fora dele (rota inexistente, host não permitido, falha em middleware), onde o Django devolveria
HTML. As mensagens do DRF traduzidas para português nem sempre usam linguagem neutra (P5) e às
vezes repetem o texto técnico da exceção.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `drf-standardized-errors` | Pronto | Dependência nova (P8) e formato diferente do da constituição |
| Middleware que converte qualquer resposta HTML em JSON | Cobre tudo num lugar | Duplica os handlers do Django e esconde a origem do erro |
| **`EXCEPTION_HANDLER` do DRF + `handler400/403/404/500` do Django, com tabela única de mensagens** | Usa os pontos de extensão oficiais; um só formato | Dois caminhos de código para manter alinhados |

## Decisão
`apps/core/exceptions.py` concentra a tabela de 12 códigos e mensagens, `api_exception_handler`
(configurado no DRF) e as views `bad_request`, `permission_denied`, `page_not_found` e
`server_error` (ligadas em `config/urls.py`). O `code` vem do `default_code` do DRF, com
`ValidationError` virando `validation_error` e levando os erros por campo em `details`. A
mensagem vem sempre da tabela, nunca do texto da exceção. Exceção inesperada no DRF vira
`internal_error` (500) e é registrada no logger `api.errors`. `SuspiciousOperation` do Django
(ex.: mais de 1000 parâmetros na URL) vira `bad_request` (400), como o Django responderia fora do
DRF, com log de aviso só com o tipo da exceção (E-004). `APPEND_SLASH = False`, para que
`/api/v1/health` (sem barra) responda 404 no envelope em vez de um redirecionamento 301 com corpo
HTML.

## Do que abrimos mão
- **Mensagens genéricas:** a pessoa usuária não vê o motivo técnico (ex.: "JSON malformado na
  linha 3"). Mitigação: `details` traz os erros por campo na validação, e o `request_id` liga a
  resposta ao log completo.
- **URL sem barra final não é corrigida:** quem digita `/api/v1/health` recebe 404 em vez de ser
  redirecionado. Mitigação: o AGENTS.md exige barra final em todas as rotas e o README mostra as
  URLs completas.
- **Dois caminhos alinhados à mão:** DRF e Django montam o envelope pela mesma função
  (`montar_envelope`), mas um código novo do DRF sem linha na tabela cai na mensagem genérica.
  Mitigação: teste dedicado para exceções fora da tabela.
- **URLconf de teste precisa reexportar os handlers:** ao trocar `ROOT_URLCONF`, o Django procura
  `handler404` etc. no módulo novo. Mitigação: `apps/core/tests/urls_falha.py` importa os
  handlers de `config/urls.py`, com comentário.

## Quando revisitar
Se o schema OpenAPI da spec 005 exigir um formato de erro por endpoint, ou se a API passar a
devolver mais de um erro de negócio por requisição.
