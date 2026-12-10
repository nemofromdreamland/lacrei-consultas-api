# ADR 0021 — Sobreposição e exclusão serializadas por trava na pessoa profissional

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 004-consultas

## Contexto
Duas regras da spec 004 precisam valer com pedidos simultâneos: duas consultas agendadas da mesma
pessoa profissional não se sobrepõem (FR-008, SC-004), e um agendamento e uma exclusão do cadastro
ao mesmo tempo não deixam consulta futura em cadastro inativo (FR-016, SC-005). Conferir antes de
gravar não basta: dois pedidos podem passar juntos pela conferência. O banco roda no nível de
isolamento padrão do PostgreSQL (*read committed*) e a constituição pede só ORM e nenhuma
dependência sem necessidade (P3, P8).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Restrição de exclusão (`ExclusionConstraint` com `tstzrange` e `btree_gist`) | Sobreposição garantida pelo banco, mesmo fora do serviço | Extensão por migration e `django.contrib.postgres`; não resolve agendamento × exclusão |
| Isolamento *serializable* em toda a API | Corridas detectadas pelo banco | Muda todas as rotas; exige repetir transações que falham |
| Trava só na aplicação (`threading.Lock`) | Simples | Não protege nada com mais de um worker |
| **`select_for_update()` na linha da pessoa profissional** | Uma trava resolve as duas corridas; só ORM; sem extensão | A regra de sobreposição depende de o gravador passar pelo serviço |

## Decisão
`agendar_consulta`, `remarcar_consulta` (`apps/consultas/services.py`) e `excluir_profissional`
(`apps/profissionais/services.py`) travam, dentro de `transaction.atomic()`, a linha da pessoa
profissional com `Profissional.objects.select_for_update().filter(pk=..., ativo=True)`. Depois da
espera, o PostgreSQL reavalia `ativo=True` na versão nova da linha: quem perdeu a corrida vê a
consulta nova (409) ou o cadastro já inativo (400). **Ordem das travas**: agendar e excluir travam
só a pessoa profissional; remarcar trava a consulta e depois só a pessoa profissional de destino;
cancelar trava só a consulta. Nenhum caminho trava duas pessoas profissionais nem uma pessoa
profissional antes de uma consulta, então não há impasse. A releitura travada da consulta não
usa `select_related` (o `FOR UPDATE` sem `OF` travaria também a pessoa profissional). A exclusão
pergunta a `tem_consulta_que_impede_exclusao` (app consultas) se há consulta agendada com
`fim > agora`. Provado por `apps/consultas/tests/test_concorrencia.py` com 2 threads reais.

## Do que abrimos mão
- **O banco não garante a sobreposição sozinho:** um `INSERT` feito fora do serviço (shell,
  migration de dados) pode sobrepor. Mitigação: o serviço é o único caminho da API; a restrição de
  exclusão fica como segunda garantia (M-014).
- **Agendamentos da mesma pessoa profissional esperam um pelo outro:** a trava dura a transação
  (poucos milissegundos: 1 leitura de cadastro, 1 `EXISTS` indexado e 1 `INSERT`). Pessoas
  profissionais diferentes não se esperam.
- **`profissionais.services` passa a depender de `consultas.services`:** a regra sobre consultas
  fica na app de consultas, e a de profissionais chama uma função dela. Mitigação: sem ciclo de
  importação (o modelo de profissionais não importa serviços).

## Quando revisitar
Se surgir um caminho de gravação fora do serviço (importação em lote, outra aplicação no mesmo
banco) ou espera visível na trava com muitos agendamentos simultâneos da mesma pessoa
profissional: aí entra a restrição de exclusão com `btree_gist` (M-014).
