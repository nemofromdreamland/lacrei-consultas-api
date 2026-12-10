# ADR 0020 — Consulta com nome social da pessoa atendida, duração e fim guardado

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 004-consultas

## Contexto
A spec 004 cria a consulta: um horário marcado com uma pessoa profissional do cadastro da 003.
São dados de saúde, então a constituição (P5, LGPD) pede só o necessário. O clarify fechou a
melhoria M-002: duração em minutos (15 a 240, padrão 50) e bloqueio de horários sobrepostos, o
que exige comparar intervalos `[inicio, fim)` a cada agendamento. Dois fatos medidos pesaram: o
PostgreSQL recusa coluna gerada com `timestamptz + interval` (a expressão não é imutável), e o
`DateTimeField` do DRF já interpreta data sem fuso no horário de Brasília e responde com `-03:00`.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Guardar só `inicio` e `duracao_minutos`, calcular o fim em cada busca | Nenhum dado redundante | Aritmética de intervalo em toda busca de sobreposição, sem índice |
| Coluna gerada pelo banco (`GeneratedField`) | Fim sempre certo, mesmo fora do serviço | O PostgreSQL recusa (`timestamptz + interval` é só estável) |
| Cadastro separado de pessoas atendidas | Reaproveitar dados entre consultas | Mais dado pessoal guardado; descartado no clarify |
| **`fim` gravado pelo serviço + restrição `fim > inicio`; só o nome social da pessoa atendida** | Busca de sobreposição simples e indexada; dado mínimo | O fim depende de todo gravador passar pelo serviço |

## Decisão
`apps/consultas/models.py`: `Consulta` com `id` UUID4, `profissional` (chave estrangeira
`PROTECT`), `inicio`, `duracao_minutos` (padrão 50, restrição 15–240 no banco), `fim`,
`nome_social_pessoa_atendida` (até 120, `SanitizedCharField`), `situacao` e datas de controle;
índices `(profissional_id, inicio)` e `(inicio)`. `services.py` recalcula `fim` sempre que
`inicio` ou `duracao_minutos` mudam. No serializer, `profissional` é um `UUIDField` simples com a
mesma mensagem para formato inválido, inexistente e inativo ("Pessoa profissional não encontrada
ou inativa."); a existência é conferida pelo serviço, já com a trava do ADR 0021. Datas sem fuso
valem como horário de Brasília (comportamento padrão do DRF, sem formato próprio).

## Do que abrimos mão
- **Sem contato da pessoa atendida:** a API não tem como avisar de remarcação ou cancelamento.
  Mitigação: o aviso fica com a equipe, fora da API; um campo de contato exige nova spec e
  avaliação de LGPD.
- **`fim` pode divergir se alguém gravar fora do serviço** (shell, migration de dados): a
  restrição do banco só pega `fim <= inicio`, não um fim errado mas posterior. Mitigação: o serviço
  é o único caminho da API; os testes conferem o fim em criar, remarcar e `PUT` sem duração.
- **Sem duração por tipo de atendimento:** a duração é livre entre 15 e 240 min, padrão 50 para
  qualquer profissão. Mitigação: quem agenda informa a duração; tabela por profissão fica para
  quando houver pedido.
- **Nome social da pessoa atendida guardado sem prazo:** retenção fica como melhoria (M-015).

## Quando revisitar
Se a 006 (cobrança) ou um pedido da equipe exigir mais dados da pessoa atendida, ou se outro
caminho de gravação (importação em lote, por exemplo) aparecer: aí o fim passa a ser conferido no
banco por gatilho ou a restrição de exclusão da M-014.
