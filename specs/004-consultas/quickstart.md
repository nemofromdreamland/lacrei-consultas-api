# Quickstart: validar consultas e a busca por profissional ponta a ponta

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

Roteiro para conferir a spec 004 depois da implementação. Cada passo diz o resultado esperado e o
requisito que prova. Contratos em [contracts/](contracts/).

## Pré-requisitos

- Serviço no ar como na 001: `cp .env.example .env && docker compose up --build` (o entrypoint
  aplica a migration nova de `consultas`).
- Uma conta da API (spec 002). Se ainda não existir:
  `docker compose exec web python manage.py createsuperuser --username equipe --email ""`.
- `curl` e GNU `date` (Git Bash no Windows, Linux). No macOS, troque `date -d tomorrow +%F` por
  `date -v+1d +%F`.
- **Windows**: corpo com acento vai por arquivo UTF-8 com `--data-binary @arquivo.json` (erro
  E-013). Os corpos abaixo não têm acento, então `-d` funciona.

## 1. Testes, lint e cobertura

```bash
poetry run ruff check . && poetry run ruff format --check .
poetry run coverage run manage.py test --noinput && poetry run coverage report
```

Esperado: tudo verde, cobertura total ≥ 70% (SC-007).

## 2. Token, datas e uma pessoa profissional

```bash
ACCESS=$(curl -s -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "equipe", "password": "<senha da conta>"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['access'])")
AUTH="Authorization: Bearer $ACCESS"
AMANHA=$(date -d tomorrow +%F)
PROF=$(curl -s -X POST http://localhost:8000/api/v1/profissionais/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "nome_social": "Ana Souza", "profissao": "psicologia",
    "registro_profissional": "CRP 06/77777", "logradouro": "Rua Augusta", "numero": "1500",
    "bairro": "Centro", "cidade": "Santos", "uf": "SP", "cep": "11010000",
    "email": "ana.quickstart@exemplo.org"
  }' | python -c "import json,sys; print(json.load(sys.stdin)['id'])")
```

O token vale 15 minutos; se um passo responder 401 `token_not_valid`, repita este passo (sem
recriar a pessoa profissional).

## 3. Sem credencial (FR-002 · SC-002)

```bash
curl -i http://localhost:8000/api/v1/consultas/
```

Esperado: 401 `not_authenticated`.

## 4. Agendar (US1 · FR-003 a FR-005)

```bash
curl -s -X POST http://localhost:8000/api/v1/consultas/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "profissional": "'"$PROF"'", "inicio": "'"$AMANHA"'T10:00",
    "nome_social_pessoa_atendida": "Bruno Lima", "cpf": "nao deve ser gravado"
  }'
```

Esperado: 201 com `id`, `inicio` `...T10:00:00-03:00`, `duracao_minutos` 50, `fim`
`...T10:50:00-03:00`, `situacao` `agendada`, `profissional_nome_social` `Ana Souza` e **sem**
`cpf`. Guarde o `id` em `CONSULTA`.

## 5. Buscar e 404 (US1)

```bash
curl -s http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH"
curl -i http://localhost:8000/api/v1/consultas/abc/ -H "$AUTH"
```

Esperado: 200 com a consulta; depois 404 `not_found`.

## 6. Validação (US1 · FR-006, FR-007)

```bash
curl -s -X POST http://localhost:8000/api/v1/consultas/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "profissional": "00000000-0000-0000-0000-000000000000", "inicio": "2020-01-01T10:00",
    "duracao_minutos": 5, "nome_social_pessoa_atendida": "<b>X</b>"
  }'
```

Esperado: 400 `validation_error` com `duracao_minutos` e `nome_social_pessoa_atendida` em
`details` (erros de formato vêm antes das regras do serviço). Corrigindo os dois e mantendo o
resto, 400 com `profissional` ("Pessoa profissional não encontrada ou inativa."); com
`profissional` válido, 400 com `inicio` ("O início da consulta precisa estar no futuro.").

## 7. Sobreposição (US2 · FR-008 · M-002)

```bash
for HORA in 10:30 10:50; do
  curl -s -o /dev/null -w "$HORA -> %{http_code}\n" -X POST http://localhost:8000/api/v1/consultas/ \
    -H "$AUTH" -H "Content-Type: application/json" -d '{
      "profissional": "'"$PROF"'", "inicio": "'"$AMANHA"'T'"$HORA"'",
      "nome_social_pessoa_atendida": "Carla Dias"
    }'
done
```

Esperado: `10:30 -> 409` (cruza 10:00–10:50) e `10:50 -> 201` (encostada).

## 8. Busca por profissional (US3 · FR-011 a FR-014)

```bash
curl -s "http://localhost:8000/api/v1/consultas/?profissional=$PROF&inicio_de=$AMANHA&inicio_ate=$AMANHA" -H "$AUTH"
curl -s "http://localhost:8000/api/v1/consultas/?profissional=abc" -H "$AUTH"
curl -s "http://localhost:8000/api/v1/consultas/?inicio_de=$AMANHA&inicio_ate=2020-01-01" -H "$AUTH"
```

Esperado: 200 com `count` 2, em ordem de início (10:00, 10:50); depois 400 com `profissional` em
`details`; depois 400 com `inicio_ate` em `details`.

## 9. Remarcar (US4 · FR-009)

```bash
curl -s -X PATCH http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"inicio": "'"$AMANHA"'T14:00", "duracao_minutos": 60}'
```

Esperado: 200 com `inicio` `...T14:00:00-03:00` e `fim` `...T15:00:00-03:00`; o resto igual.

## 10. Exclusão de profissional bloqueada (US6 · FR-015)

```bash
curl -i -X DELETE http://localhost:8000/api/v1/profissionais/$PROF/ -H "$AUTH"
```

Esperado: 409 `conflict` com a mensagem "Há consulta agendada com esta pessoa profissional..." em
`details`; o cadastro continua aparecendo em `GET /api/v1/profissionais/$PROF/`.

## 11. Cancelar e liberar (US5 · FR-009, FR-010)

```bash
curl -i -X DELETE http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH"
curl -s http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH"
curl -i -X DELETE http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH"
```

Esperado: 204; depois 200 com `situacao` `cancelada`; depois 409 (consulta cancelada). Cancele
também a consulta das 10:50 (pegue o `id` na lista do passo 8) e repita o passo 10: agora 204. As
consultas continuam na lista com `profissional=$PROF`, com `profissional_nome_social` `Ana Souza`
(histórico de cadastro inativo, US3-AS4).

## 12. Agendar com cadastro inativo (FR-007)

Repita o passo 4: esperado 400 com `profissional` em `details`.

## 13. Logs sem dados da consulta (FR-018 · SC-006)

```bash
docker compose logs web | grep -c "Bruno Lima"
```

Esperado: `0`.
