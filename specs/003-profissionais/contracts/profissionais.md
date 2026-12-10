# Contrato: rotas de profissionais

Base: `/api/v1/profissionais/`. Todas as rotas exigem `Authorization: Bearer <token de acesso>`
(spec 002). Corpo e respostas em JSON (`Content-Type: application/json`). Erros no envelope da
spec 001 (ver [erros.md](erros.md)). Limite de requisições de conta autenticada da 002
(`THROTTLE_RATE_USER`, padrão 1000/hora).

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/profissionais/` | 200 lista paginada | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/profissionais/` | 201 cadastro | 400, 401, 409, 429 |
| `GET` | `/api/v1/profissionais/<id>/` | 200 cadastro | 401, 404, 429 |
| `PUT` | `/api/v1/profissionais/<id>/` | 200 cadastro | 400, 401, 404, 409, 429 |
| `PATCH` | `/api/v1/profissionais/<id>/` | 200 cadastro | 400, 401, 404, 409, 429 |
| `DELETE` | `/api/v1/profissionais/<id>/` | 204 sem corpo | 401, 404, 429 |

Outros métodos respondem 405 (`method_not_allowed`). Rota sem barra final responde 404. `<id>` que
não é UUID, de cadastro inexistente ou de cadastro excluído responde 404 (`not_found`).

## Representação do cadastro

```json
{
  "id": "6f1c0e0a-2b7d-4c55-9a51-0d3b8f6c2e11",
  "nome_social": "Ana Souza",
  "pronomes": "ela/dela",
  "profissao": "psicologia",
  "registro_profissional": "CRP 06/12345",
  "logradouro": "Rua Augusta",
  "numero": "1500",
  "complemento": "sala 12",
  "bairro": "Consolação",
  "cidade": "São Paulo",
  "uf": "SP",
  "cep": "01310100",
  "email": "ana@exemplo.org",
  "telefone": "11999990000",
  "criado_em": "2026-12-09T21:10:00.123456-03:00",
  "atualizado_em": "2026-12-09T21:10:00.123456-03:00"
}
```

- `id`, `criado_em` e `atualizado_em` são só de leitura: enviados no corpo, são ignorados.
- Datas no fuso `America/Sao_Paulo` (`TIME_ZONE` da 001), formato ISO 8601 do DRF.
- Opcionais não preenchidos voltam como `""`.
- Não existe `nome_civil` nem `ativo` na representação; enviados, são ignorados e não gravados.

## Corpo de criação e atualização

