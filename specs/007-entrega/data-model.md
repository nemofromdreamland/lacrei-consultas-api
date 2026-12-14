# Data Model: Documentação de entrega do desafio (spec 007)

Esta spec não cria tabela, campo nem migration. O "modelo" abaixo descreve as peças de
documentação e como elas se ligam, para que as tarefas e a conferência do `/speckit-converge`
tenham critérios objetivos.

## Seção de documentação

Um trecho do README ou de um arquivo de `docs/` que atende um item do escopo.

| Atributo | Regra |
| --- | --- |
| Item do escopo | 1 a 7 da seção "Escopo da 007-entrega" do `docs/ROADMAP.md` |
| Arquivo e título | como em [contracts/readme.md](contracts/readme.md) e [contracts/docs.md](contracts/docs.md) |
| Tamanho | limite do contrato (por exemplo, até cerca de 20 linhas para LGPD e ambientes) |
| Fontes citadas | toda afirmação de fato tem link ou identificador de fonte registrada (FR-005, FR-019) |
| Revisão | só a seção "Uso de IA e Refatoração" exige revisão registrada da pessoa responsável (FR-006) |

| Item | Seção | Arquivo | Requisitos |
| --- | --- | --- | --- |
| 1 | Uso de IA e Refatoração | README; `docs/DECISOES_E_ERROS.md` aponta para ela | FR-004 a FR-008 |
| 2 | Rollback (subseção de "Deploy e produção") | README | FR-009 |
| 3 | Decisões técnicas | README | FR-010 |
| 4 | Testes, cobertura e lint (acréscimo) | README | FR-011 |
| 5 | Ambientes | README; ADR 0040; M-045 | FR-012, FR-013 |
| 6 | LGPD e dados pessoais | README | FR-014, FR-015 |
| 7 | Arquitetura | `docs/ARQUITETURA.md`; link no README | FR-016, FR-017 |
| — | Para quem avalia | README (topo) | SC-001 |

## Fonte registrada

Um fato já escrito no repositório ou no GitHub.

| Atributo | Valores |
| --- | --- |
| Tipo | E-0xx, M-0xx, ADR, `handoff.md`, descrição de PR, comentário de PR, `docs/ROLLBACK.md` |
| Identificador | `E-029`, `PR #9`, `ADR 0037`, `handoff da 006` |
| Origem (só E-0xx) | agente (Claude Code ou Codex), pessoa responsável, ambiente, plataforma, dependência, ou combinação |
| Link | relativo ao repositório (arquivo e, se houver, âncora) ou URL do PR |

## Falha da IA

Subconjunto das fontes registradas usado na seção de IA.

| Atributo | Regra |
| --- | --- |
| Entra | E-0xx cuja origem cita um agente, sozinho ou com outra origem; achado aceito de `/code-review` ou `/speckit-analyze` (FR-005) |
| Fica fora | origem só no ambiente, na plataforma ou numa dependência (E-003, E-013, E-016, E-022) |
| Categoria | segurança, modelagem, testes, tipagem (as do desafio) ou outra |
| Correção | como foi refatorado, tirado do campo "Correção" do E-0xx ou do achado |
| Cobertura mínima | um caso por categoria do desafio que tenha registro; em 14/12/2026 as quatro têm ([R1](research.md#r1-fontes-da-seção-uso-de-ia-e-refatoração)) |

## Estados da seção "Uso de IA e Refatoração"

```text
rascunho do agente ──(entregue à pessoa responsável)──▶ em revisão ──(ela confere e acrescenta)──▶ revisada
```

A tarefa só é marcada como concluída em "revisada", com data e resumo da revisão no
`handoff.md` da 007 e na descrição do PR (FR-006, [R10](research.md#r10-registro-da-revisão-da-pessoa-responsável)).
