# Decisões, erros e melhorias

Registro vivo do desafio. Uma entrada por decisão, erro relevante ou melhoria. IDs sequenciais por tipo: ADR-NNNN para decisões (arquivos em docs/adr/), E- para erros, M- para melhorias. Entradas novas no fim de cada seção; nunca apagar, só marcar como "Substituída por ADR-NNNN".

## Decisões (ADRs)

Cada decisão tem um arquivo próprio em `docs/adr/`. Esta tabela é o índice.

| ADR | Decisão | Do que abrimos mão (resumo) | Spec | Status |
| --- | --- | --- | --- | --- |
| [0001](adr/0001-settings-por-ambiente-e-debug-desligado.md) | Settings divididas por ambiente e `DEBUG` desligado por padrão | Exceção F403/F405 do Ruff em `config/settings/*.py`; sem página de depuração por padrão | 001 | aceita |
| [0002](adr/0002-variaveis-de-ambiente-com-leitor-proprio.md) | Configuração por variáveis de ambiente com leitor próprio de `.env` | Formato de `.env` simplificado (sem aspas, `export` ou interpolação); código próprio a manter | 001 | aceita |
| [0003](adr/0003-codigos-de-ambiente-e-versao-no-build.md) | Códigos de ambiente (`APP_ENV`) e versão definida no build | Sem valor `test`; versão sempre `dev` fora da imagem | 001 | aceita |
| [0004](adr/0004-envelope-de-erro-unico.md) | Envelope de erro único para DRF e Django | Mensagens genéricas; URL sem barra final não é redirecionada | 001 | aceita |
| [0005](adr/0005-identificador-da-requisicao-uuid4.md) | Identificador da requisição com `X-Request-ID` e UUID4 | Valor do cliente pode se repetir; inválido descartado em silêncio | 001 | aceita |
| [0006](adr/0006-health-sem-sql-proprio-e-503-com-corpo-de-saude.md) | Health check sem SQL próprio e 503 com corpo de saúde | Banco que aceita conexão e não responde não é limitado a 3 s; `connect_timeout` por endereço | 001 | aceita |
| [0007](adr/0007-espera-pelo-banco-e-migrations-no-entrypoint.md) | Espera pelo banco com comando próprio e migrations no entrypoint | Migrations a cada subida; risco com mais de uma instância (revisitar na 005) | 001 | aceita |
| [0008](adr/0008-gunicorn-e-imagem-em-dois-estagios.md) | Gunicorn e imagem em dois estágios no contêiner | Workers síncronos; sem log de acesso até a 002 | 001 | aceita |
| [0009](adr/0009-postgresql-17-em-todos-os-ambientes.md) | PostgreSQL 17 em todos os ambientes, inclusive testes e CI | Testes dependem do Docker e são mais lentos que em SQLite | 001 | aceita |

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
