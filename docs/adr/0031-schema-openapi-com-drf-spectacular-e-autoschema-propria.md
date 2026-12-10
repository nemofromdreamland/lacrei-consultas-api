# ADR 0031 — Schema OpenAPI com drf-spectacular, envelope de erro por AutoSchema própria e teste de cobertura de rotas

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs (fecha M-004, M-009, M-011 e M-016)

## Contexto
A partir da 005, a constituição exige um schema OpenAPI gerado do código, com todos os endpoints e
respostas de erro (P7, seção Vigência). Até aqui, os contratos viviam só em
`specs/00N-*/contracts/`: health e erros da 001 (M-004), token, 401 e 429 da 002 (M-009),
profissionais e o 409 da 003 (M-011), consultas, os motivos do 409 e o 400 de parâmetro repetido
da 004 (M-016). Toda resposta de erro usa o envelope da 001, que o gerador não conhece. O projeto
usa DRF 3.18.3 e simplejwt 5.5.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Schema nativo do DRF | Sem dependência | Em depreciação; o próprio DRF recomenda o drf-spectacular |
| `drf-yasg` | Conhecido | OpenAPI 2; não é o substituto que o DRF recomenda |
| Schema escrito à mão | Controle total | Contra a P7 (gerado do código); envelhece sem aviso |
| Gancho de pós-processamento para os erros | Sem subclasse | Recebe o schema pronto, sem a view: não sabe quem exige token |
| **drf-spectacular 0.30 com `AutoSchemaLacrei`** | Gerado do código; suporte ao simplejwt; `--fail-on-warn` para a CI | Dependência nova, com DRF 3.18 fora da lista oficial |

## Decisão
`drf-spectacular ~0.30.0` com `DEFAULT_SCHEMA_CLASS = "apps.core.schema.AutoSchemaLacrei"`. A
classe chama o `get_operation` original e acrescenta, só onde a view não declarou, as respostas
no componente `ErroEnvelope`: 400 com corpo ou em lista com filtros; 401 com autenticação e
permissão que não é `AllowAny`; 404 com `{id}` ou em lista paginada; 415 com corpo; 429 com
limite; 500 sempre. O 405 fica na descrição geral (o OpenAPI só lista métodos que existem). À mão,
com `@extend_schema`: health (200 e 503 com o corpo de saúde, sem envelope), rotas de token
(serializers próprios de documentação, porque o suporte ao simplejwt não reconhece subclasses),
filtros das listas, 400 de parâmetro repetido e os 409 com os `details` de cada motivo, com as
mensagens importadas das constantes dos serviços. `ENUM_NAME_OVERRIDES` junta o enum de
`status` e `database` do health. A CI roda `spectacular --validate --fail-on-warn` no job `lint`;
16 testes em `apps/core/tests/test_schema.py` reprovam rota sob `/api/v1/` ausente ou com outros
métodos, operação protegida sem 401, operação sem 500, erro fora do envelope e enum de `code`
diferente de `MENSAGENS`.

## Do que abrimos mão
- **Dependência nova, com DRF 3.18 fora da lista oficial do 0.30:** 8 pacotes transitivos
  (`docs/DECISOES_E_ERROS.md`). Mitigação: a T001 gerou o schema antes de tudo (só um erro do
  gerador, já tratado); a CI com `--fail-on-warn` pega quebra numa atualização.
- **Exemplos e motivos do 409 escritos à mão podem envelhecer onde o teste não alcança:** o
  teste confere rotas, métodos, códigos de status e o enum de `code`, não cada frase. Mitigação:
  as mensagens vêm das constantes, então mudar uma muda o exemplo.
- **O 405 só na descrição geral:** quem lê uma operação não vê o 405 nela. Mitigação: a descrição
  geral diz o código e o envelope.
- **Uma subclasse do gerador a manter:** depende de `get_operation`, `_is_list_view` e
  `_get_paginator` do drf-spectacular. Mitigação: os testes quebram se uma atualização mudar isso.

## Quando revisitar
Se o drf-spectacular parar de acompanhar o DRF, se o DRF ganhar schema próprio mantido de novo,
ou se o projeto passar a gerar clientes a partir do schema (aí os exemplos merecem teste de
contrato contra respostas reais).
