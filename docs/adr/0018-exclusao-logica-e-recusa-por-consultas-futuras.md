# ADR 0018 — Exclusão lógica e recusa por consultas futuras (regra para a 004)

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 003-profissionais

## Contexto
Quem deixa de atender pela Lacrei não pode aparecer para receber consultas, mas as consultas
passadas (spec 004) precisam continuar dizendo quem atendeu. O clarify decidiu pela exclusão
lógica, sem rota de reativação, e que a exclusão seja recusada com 409 enquanto houver consulta
futura ligada ao cadastro. Nesta spec ainda não existem consultas, e a constituição (P8) proíbe
código especulativo.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Exclusão física | Apaga os dados pessoais de quem saiu | Quebra o histórico de consultas (descartada no clarify) |
| `excluido_em` com data em vez de booleano | Registra quando | A spec não pede; `atualizado_em` já marca o momento |
| Manager padrão filtrando `ativo=True` | Filtro automático | Esconde inativos do admin, de migrations de dados e da chave estrangeira da 004 |
| **`ativo` interno, filtro explícito na view e atualização condicional** | Simples; dois `DELETE` simultâneos nunca dão 500 | Quem lista precisa lembrar do filtro |

## Decisão
`Profissional.ativo` (padrão `True`) nunca aparece na API. `ProfissionalViewSet.get_queryset`
filtra `ativo=True`, então lista, busca, atualização e nova exclusão tratam o inativo como
inexistente (404). `services.excluir_profissional` faz
`filter(pk=..., ativo=True).update(ativo=False, atualizado_em=agora)`; 0 linhas vira 404. As
restrições únicas só olham ativos, então o mesmo registro e e-mail podem ser usados num cadastro
novo, com outro `id`.

**Regra para a spec 004:** `excluir_profissional` é o ponto único onde a 004 acrescenta, antes da
atualização, a recusa com `ConflictError` (409) quando houver consulta futura ligada ao cadastro;
e uma consulta nova não pode apontar para cadastro inativo. Nesta spec só a docstring registra
isso; não há código para consultas.

## Do que abrimos mão
- **Dados pessoais de quem saiu ficam guardados sem prazo:** nome social, endereço e contato de
  um cadastro inativo continuam no banco indefinidamente, o que pesa contra a minimização (P5,
  LGPD). Mitigação: os dados não aparecem em nenhuma rota; melhoria registrada para definir uma
  política de retenção (por exemplo, anonimizar contato e endereço depois de N anos sem consulta).
- **Recadastro gera outro `id`:** quem volta a atender tem dois cadastros, e o histórico fica
  dividido entre eles. Mitigação: o registro profissional igual permite ligar os dois numa
  consulta manual.
- **Filtro manual:** um código novo que use `Profissional.objects` sem `ativo=True` mostraria
  inativos. Mitigação: testes de 404 e de lista sem inativos em todas as rotas.

## Quando revisitar
Quando houver política de retenção de dados definida (anonimização programada) ou pedido de
reativação de cadastro.
