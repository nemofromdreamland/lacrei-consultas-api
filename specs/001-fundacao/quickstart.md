# Quickstart: validar a fundação ponta a ponta

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

Roteiro para conferir que a spec 001 funciona depois da implementação. Cada passo diz o resultado
esperado e o critério da spec que ele prova. Contratos detalhados em [contracts/](contracts/).

## Pré-requisitos

- Git e Docker com `docker compose` (v2).
- Para rodar testes fora do contêiner: Python 3.13 e Poetry 2.
- Portas 8000 e 5432 livres no computador (ou `WEB_HOST_PORT`/`POSTGRES_HOST_PORT` alteradas
  no `.env`).

## 1. Subida com um comando (US1 · FR-001, FR-002, FR-004 · SC-001)

```bash
git clone <url-do-repositório> && cd lacrei-consultas-api
cp .env.example .env
docker compose up --build
```

Esperado, em menos de 5 minutos:
- o log do `web` mostra a espera pelo banco (se houver), as migrations aplicadas e o gunicorn
  ouvindo em `0.0.0.0:8000`;
- nenhum outro passo manual foi necessário.

## 2. Saúde (US2 · FR-008 a FR-011 · SC-002)

```bash
curl -i http://localhost:8000/api/v1/health/
```

Esperado: `200`, `Content-Type: application/json`, cabeçalho `X-Request-ID` e o corpo
`{"status": "ok", "database": "ok", "environment": "development", "version": "dev"}`, em menos
de 1 s.

Banco fora do ar:

```bash
docker compose stop db
curl -i -w "\ntempo: %{time_total}s\n" http://localhost:8000/api/v1/health/
docker compose start db
```

Esperado: `503`, `status` e `database` iguais a `"unavailable"`, `environment` e `version`
presentes, nenhum detalhe do banco no corpo, tempo de no máximo 4 s.

Com o `stop`, a conexão é recusada na hora e o limite de 3 s não chega a ser usado. Para exercitar
o caminho do `connect_timeout` (banco que existe mas não responde), congele o contêiner:

```bash
docker compose pause db
curl -i -w "\ntempo: %{time_total}s\n" http://localhost:8000/api/v1/health/
docker compose unpause db
```

Esperado: `503` com o mesmo corpo de saúde, em cerca de 3 s e no máximo 4 s.

## 3. Erros e identificador (US3 · FR-012 a FR-019 · SC-003, SC-004)

```bash
curl -i http://localhost:8000/api/v1/nao-existe/
curl -i -X POST http://localhost:8000/api/v1/health/
curl -i -H "X-Request-ID: avaliacao-001" http://localhost:8000/api/v1/nao-existe/
curl -i -H "X-Request-ID: tem espaço" http://localhost:8000/api/v1/health/
```

Esperado:
- `404` com `error.code` `"not_found"` e `405` com `"method_not_allowed"`, ambos em JSON no
  envelope de [contracts/erros.md](contracts/erros.md);
- com `avaliacao-001`, o mesmo valor no cabeçalho `X-Request-ID` e em `error.request_id`;
- com valor inválido, um UUID4 novo no cabeçalho.

O 500 é validado pelos testes automatizados (rota de falha só existe em teste).

## 4. Testes locais (FR-022 · SC-007)

```bash
docker compose up -d db
poetry install
poetry run ruff check . && poetry run ruff format --check .
poetry run coverage run manage.py test && poetry run coverage report
```

Esperado: lint sem erros, todos os testes passando contra PostgreSQL e cobertura total de no
mínimo 70% (meta 85%).

## 5. Verificação automática (US4 · FR-020, FR-021 · SC-006)

1. Abrir um PR qualquer: os jobs `lint`, `test` e `build` rodam e ficam verdes.
2. Num PR de teste (descartado depois), introduzir separadamente: um import não usado, um teste
   que falha e um erro de sintaxe no `Dockerfile`. Esperado: reprova `lint`, `test` e `build`,
   respectivamente.

## 6. Configuração e segredos (FR-003, FR-005, FR-006 · SC-005)

```bash
git ls-files | grep -E '(^|/)\.env$'          # esperado: nenhuma saída
docker compose run --rm --no-deps \
  -e DJANGO_SETTINGS_MODULE=config.settings.production \
  -e DJANGO_SECRET_KEY= -e DJANGO_ALLOWED_HOSTS= \
  web python manage.py check; echo "código: $?"
```

Esperado no segundo comando: falha com
`Variáveis de ambiente obrigatórias ausentes: DJANGO_ALLOWED_HOSTS, DJANGO_SECRET_KEY` (só os
nomes, nenhum valor) e código diferente de zero. Variável vazia conta como ausente.

Espera esgotada:

```bash
docker compose stop db
docker compose run --rm --no-deps -e DB_WAIT_TIMEOUT=3 web true; echo "código: $?"
docker compose start db
```

Esperado: mensagem "O banco de dados não respondeu em 3 s." e código diferente de zero.
