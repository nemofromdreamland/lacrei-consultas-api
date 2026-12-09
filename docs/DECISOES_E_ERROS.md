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

## Emendas da constituição

Toda mudança em `.specify/memory/constitution.md` ganha uma linha aqui, como exige a seção
Governance da constituição. Versão semântica: MAJOR remove ou redefine princípio; MINOR adiciona
princípio ou seção ou amplia regra; PATCH só esclarece redação.

| Versão | Data | Mudança | Justificativa |
| --- | --- | --- | --- |
| 1.0.0 | 2026-12-08 | Ratificação: princípios P1–P8, Restrições de Produção, Fluxo de Desenvolvimento e Governance. | Ponto de partida do projeto. |
| 1.1.0 | 2026-12-08 | P4: 503 entra na lista de status semânticos, e o endpoint de saúde com o banco indisponível responde 503 com o próprio corpo de saúde (`status`, `database`, `environment`, `version`), única exceção ao envelope de erro. Nova seção Vigência: `check --deploy` sem alertas vale a partir da spec 002; o schema OpenAPI de P7 vale a partir da spec 005, que documenta também o health e os erros da 001. | A spec 001 decidiu que o health responde 503 com o corpo de saúde, o que a 1.0.0 não permitia (achado C1 do `/speckit-analyze`). As duas regras adiadas dependem de CI de segurança (002) e de ambiente de produção (005), que ainda não existem; a vigência explícita substitui o "adiado por decisão" do plano (achado H1). |

## Uso de IA

<!-- o que cada agente fez, onde o humano corrigiu ou decidiu diferente -->
