# Modelo de dados (Fase 1): Fundação do serviço de consultas

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

Esta spec **não cria tabelas nem migrations próprias**. O banco recebe só as migrations de
`django.contrib.auth` e `django.contrib.contenttypes`, aplicadas pelo entrypoint. As estruturas
abaixo existem apenas em memória (respostas HTTP, contexto da requisição e configuração).

## Estado de saúde

Corpo da resposta de `GET /api/v1/health/`. Não é persistido. Contrato completo em
[contracts/health.md](contracts/health.md).

| Campo | Tipo | Valores | Origem |
| --- | --- | --- | --- |
| `status` | string | `"ok"` · `"unavailable"` | Igual a `database` nesta spec (o banco é a única dependência verificada). |
| `database` | string | `"ok"` · `"unavailable"` | `banco_disponivel()`; conexão limitada a 3 s. |
| `environment` | string | `"development"` · `"staging"` · `"production"` | Setting `APP_ENV`. |
| `version` | string | qualquer texto; `"dev"` sem build | Variável `APP_VERSION`, definida no build da imagem. |

**Regras**
- Exatamente essas quatro chaves; nenhuma outra (nem host do banco, nem mensagem de erro).
- `status == "ok"` ⇔ HTTP 200; `status == "unavailable"` ⇔ HTTP 503.

**Transições** (por requisição, sem estado guardado):

```text
banco responde em ≤ 3 s  → database "ok"          → status "ok"          → 200
banco falha ou > 3 s     → database "unavailable" → status "unavailable" → 503
```

## Erro padronizado

Corpo de qualquer resposta de erro. Contrato completo, com a tabela de códigos e mensagens, em
[contracts/erros.md](contracts/erros.md).

```json
{"error": {"code": "not_found", "message": "Recurso não encontrado.", "details": null, "request_id": "…"}}
```

| Campo | Tipo | Regras |
| --- | --- | --- |
| `code` | string | `snake_case` em inglês, de uma lista fechada. |
| `message` | string | Português do Brasil, linguagem neutra, genérica; nunca texto da exceção original. |
| `details` | objeto ou `null` | Só em `validation_error` (erros por campo); `null` nos demais. Nunca stack trace, SQL ou caminho. |
| `request_id` | string | O mesmo valor do cabeçalho `X-Request-ID` da resposta. |

## Identificador da requisição

Contrato em [contracts/request-id.md](contracts/request-id.md).

| Atributo | Regra |
| --- | --- |
| Formato aceito | 1 a 128 caracteres de `[A-Za-z0-9._-]` (só ASCII). |
| Formato gerado | UUID4 em texto, 36 caracteres (ex.: `3f2b8c1e-9d4a-4f6b-8a2e-1c5d7e9f0a3b`). |
| Ciclo de vida | Definido no início da requisição pelo primeiro middleware; vive numa `ContextVar` até o fim da resposta; volta no cabeçalho, no corpo de erro e em cada registro de log. Fora de requisição, os logs mostram `-`. |

## Configuração de ambiente

Lista completa de variáveis, padrões e obrigatoriedade por ambiente em
[contracts/configuracao.md](contracts/configuracao.md). Regras de validação:

- `APP_ENV` fora de `development`/`staging`/`production` → falha na inicialização.
- Em produção, `APP_ENV` só aceita `staging` ou `production`.
- Em produção, a ausência de qualquer variável obrigatória → falha na inicialização listando os
  nomes ausentes, sem valores.
- `DB_WAIT_TIMEOUT` precisa ser inteiro positivo (segundos).
