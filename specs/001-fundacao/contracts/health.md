# Contrato: `GET /api/v1/health/`

Requisitos: FR-008 a FR-011, SC-002. Decisões: [research.md R7](../research.md#r7-endpoint-de-saúde).

- **Autenticação**: nenhuma (público). Credenciais enviadas são ignoradas.
- **Métodos**: só `GET`. Qualquer outro (inclusive `HEAD` e `OPTIONS`) → 405 no envelope de erro
  ([erros.md](erros.md)), com cabeçalho `Allow: GET`.
- **Cabeçalhos de resposta**: `Content-Type: application/json`, `X-Request-ID`
  ([request-id.md](request-id.md)).
- **Tempo**: menos de 1 s com banco disponível; no máximo 4 s com banco indisponível (3 s de
  limite de conexão mais o processamento).

## 200 — tudo disponível

```json
{
  "status": "ok",
  "database": "ok",
  "environment": "development",
  "version": "dev"
}
```

## 503 — banco indisponível ou sem resposta em 3 s

```json
{
  "status": "unavailable",
  "database": "unavailable",
  "environment": "production",
  "version": "4f1c2ab"
}
```

O 503 usa o corpo de saúde, não o envelope de erro. É a única exceção ao envelope prevista em P4
pela constituição 1.1.0 (`.specify/memory/constitution.md`; ver também o
[plano](../plan.md#pré-requisito-antes-do-speckit-implement)).

## Regras

| Regra | Verificação |
| --- | --- |
| Exatamente as chaves `status`, `database`, `environment`, `version` | teste compara o conjunto de chaves |
| `status`/`database` só `"ok"` ou `"unavailable"` | teste nos dois cenários |
| `environment` reflete `APP_ENV` (`development`, `staging`, `production`) | teste com `override_settings` |
| `version` vale `"dev"` sem `APP_VERSION` | teste |
| Nenhum detalhe interno (host, mensagem do driver, credencial) no corpo | teste com banco simulado como indisponível |
| Rota sem barra final (`/api/v1/health`) → 404 no envelope, sem redirecionamento | teste |

## Exemplos

```bash
curl -i http://localhost:8000/api/v1/health/
curl -i -X POST http://localhost:8000/api/v1/health/        # 405, code "method_not_allowed"
curl -i -H "X-Request-ID: teste-123" http://localhost:8000/api/v1/health/   # X-Request-ID: teste-123
```
