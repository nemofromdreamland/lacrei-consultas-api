# ADR 0019 — Lista paginada, ordenada com collation ICU e filtrada sem dependências

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 003-profissionais

## Contexto
A lista de profissionais é como a equipe escolhe quem atende uma consulta. O clarify pediu
paginação por número (20 por página, `page_size` até 100), ordem alfabética por nome social com
`ordering` escolhível (campo fora da lista = 400) e filtros `profissao`, `uf`, `cidade` e `q`.
Três fatos medidos pesaram: o banco do compose usa `en_US.utf8` com a libc do Alpine, que ordena
por byte (`Ana Bruno Zé ana carla Álvaro`); o `OrderingFilter` do DRF descarta campo inválido em
silêncio; e a constituição (P3) pede que a entrada passe por serializer.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `django-filter` + `OrderingFilter` | Filtros declarativos | Dependência nova para 4 filtros (P8); ordem inválida ignorada, sem 400 |
| `Lower("nome_social")` na ordem | Sem collation especial | Resolve caixa, não acentos (`Álvaro` depois de `Zé`) |
| Mudar a collation do banco inteiro | Ordem certa em toda consulta | Recriar o banco e mexer no compose (compartilhado) |
| **Filtro próprio validado por serializer + `Collate(..., "pt-BR-x-icu")`** | Sem dependência; 400 com o parâmetro em `details`; ordem do português | Código próprio a manter; depende de ICU no PostgreSQL |

## Decisão
`PaginacaoPadrao` (`apps/core/paginacao.py`, reutilizável pela 004) ligada na view, sem mudar as
settings. `FiltroProfissionais` (`apps/profissionais/filtros.py`) valida `request.query_params`
com `FiltrosProfissionaisSerializer`: `profissao` (`ChoiceField`), `uf` (mesmo campo do corpo),
`cidade` (`iexact`) e `q` (`icontains`, com `%` e `_` escapados pelo Django), ambos
`SanitizedCharField`; e `ordering`, com termos de `nome_social`, `criado_em` e `atualizado_em`.
`nome_social` ordena com `Collate("nome_social", "pt-BR-x-icu")` (`Álvaro ana Ana Bruno carla
Zé`), e toda ordem termina em `id`. O filtro só vale na ação `list`. **Leitura da P3 para a query
string:** filtros e ordem passam por serializer; `page` e `page_size` são convertidos para inteiro
pelo paginador do DRF e nunca usados como texto; parâmetros desconhecidos são ignorados
(refinado na 004 pelo ADR 0025: filtro repetido → 400, só com espaços → ignorado).

## Do que abrimos mão
- **`COUNT(*)` por página:** cada pedido conta todos os cadastros filtrados. Mitigação: na escala
  esperada (até poucos milhares de cadastros), é uma contagem sobre uma tabela pequena.
- **Acentos contam em `cidade` e `q`:** `Sao Paulo` não encontra `São Paulo`. Mitigação: melhoria
  registrada (busca sem acentos com `unaccent`, se pedida).
- **Dependência de ICU no PostgreSQL de produção:** sem a collation `pt-BR-x-icu`, a lista falha.
  Mitigação: a imagem `postgres:17-alpine` tem 908 collations ICU; a spec 005 confere o Neon
  antes do deploy (melhoria registrada).
- **Página fora do intervalo responde 404**, não lista vazia, como o DRF faz por padrão.
  Mitigação: `next` e `previous` dizem até onde ir.

## Quando revisitar
Se o número de cadastros passar de dezenas de milhares (paginação por cursor, sem `COUNT`) ou se a
busca precisar ignorar acentos.

**Nota de encerramento (2026-12-10, spec 005):** a collation `pt-BR-x-icu` foi conferida no Neon na criação do banco (PostgreSQL 17.12, presente) e é conferida a cada deploy pelo comando `conferir_banco`, antes do gancho do Render. Ver ADR 0026.
