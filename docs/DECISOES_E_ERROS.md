# Decisões, erros e melhorias

Registro vivo do desafio. Uma entrada por decisão, erro relevante ou melhoria. IDs sequenciais por tipo: ADR-NNNN para decisões (arquivos em docs/adr/), E- para erros, M- para melhorias. Entradas novas no fim de cada seção; nunca apagar, só marcar como "Substituída por ADR-NNNN".

## Decisões (ADRs)

Cada decisão tem um arquivo próprio em `docs/adr/`. Esta tabela é o índice.

| ADR | Decisão | Do que abrimos mão (resumo) | Spec | Status |
| --- | --- | --- | --- | --- |

<!-- uma linha por ADR, na ordem de criação; ex.:
| [0001](adr/0001-autenticacao-jwt.md) | Autenticação com JWT (simplejwt) | Sem revogação de token nesta versão | 002 | aceita |
-->

## Erros encontrados

<!-- copie o bloco abaixo para cada erro relevante -->

### E-001 — <título curto do problema>
- **Data / spec:** AAAA-MM-DD · NNN
- **Sintoma:** o que apareceu (mensagem, teste falhando, comportamento).
- **Causa raiz:** por que aconteceu.
- **Correção:** o que foi feito (link do commit ou PR).
- **Como evitar:** teste, regra de lint ou mudança no AGENTS.md adicionada.
- **Origem:** humano · Claude Code · Codex · ambiente

## Melhorias propostas

| ID | Melhoria | Motivo | Esforço (P/M/G) | Prioridade |
| --- | --- | --- | --- | --- |
| M-001 | Revogação de refresh token (blacklist) | Logout real e resposta a vazamento | P | Alta |
| M-002 | Duração de consulta com bloqueio de sobreposição | Hoje só o mesmo horário exato é bloqueado | M | Média |

## Dependências adicionadas

| Pacote | Versão | Para quê | Spec |
| --- | --- | --- | --- |

## Uso de IA

<!-- o que cada agente fez, onde o humano corrigiu ou decidiu diferente -->
