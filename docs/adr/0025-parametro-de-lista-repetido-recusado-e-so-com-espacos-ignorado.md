# ADR 0025 — Parâmetro de lista repetido recusado e só com espaços ignorado

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 004-consultas (revisão do PR #5, M-019 e M-020)

## Contexto
As listas de profissionais (ADR 0019) e de consultas (ADR 0023) validam a query string com um
serializer de filtros. A revisão do PR #5 achou duas arestas comuns às duas: com o filtro
repetido (`?situacao=agendada&situacao=cancelada`), o `QueryDict` do Django entrega só o último
valor e a lista responde 200 sem aviso (M-019); e um filtro só com espaços (`?situacao=%20`)
respondia 400, enquanto o vazio (`?situacao=`) era ignorado (M-020). Na lista de profissionais,
`cidade`, `q` e `ordering` já ignoravam espaços (a regra de texto os apara), mas `profissao` não.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Manter e documentar ("vale o último valor") | Nenhuma mudança | Cliente que espera "A ou B" recebe só B, sem saber |
| Repetido como "A ou B" (`__in`) | Busca mais rica | Comportamento novo em cada filtro; `ordering` e datas não têm "ou" |
| **Repetido → 400; vazio ou só espaços → ignorado; regra única em `apps/core`** | Erro visível; as duas listas iguais; uma função só | Mais um arquivo em `apps/core` |

## Decisão
`validar_parametros_da_lista` (`apps/core/parametros.py`), chamada por `FiltroProfissionais` e
`FiltroConsultas`, olha só os parâmetros que o serializer de filtros conhece: repetido → 400
`validation_error` com `{"<parâmetro>": ["Informe este parâmetro uma única vez."]}`; valor vazio
ou só com espaços → descartado antes da validação. Parâmetros desconhecidos continuam ignorados,
mesmo repetidos.

## Do que abrimos mão
- **Sem busca "A ou B" pela repetição:** quem quiser a agenda de duas pessoas profissionais faz
  duas listas. Mitigação: a resposta 400 diz qual parâmetro foi repetido.
- **`page` e `page_size` repetidos continuam com o último valor:** são do paginador do DRF, não
  filtros. Mitigação: valores inválidos já dão 404 (página) ou o padrão (tamanho), nunca 500.
- **Espaços nunca viram filtro:** não dá para buscar `q` igual a um espaço. Mitigação: um espaço
  não identifica nenhum nome.

## Quando revisitar
Se algum cliente precisar filtrar por vários valores de uma vez: aí entra uma sintaxe explícita
(por exemplo, `?situacao=agendada,cancelada`) filtro a filtro, e a repetição continua 400.
