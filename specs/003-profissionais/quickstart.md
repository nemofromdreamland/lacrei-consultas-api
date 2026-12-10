# Quickstart: validar o cadastro de profissionais ponta a ponta

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

Roteiro para conferir a spec 003 depois da implementação. Cada passo diz o resultado esperado e o
requisito que prova. Contratos em [contracts/](contracts/).

## Pré-requisitos

- Serviço no ar como na 001: `cp .env.example .env && docker compose up --build` (o entrypoint
  aplica a migration nova de `profissionais`).
- Uma conta da API (spec 002). Se ainda não existir:
  `docker compose exec web python manage.py createsuperuser --username equipe --email ""`.
- `curl`. Os exemplos usam sintaxe de shell POSIX (Git Bash no Windows).
- **Windows**: o `curl` do Git Bash recebe os argumentos na página de código do sistema, não em
  UTF-8, e um `-d` com acento (`Consolação`) chega à API como JSON inválido (400 `parse_error`,
  erro E-013). Nos passos com acento no corpo (4 e 8), grave o JSON num arquivo UTF-8 e envie com
  `--data-binary @corpo.json` no lugar do `-d '...'`. Em Linux e macOS, o `-d` funciona.

## 1. Testes, lint e cobertura

```bash
poetry run ruff check . && poetry run ruff format --check .
poetry run coverage run manage.py test --noinput && poetry run coverage report
```

Esperado: tudo verde, cobertura total ≥ 70% (SC-007).

## 2. Token de acesso

```bash
ACCESS=$(curl -s -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "equipe", "password": "<senha da conta>"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['access'])")
AUTH="Authorization: Bearer $ACCESS"
```

O token vale 15 minutos; se um passo responder 401 `token_not_valid`, repita este passo.

## 3. Sem credencial (FR-002 · SC-002)

```bash
curl -i http://localhost:8000/api/v1/profissionais/
```

Esperado: 401 `not_authenticated`, com `WWW-Authenticate: Bearer realm="api"`.

## 4. Criar (US1 · FR-003 a FR-007)

```bash
curl -s -X POST http://localhost:8000/api/v1/profissionais/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "nome_social": "  Ana Souza  ", "pronomes": "ela/dela", "profissao": "psicologia",
    "registro_profissional": "CRP 06/12345", "logradouro": "Rua Augusta", "numero": "1500",
    "bairro": "Consolação", "cidade": "São Paulo", "uf": "sp", "cep": "01310100",
    "email": "ana@exemplo.org", "nome_civil": "não deve ser gravado"
  }'
```

Esperado: 201 com `id` (UUID), `nome_social` `"Ana Souza"` (sem os espaços), `uf` `"SP"`,
`complemento` e `telefone` `""`, `criado_em` e `atualizado_em`, e **sem** `nome_civil` (SC-004).
Guarde o `id` em `ID`.

## 5. Buscar e 404 (US1)

```bash
curl -s http://localhost:8000/api/v1/profissionais/$ID/ -H "$AUTH"
curl -i http://localhost:8000/api/v1/profissionais/abc/ -H "$AUTH"
curl -i http://localhost:8000/api/v1/profissionais/00000000-0000-0000-0000-000000000000/ -H "$AUTH"
```

Esperado: 200 com o cadastro; depois 404 `not_found` nos dois.

## 6. Validação (US1 · FR-005, FR-006)

```bash
curl -s -X POST http://localhost:8000/api/v1/profissionais/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "nome_social": "<b>Bia</b>", "profissao": "astrologia", "registro_profissional": "CRM 1",
    "logradouro": "Rua A", "numero": "1", "bairro": "Centro", "cidade": "Recife",
    "uf": "XX", "cep": "50000-000", "email": "sem-arroba", "telefone": "123"
  }'
```

Esperado: 400 `validation_error` com `details` para `nome_social` (HTML), `profissao`, `uf`, `cep`,
`email` e `telefone`. Nada gravado.