Campos e regras em [data-model.md](../data-model.md#profissional). Resumo:

| Campo | `POST` / `PUT` | `PATCH` | Validação |
| --- | --- | --- | --- |
| `nome_social` | obrigatório | opcional | texto, 1–120 |
| `pronomes` | opcional | opcional | texto, até 30 |
| `profissao` | obrigatório | opcional | código da lista ([data-model](../data-model.md#profissao-textchoices)) |
| `registro_profissional` | obrigatório | opcional | texto, 1–30 |
| `logradouro` | obrigatório | opcional | texto, 1–200 |
| `numero` | obrigatório | opcional | texto, 1–20 |
| `complemento` | opcional | opcional | texto, até 100 |
| `bairro` | obrigatório | opcional | texto, 1–100 |
| `cidade` | obrigatório | opcional | texto, 1–100 |
| `uf` | obrigatório | opcional | sigla de UF, qualquer caixa (guardada em maiúsculas) |
| `cep` | obrigatório | opcional | `^\d{8}$` |
| `email` | obrigatório | opcional | e-mail, até 254 |
| `telefone` | opcional | opcional | vazio ou `^\d{10,11}$` |

"Texto" = regra de texto da 002 (espaços nas pontas removidos; HTML, inclusive codificado, e
caracteres de controle recusados). Texto só com espaços em campo obrigatório = 400 (`blank`).

Em `PUT`, um opcional omitido mantém o valor atual; para apagá-lo, envie `""`.

### 400 de validação (exemplo)

```json
{
  "error": {
    "code": "validation_error",
    "message": "Dados inválidos. Confira os campos informados.",
    "details": {
      "profissao": ["\"astrologia\" não é uma escolha válida."],
      "cep": ["Informe o CEP com 8 dígitos, sem hífen."]
    },
    "request_id": "0b7c..."
  }
}
```

Mensagens próprias desta spec: CEP "Informe o CEP com 8 dígitos, sem hífen."; telefone "Informe
o telefone com DDD, só números (10 ou 11 dígitos)."; UF "Informe a sigla de uma unidade da
federação (ex.: SP)."

### 409 de unicidade (exemplo)

```json
{
  "error": {
    "code": "conflict",
    "message": "Os dados informados conflitam com um cadastro existente.",
    "details": {
      "registro_profissional": ["Já existe um cadastro ativo com este registro profissional."],
      "email": ["Já existe um cadastro ativo com este e-mail."]
    },
    "request_id": "0b7c..."
  }
}
```

- `details` traz só os campos em conflito (um ou os dois).
- Registro comparado sem diferença de maiúsculas, minúsculas e espaços comuns; e-mail sem
  diferença de maiúsculas e minúsculas. Só cadastros ativos contam.
- Atualizar um cadastro mantendo o próprio registro ou e-mail não é conflito.

## Lista

`GET /api/v1/profissionais/?<parâmetros>`

| Parâmetro | Valor | Efeito | Inválido |
| --- | --- | --- | --- |
| `page` | inteiro ≥ 1 ou `last` | página | 404 `not_found` |
| `page_size` | 1–100 | itens por página (padrão 20) | acima de 100 vira 100; não inteiro positivo vira 20 |
| `profissao` | código da lista | igualdade | 400, `details.profissao` |
| `uf` | sigla, qualquer caixa | igualdade | 400, `details.uf` |
| `cidade` | texto até 100 | igualdade sem diferença de caixa (acentos contam) | 400 se HTML, controle ou longo |
| `q` | texto até 120 | trecho do nome social, sem diferença de caixa (acentos contam) | 400 se HTML, controle ou longo |
| `ordering` | lista separada por vírgula de `nome_social`, `criado_em`, `atualizado_em`, cada um com `-` opcional | ordem | 400, `details.ordering` |

- Parâmetro vazio (`?uf=`) é ignorado. Parâmetros desconhecidos são ignorados.
- Atualizado na spec 004 (revisão do PR #5, ADR 0025): parâmetro só com espaços também é
  ignorado, e filtro ou `ordering` repetido (`?uf=SP&uf=RJ`) responde 400 com
  `{"uf": ["Informe este parâmetro uma única vez."]}` em `details`.
- Filtros são combinados com "e". Filtros são validados antes da página: com os dois inválidos,
  vale o 400.

### Ordem

- Padrão: `nome_social` crescente, depois `id`.
- `nome_social` usa a collation ICU `pt-BR-x-icu`: `Álvaro`, `ana`, `Ana`, `Bruno`, `carla`, `Zé`.
- Toda ordem termina em `id`, para a paginação não repetir nem pular cadastros.

### Resposta 200

```json
{
  "count": 25,
  "next": "http://localhost:8000/api/v1/profissionais/?page=2",
  "previous": null,
  "results": [ { "...": "cadastro como na representação acima" } ]
}
```

`count` é o total depois dos filtros. Sem cadastros: `{"count": 0, "next": null, "previous":
null, "results": []}`.

## Exclusão

`DELETE /api/v1/profissionais/<id>/` → 204 sem corpo. O cadastro fica inativo e passa a responder
404 em todas as rotas desta spec. Nenhum dado é apagado. Na spec 004, responde 409 (`conflict`)
enquanto houver consulta futura ligada ao cadastro.
