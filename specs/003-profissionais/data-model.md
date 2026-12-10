# Data Model: Cadastro de profissionais de saúde

Uma tabela nova, `profissionais_profissional` (nome padrão do Django para o modelo `Profissional`
da app `profissionais`). Migration inicial `apps/profissionais/migrations/0001_initial.py`, gerada
por `makemigrations`. Decisões em [research.md](research.md) (R1 a R3).

## Profissional

| Campo | Tipo no banco | Nulo | Padrão | API | Regra (FR-005) |
| --- | --- | --- | --- | --- | --- |
| `id` | `uuid` (PK) | não | `uuid4()` | leitura | gerado pelo serviço |
| `nome_social` | `varchar(120)` | não | — | leitura e escrita | obrigatório; regra de texto |
| `pronomes` | `varchar(30)` | não | `""` | leitura e escrita | opcional; regra de texto |
| `profissao` | `varchar(30)` | não | — | leitura e escrita | obrigatório; um código de `Profissao` |
| `registro_profissional` | `varchar(30)` | não | — | leitura e escrita | obrigatório; regra de texto; único entre ativos (abaixo) |
| `logradouro` | `varchar(200)` | não | — | leitura e escrita | obrigatório; regra de texto |
| `numero` | `varchar(20)` | não | — | leitura e escrita | obrigatório; regra de texto (aceita `s/n`) |
| `complemento` | `varchar(100)` | não | `""` | leitura e escrita | opcional; regra de texto |
| `bairro` | `varchar(100)` | não | — | leitura e escrita | obrigatório; regra de texto |
| `cidade` | `varchar(100)` | não | — | leitura e escrita | obrigatório; regra de texto |
| `uf` | `varchar(2)` | não | — | leitura e escrita | obrigatório; um código de `UF`; entrada em qualquer caixa, guardado em maiúsculas |
| `cep` | `varchar(8)` | não | — | leitura e escrita | obrigatório; exatamente 8 dígitos |
| `email` | `varchar(254)` | não | — | leitura e escrita | obrigatório; formato de e-mail; único entre ativos sem diferença de caixa |
| `telefone` | `varchar(11)` | não | `""` | leitura e escrita | opcional; 10 ou 11 dígitos quando preenchido |
| `ativo` | `boolean` | não | `true` | **nunca exposto** | só a exclusão muda para `false` |
| `criado_em` | `timestamptz` | não | `auto_now_add` | leitura | — |
| `atualizado_em` | `timestamptz` | não | `auto_now` | leitura | também atualizado pela exclusão |

"Regra de texto" é o `SanitizedCharField` da spec 002: remove espaços nas pontas e recusa HTML,
caracteres de controle e texto acima do tamanho. Não existe campo de nome civil (constituição P5).

### `Profissao` (TextChoices)

| Código (guardado e devolvido) | Rótulo (só no código) |
| --- | --- |
| `medicina` | Medicina |
| `psicologia` | Psicologia |
| `enfermagem` | Enfermagem |
| `nutricao` | Nutrição |
| `fisioterapia` | Fisioterapia |
| `odontologia` | Odontologia |
| `fonoaudiologia` | Fonoaudiologia |
| `terapia_ocupacional` | Terapia ocupacional |
| `servico_social` | Serviço social |
| `outra` | Outra |

### `UF` (TextChoices)

As 27 siglas: `AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO`.

### Restrições no banco

| Nome | Expressão | Condição | Violação |
| --- | --- | --- | --- |
| `profissional_registro_unico_ativo` | `Lower(Replace(registro_profissional, ' ', ''))` | `ativo = true` | 409, campo `registro_profissional` |
| `profissional_email_unico_ativo` | `Lower(email)` | `ativo = true` | 409, campo `email` |

As duas viram índices únicos parciais e funcionais no PostgreSQL. Não há `CheckConstraint` para
UF, profissão, CEP e telefone: a validação fica no serializer, única porta de entrada (P3).

### Ordem padrão

`Meta.ordering` não é definido (a ordem é da lista, ver
[contracts/profissionais.md](contracts/profissionais.md#ordem)), para não impor a collation ICU a
toda consulta do modelo, inclusive às da 004.

## Ciclo de vida

```text
          POST                     PUT / PATCH
 (nada) ───────► ativo ◄────────────────┘
                   │
                   │ DELETE (204)
                   ▼
                inativo ── qualquer rota de profissionais ──► 404
```

- Não existe transição de `inativo` para `ativo` (sem reativação; FR-012). Quem volta a atender
  ganha um cadastro novo, com outro `id`; as restrições só olham cadastros ativos, então o mesmo
  registro e e-mail são aceitos.
- Na spec 004: `DELETE` passa a responder 409 quando houver consulta futura ligada (FR-013), e
  consulta nova só pode apontar para cadastro ativo. As consultas passadas continuam apontando
  para o cadastro inativo, que nunca é apagado.

## Camada de serviços (`apps/profissionais/services.py`)

Funções com type hints (P1), testáveis sem HTTP (FR-016):

| Função | Faz | Erros |
| --- | --- | --- |
| `conflitos_de_unicidade(registro, email, ignorar_id=None) -> dict[str, list[str]]` | Procura cadastros ativos com o mesmo registro normalizado ou e-mail sem diferença de caixa, ignorando o próprio cadastro numa atualização | — |
| `criar_profissional(dados) -> Profissional` | Verifica conflitos, grava em `transaction.atomic()` | `ConflictError` (409) |
| `atualizar_profissional(profissional, dados) -> Profissional` | Igual, com os valores finais (atuais + enviados) | `ConflictError` (409) |
| `excluir_profissional(profissional_id) -> None` | Atualização condicional `ativo=True → False`; ponto único onde a 004 acrescenta a recusa por consulta futura | `NotFound` (404) se 0 linhas |

`IntegrityError` de uma das duas restrições (pedidos simultâneos) é convertido em `ConflictError`
pelo nome da restrição; qualquer outra `IntegrityError` é relançada.