## 7. Duplicidade (US5 · FR-008)

```bash
curl -s -X POST http://localhost:8000/api/v1/profissionais/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "nome_social": "Outra Pessoa", "profissao": "medicina", "registro_profissional": "crp06/12345",
    "logradouro": "Rua B", "numero": "2", "bairro": "Centro", "cidade": "Recife", "uf": "PE",
    "cep": "50000000", "email": "ANA@exemplo.org"
  }'
```

Esperado: 409 `conflict` com `details.registro_profissional` e `details.email`. Nada gravado.

## 8. Listar, filtrar, ordenar e paginar (US2 · FR-009 a FR-011)

Crie mais dois cadastros pelo passo 4 com outros dados (ex.: `"nome_social": "Álvaro Lima"`,
`"profissao": "nutricao"`, `"uf": "RJ"`, `"cidade": "Rio de Janeiro"`; e `"nome_social": "bruno
Reis"`, `"profissao": "psicologia"`, `"uf": "SP"`), com registro e e-mail diferentes. Depois:

```bash
curl -s "http://localhost:8000/api/v1/profissionais/" -H "$AUTH"
curl -s "http://localhost:8000/api/v1/profissionais/?profissao=psicologia&uf=sp" -H "$AUTH"
curl -s "http://localhost:8000/api/v1/profissionais/?cidade=s%C3%A3o%20paulo&q=ANA" -H "$AUTH"
curl -s "http://localhost:8000/api/v1/profissionais/?ordering=-criado_em&page_size=2" -H "$AUTH"
curl -i "http://localhost:8000/api/v1/profissionais/?ordering=email" -H "$AUTH"
curl -i "http://localhost:8000/api/v1/profissionais/?uf=XX" -H "$AUTH"
curl -i "http://localhost:8000/api/v1/profissionais/?page=99" -H "$AUTH"
```

Esperado, na ordem:

1. `count` 3 e ordem `Álvaro Lima`, `Ana Souza`, `bruno Reis` (acento e caixa não atrapalham).
2. Só os dois de psicologia em SP.
3. Só `Ana Souza`.
4. Os 2 mais recentes e `next` apontando para `page=2`.
5. 400 com `details.ordering`.
6. 400 com `details.uf`.
7. 404 `not_found`.

## 9. Atualizar (US3)

```bash
curl -s -X PATCH http://localhost:8000/api/v1/profissionais/$ID/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"telefone": "11999990000", "id": "outro"}'
```

Esperado: 200 com `telefone` novo, o mesmo `id`, `atualizado_em` maior que `criado_em` e os
outros campos iguais. Um `PUT` sem `email` responde 400; um `PATCH` com o registro de outro
cadastro responde 409.

## 10. Excluir (US4 · FR-012)

```bash
curl -i -X DELETE http://localhost:8000/api/v1/profissionais/$ID/ -H "$AUTH"
curl -i http://localhost:8000/api/v1/profissionais/$ID/ -H "$AUTH"
curl -i -X DELETE http://localhost:8000/api/v1/profissionais/$ID/ -H "$AUTH"
```

Esperado: 204 sem corpo; depois 404 nos dois. O cadastro continua no banco, inativo:

```bash
docker compose exec web python manage.py shell -c \
  "from apps.profissionais.models import Profissional as P; print(P.objects.filter(pk='$ID').values_list('ativo', flat=True)[0])"
```

Esperado: `False`. Repetir o passo 4 com o mesmo registro e e-mail agora responde 201 (outro `id`).

## 11. Logs sem dados do cadastro (FR-015 · SC-005)

```bash
docker compose logs web | grep -c -i -E "Ana Souza|ana@exemplo.org|Rua Augusta|11999990000"
```

Esperado: `0`. Cada requisição dos passos acima tem uma linha em `api.access` com método, caminho
(sem query string), status e duração.
