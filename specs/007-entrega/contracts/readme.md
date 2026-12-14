# Contrato: seções do README (spec 007)

Estrutura obrigatória de cada trecho novo ou alterado do `README.md`. Os títulos são exatos (as
âncoras do bloco "Para quem avalia" dependem deles). Nenhuma outra seção existente é reescrita.
Ordem no arquivo: [research.md R3](../research.md#r3-lugar-das-seções-novas-no-readme).

## Bloco "Para quem avalia" (novo, logo depois da tabela de endereços)

- Título `## Para quem avalia`, de 5 a 8 linhas.
- Uma linha por item, com link-âncora: Uso de IA e Refatoração; Rollback; Decisões técnicas;
  Testes, cobertura e lint; Ambientes; LGPD e dados pessoais; `docs/ARQUITETURA.md`.
- Escrito por último, depois que os títulos estão fixos.

## "Testes, cobertura e lint" (acréscimo)

- Frase: os testes usam `rest_framework.test.APITestCase` contra PostgreSQL, em
  `apps/<app>/tests/test_*.py`, um teste por comportamento.
- O que cada endpoint cobre: caminho feliz, 400, 401, 404 e, com regra de negócio, 409 (P2).
- Comando de uma app, com exemplo: `poetry run python manage.py test apps.consultas`.
- A contagem (722 testes, 99%) só muda se a CI do PR mostrar outra.

## "Rollback" (subseção `### Rollback` de "Deploy e produção")

- Tabela com os 4 caminhos de `docs/ROLLBACK.md` (só código; com migration; dados; impedir que
  o defeito volte), uma linha de "quando usar" e uma de "como" cada.
- Números: 2 deploys anteriores pelo painel; 6 h de restauração no Neon; ensaio de 44 s com 104
  chamadas ao health, todas 200.
- A regra de migrations que torna o revert seguro, em 2 linhas.
- Uma linha para segredo exposto por engano.
- Link para [docs/ROLLBACK.md](../../../docs/ROLLBACK.md). Nada que contradiga esse arquivo.
- O item de rollback de "O que esperar do plano gratuito" passa a apontar para esta subseção.

## "Ambientes" (nova, depois de "Deploy e produção")

- Até cerca de 20 linhas.
- O que existe hoje: local (Docker Compose, `APP_ENV=development`) e produção (Render + Neon,
  `APP_ENV=production`). Frase explícita: não há staging no ar.
- O que já está pronto: as settings de produção aceitam `APP_ENV=staging`.
- Como seria: os 5 passos de [research.md R7](../research.md#r7-ambientes-e-o-staging-que-não-existe),
  em lista curta.
- Links para o ADR 0040 e para a M-045.

## "Decisões técnicas" (nova, antes de "Documentação")

- Tabela ou lista de 15 linhas: decisão, motivo em uma linha, link para o ADR
  ([research.md R4](../research.md#r4-seleção-das-decisões-técnicas)).
- Cobre as 8 áreas do FR-010.
- Link final para o índice completo em `docs/DECISOES_E_ERROS.md`.

## "LGPD e dados pessoais" (nova)

- Até cerca de 20 linhas, duas listas: "O que a API faz" e "O que ainda não faz"
  ([research.md R6](../research.md#r6-lgpd-o-que-é-feito-e-o-que-não-é)).
- Cada item com link para a fonte (ADR, constituição, M-0xx).
- Sem afirmar conformidade com a LGPD.

## "Uso de IA e Refatoração" (nova)

- No máximo cerca de uma tela (até cerca de 40 linhas), em 4 partes, nesta ordem:
  1. **Onde a IA foi usada**: Spec Kit (especificação, plano, tarefas, análise), Claude Code
     (implementação, revisão com `/code-review`, handoffs), Codex como segundo agente do
     revezamento, dito como os registros mostram ([research.md R2](../research.md#r2-participação-do-codex-e-do-spec-kit)).
  2. **Falhas que a IA gerou**: um caso por categoria do desafio (segurança, modelagem, testes,
     tipagem), com o identificador E-0xx e link; "sem caso registrado" se uma categoria ficar
     sem fonte.
  3. **Como foi refatorado**: a correção de cada caso, em uma linha; e como as falhas foram
     achadas (revisão com `/code-review`, `/speckit-analyze`, testes, quickstart).
  4. **Dados nos prompts (LGPD)**: nenhum dado pessoal real e nenhuma chave, token ou senha em
     uso exposto; E-028 em 2 ou 3 linhas (o que houve, troca imediata da senha, senha exposta sem
     validade, regra de segredo lido sem eco), com link.
- Onde a pessoa responsável decidiu diferente da IA: acrescentado por ela na revisão.
- Sem "revisado por" no texto ([research.md R10](../research.md#r10-registro-da-revisão-da-pessoa-responsável)).

## "Documentação" (acréscimo)

- Link para `docs/ARQUITETURA.md`.
- `specs/007-entrega/` na lista de specs.
- Frase de "O que esta versão entrega" não muda (a 007 não acrescenta funcionalidade).
