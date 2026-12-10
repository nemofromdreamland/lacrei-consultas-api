# ADR 0023 — Busca por profissional como filtro da lista, com histórico de cadastros inativos

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 004-consultas

## Contexto
O desafio pede a busca de consultas por profissional. A equipe precisa ver a agenda de uma pessoa
profissional num período, inclusive o histórico de quem já saiu (cadastro inativo, ADR 0018). A
lista de profissionais da 003 já tem paginação e filtros validados por serializer, sem
`django-filter` (ADR 0019). Um fato medido pesou: `UUIDField` e `DateField` do DRF recusam texto
vazio com 400, mas a spec manda ignorar parâmetro vazio (`?situacao=`).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Rota aninhada `/profissionais/<id>/consultas/` | URL expressiva | Segunda rota de lista; a de profissionais responde 404 para inativo, e o histórico sumiria |
| `django-filter` | Filtros declarativos | Dependência nova para 4 filtros (P8), como na 003 |
| `profissional` inexistente → 404 | Diz que o cadastro não existe | Revela quais identificadores existem; contradiz "inativo mostra o histórico" |
| **Filtro `profissional` na lista, validado por serializer, só na ação `list`** | Uma lista só, combinável com período e situação; mesmo padrão da 003 | Identificador inexistente não dá erro |

## Decisão
`FiltroConsultas` (`apps/consultas/filtros.py`) valida a query string com
`FiltrosConsultasSerializer`: `profissional` (UUID), `inicio_de` e `inicio_ate` (datas
`AAAA-MM-DD`), `situacao` (`agendada` ou `cancelada`) e `ordering` (`inicio`, `criado_em`,
`atualizado_em`, com `-`); `inicio_de` depois de `inicio_ate` → 400. Parâmetros vazios são
descartados antes da validação (refinado pelo ADR 0025: também os só com espaços; repetido →
400). `profissional` filtra por `profissional_id` sem olhar `ativo`
(histórico visível; inexistente → lista vazia). O período vai de 00:00 de `inicio_de` até antes de
00:00 do dia seguinte a `inicio_ate`, no horário de Brasília. Ordem padrão `inicio`, sempre
terminando em `id`; paginação `PaginacaoPadrao` (20, até 100); `select_related` da pessoa
profissional, sem uma consulta ao banco por linha. O filtro só age na ação `list`.

## Do que abrimos mão
- **Sem rota aninhada:** quem procura `/profissionais/<id>/consultas/` encontra 404. Mitigação: o
  README e o contrato mostram `?profissional=<id>`.
- **Identificador inexistente não dá 404:** um erro de digitação devolve lista vazia, igual a uma
  pessoa profissional sem consultas. Mitigação: o identificador vem da lista de profissionais; em
  troca, a resposta não revela quais cadastros existem.
- **`COUNT(*)` por página:** como na 003. Mitigação: índice `(profissional_id, inicio)` e escala
  esperada de milhares a dezenas de milhares de consultas.
- **Período só por datas inteiras:** não dá para pedir "das 14h às 18h". Mitigação: a resposta
  traz `inicio` e `fim` para recorte no cliente.

## Quando revisitar
Se a lista passar de centenas de milhares de consultas (paginação por cursor) ou se a equipe
precisar de busca por hora ou por vários cadastros de uma vez.
