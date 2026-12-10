# Data Model: Agendamento de consultas e busca por profissional

Uma tabela nova, `consultas_consulta` (nome padrão do Django para o modelo `Consulta` da app
`consultas`). Migration inicial `apps/consultas/migrations/0001_initial.py`, gerada por
`makemigrations`, dependente de `profissionais.0001_initial`. Nenhuma migration nova em
`profissionais`. Decisões em [research.md](research.md) (R1 a R3, R9).

## Consulta

| Campo | Tipo no banco | Nulo | Padrão | API | Regra |
| --- | --- | --- | --- | --- | --- |
| `id` | `uuid` (PK) | não | `uuid4()` | leitura | gerado pelo serviço (FR-003) |
| `profissional` | `uuid` (FK → `profissionais_profissional.id`, `PROTECT`) | não | — | escrita como `profissional` (UUID); leitura como `profissional` (UUID) e `profissional_nome_social` | obrigatório; cadastro ativo ao agendar ou remarcar (FR-007) |
| `inicio` | `timestamptz` | não | — | leitura e escrita | obrigatório; `agora + 1 min` até `agora + 365 dias` (FR-006) |
| `duracao_minutos` | `smallint` | não | `50` | leitura e escrita | opcional; inteiro de 15 a 240 (FR-004) |
| `fim` | `timestamptz` | não | — | leitura | `inicio + duracao_minutos`, recalculado pelo serviço |
| `nome_social_pessoa_atendida` | `varchar(120)` | não | — | leitura e escrita | obrigatório; regra de texto (FR-005) |
| `situacao` | `varchar(10)` | não | `agendada` | leitura | `agendada` ou `cancelada`; só o cancelamento muda (FR-010) |
| `criado_em` | `timestamptz` | não | `auto_now_add` | leitura | — |
| `atualizado_em` | `timestamptz` | não | `auto_now` | leitura | também atualizado pelo cancelamento |

"Regra de texto" é o `SanitizedCharField` da spec 002. Não existe nome civil, documento, contato
nem texto livre sobre o atendimento (constituição P5, clarify).

### `SituacaoConsulta` (TextChoices)

| Código (guardado e devolvido) | Rótulo (só no código) |
| --- | --- |
| `agendada` | Agendada |
| `cancelada` | Cancelada |

### Restrições e índices no banco

| Nome | Tipo | Expressão | Para quê |
| --- | --- | --- | --- |
| `consulta_duracao_entre_15_e_240` | `CheckConstraint` | `15 <= duracao_minutos <= 240` | última barreira para a faixa de FR-004 |
| `consulta_fim_depois_do_inicio` | `CheckConstraint` | `fim > inicio` | pega `fim` não recalculado |
| `consulta_prof_inicio_idx` | índice | `(profissional_id, inicio)` | sobreposição, exclusão de profissional e lista por profissional |
| `consulta_inicio_idx` | índice | `(inicio)` | lista sem filtro, em ordem de início |

A sobreposição **não** é uma restrição do banco nesta spec: é garantida pela trava na linha da
pessoa profissional ([R2](research.md#r2-sobreposição-e-exclusão-serializadas-por-trava-na-pessoa-profissional-adr)).
Sem `Meta.ordering`: a ordem é da lista ([contracts/consultas.md](contracts/consultas.md#lista)).

### Relação com `Profissional` (spec 003)

- `related_name="consultas"`. Nenhum campo novo em `Profissional`.
- `PROTECT`: um apagamento físico de profissional com consultas é recusado pelo banco. A API nunca
  apaga profissionais (exclusão lógica, ADR 0018).
- Um cadastro inativo continua ligado às consultas passadas e canceladas, que continuam mostrando
  o identificador e o nome social dele.

## Ciclo de vida

```text
            POST (201)                PUT / PATCH (200, só antes do início)
  (nada) ─────────────► agendada ◄──────────────┘
                           │
                           │ DELETE (204, só antes do início)
                           ▼
                       cancelada ── PUT / PATCH / DELETE ──► 409

  agendada com inicio <= agora (em andamento ou passada) ── PUT / PATCH / DELETE ──► 409
```

- Não existe transição de `cancelada` para `agendada`: agenda-se uma consulta nova.
- Não existe situação "realizada": uma consulta `agendada` cujo `fim` passou aconteceu.
- Busca (`GET /consultas/<id>/`) responde 200 em qualquer situação.

## Momentos que importam (com `agora` = momento do pedido)

| Pergunta | Regra | Uso |
| --- | --- | --- |
| Início aceitável? | `agora + 1 min <= inicio <= agora + 365 dias` | agendar; remarcar quando o início ou a pessoa profissional muda (ADR 0024) |
| Consulta alterável? | `situacao = agendada` e `inicio > agora` | remarcar, corrigir, cancelar |
| Impede exclusão da pessoa profissional? | `situacao = agendada` e `fim > agora` | `excluir_profissional` |
| Ocupa a agenda? | `situacao = agendada` | sobreposição |
| Sobrepõe? | mesma pessoa profissional e `inicio < fim_novo` e `fim > inicio_novo` | agendar, remarcar (sem contar a própria) |

## Camada de serviços (`apps/consultas/services.py`)

Funções com type hints (P1), testáveis sem HTTP (FR-019). `agora` tem padrão `timezone.now()`.

| Função | Faz | Erros |
| --- | --- | --- |
| `validar_inicio(inicio, agora=None) -> None` | Confere a janela de FR-006 | `ValidationError` `inicio` (400) |
| `agendar_consulta(dados, agora=None) -> Consulta` | `atomic` → trava a pessoa profissional ativa → janela → sobreposição → calcula `fim` → grava | `ValidationError` `profissional` ou `inicio` (400); `ConflictError` `inicio` (409) |
| `remarcar_consulta(consulta_id, dados, agora=None) -> Consulta` | `atomic` → trava a consulta (sem `select_related`) → alterável? → trava a pessoa profissional de destino ativa → janela se o início ou a pessoa profissional mudou → sobreposição sem contar a própria → recalcula `fim` → grava só os campos mudados | `NotFound` (404); `ConflictError` estado (409); `ValidationError` (400); `ConflictError` `inicio` (409) |
| `cancelar_consulta(consulta_id, agora=None) -> None` | `atomic` → trava a consulta → alterável? → `situacao = cancelada` | `NotFound` (404); `ConflictError` estado (409) |
| `tem_consulta_que_impede_exclusao(profissional_id, agora=None) -> bool` | Existe consulta `agendada` com `fim > agora`? | — |

### Mudança em `apps/profissionais/services.py` (spec 003)

| Função | Antes (003) | Agora (004) |
| --- | --- | --- |
| `excluir_profissional(profissional_id) -> None` | atualização condicional `ativo=True → False`; 0 linhas → 404 | `atomic` → trava o cadastro ativo (nenhum → 404) → `tem_consulta_que_impede_exclusao` → 409 → senão `ativo=False` |

A assinatura não muda; a view de profissionais não muda.
