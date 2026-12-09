# Quickstart: validar segurança, autenticação e logs ponta a ponta

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

Roteiro para conferir a spec 002 depois da implementação. Cada passo diz o resultado esperado e o
critério que prova. Contratos em [contracts/](contracts/).

## Pré-requisitos

- Serviço no ar como na 001: `cp .env.example .env && docker compose up --build` (o
  `.env.example` novo já traz as variáveis desta spec).
- `curl`. Em outro terminal, `docker compose logs -f web` para ver os registros.

## 1. Testes, lint e cobertura

```bash
poetry run ruff check . && poetry run ruff format --check .
poetry run coverage run manage.py test && poetry run coverage report
```

Esperado: tudo verde, cobertura ≥ 70% (SC-008).

## 2. Conta e token (US1 · FR-001, FR-002, FR-005 · SC-001, SC-002)

```bash
docker compose exec web python manage.py createsuperuser --username equipe --email ""
curl -s -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "equipe", "password": "<senha criada>"}'
```

Esperado: 200 com `access` e `refresh`. Guarde os valores em `ACCESS` e `REFRESH`.

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/token/refresh/ \
  -H "Content-Type: application/json" -d "{\"refresh\": \"$REFRESH\"}"
```

Esperado: 200 com um novo `access` e sem `refresh`.

Como ainda não há rota de domínio, o uso do `access` numa rota protegida é provado pelos testes
(`test_autenticacao.py`). Pelo curl, confira que uma rota de token com outro método e o health
continuam como no contrato:

```bash
curl -i http://localhost:8000/api/v1/auth/token/            # 405 method_not_allowed
curl -i -H "Authorization: Bearer invalido" http://localhost:8000/api/v1/health/   # 200 (health ignora o cabeçalho)
```

## 3. Credenciais erradas (US1 · FR-004)

```bash
curl -i -X POST http://localhost:8000/api/v1/auth/token/ -H "Content-Type: application/json" \
  -d '{"username": "equipe", "password": "errada"}'
curl -i -X POST http://localhost:8000/api/v1/auth/token/ -H "Content-Type: application/json" \
  -d '{"username": "nao-existe", "password": "x"}'
```

Esperado: os dois com 401, `code` `authentication_failed` e a mesma `message`.

## 4. Limite do endereço de token (US3 · FR-008, FR-009 · SC-005)

Repita o pedido do passo 3 seis vezes em menos de 1 minuto.

Esperado: da 6ª em diante, 429 com `code` `throttled` e cabeçalho `Retry-After`; um pedido com a
senha correta na mesma janela também recebe 429. Depois do tempo indicado, volta a funcionar.

## 5. Texto com HTML (US5 · FR-016)

```bash
curl -i -X POST http://localhost:8000/api/v1/auth/token/ -H "Content-Type: application/json" \
  -d '{"username": "<b>equipe</b>", "password": "x"}'
```

Esperado: 400 `validation_error` com `details.username` = "Este campo não pode conter HTML.".

## 6. CORS (US4 · FR-012 a FR-014 · SC-007)

```bash
curl -i -X OPTIONS http://localhost:8000/api/v1/auth/token/refresh/ \
  -H "Origin: http://localhost:3000" -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: authorization, content-type"
curl -i -X OPTIONS http://localhost:8000/api/v1/auth/token/refresh/ \
  -H "Origin: https://outra.exemplo" -H "Access-Control-Request-Method: POST"
```

Esperado: o primeiro com 200, `access-control-allow-origin: http://localhost:3000` e
`authorization` entre os cabeçalhos permitidos; o segundo sem `access-control-allow-origin`.

Inicialização com `*`: com `CORS_ALLOWED_ORIGINS=*` no `.env`, rode `docker compose up web`. O
contêiner não sobe e o log diz que `*` não é aceito. Volte o valor depois.

## 7. Registros (US2 · FR-019 a FR-023 · SC-003, SC-004)

Nos logs do `web` depois dos passos 2 a 6:
- uma linha JSON por requisição em `api.access`, com `request_id` igual ao cabeçalho
  `X-Request-ID` da resposta correspondente, `path` sem query string e `duration_ms`;
- avisos `api.auth` nos 401;
- nenhuma ocorrência da senha, de `Bearer`, dos tokens nem de `equipe`:

```bash
docker compose logs web | grep -E -c "Bearer|$ACCESS|$REFRESH|\"equipe\"|errada"   # esperado: 0
```

A M-006 (mensagem de exceção com dado pessoal) é provada pelo teste de `test_logs.py`.

## 8. Produção (US6 · FR-024 a FR-027 · SC-006)

Checagem local, com o comando de [contracts/configuracao.md](contracts/configuracao.md#checagem-de-segurança-de-implantação).
Esperado: `System check identified no issues (0 silenced).`

Na CI: o passo "Checagem de segurança de produção" do job `lint` aparece verde no PR
([contracts/ci.md](contracts/ci.md)).

O redirecionamento para HTTPS com exceção do health e o HSTS são provados por
`test_seguranca_producao.py`; o comportamento atrás do proxy da plataforma é conferido na 005.
