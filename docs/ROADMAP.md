# Roadmap

Ordem de execução das specs. Atualize o status conforme as regras abaixo.

| Spec | Objetivo | Status | Branch / PR |
| --- | --- | --- | --- |
| 001-fundacao | Projeto, Docker, health, erros JSON, CI mínima (lint, testes e build) | concluída | `001-fundacao` · [PR #2](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/2) |
| 002-seguranca-auth-logs | JWT, CORS, sanitização, throttling, logs | concluída | `002-seguranca-auth-logs` · [PR #3](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/3) |
| 003-profissionais | CRUD de profissionais | concluída | `003-profissionais` · [PR #4](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/4) |
| 004-consultas | CRUD de consultas e busca por profissional | concluída | `004-consultas` · [PR #5](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/5) |
| 005-cicd-docs | Build, deploy Render + Neon, Swagger, rollback, README | concluída | `005-cicd-docs` · [PR #6](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/6) |
| 006-asaas-mock | Cobrança com split: mock e sandbox | concluída | `006-asaas-mock` · [PR #9](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/9) |
| 007-entrega | Documentação que o desafio exige: Uso de IA, rollback e decisões no README, LGPD, arquitetura e ambientes | concluída | `007-entrega` · [PR #11](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/11) |
| 008-revisao-curta | Revisão final antes da entrega, versão curta e só de documentação (sem Spec Kit): "Teste em 2 minutos" no README, M-046 e este roadmap; fora do repositório, conta de avaliação e dados fictícios em produção | concluída | `008-revisao-curta` · [PR #15](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/15) |

Status possíveis: a fazer · em especificação · em implementação · em revisão · concluída.
Regra: só uma spec fica "em implementação" por vez.

Quem muda o status, sempre na branch da spec (nunca commit direto na `main` para isso):
- "em especificação": quem roda o `/speckit-specify`.
- "em implementação": ao começar o `/speckit-implement`.
- "em revisão": ao abrir o PR.
- "concluída": no último commit da branch, antes do merge.

## Depois da entrega

A 008 completa (`specs/008-revisao-final/escopo.md`, na branch `008-revisao-final`) foi reduzida
à versão curta acima: o escopo inteiro levaria de 2,5 a 3,5 dias, e a entrega vence em
18/12/2026. A revisão contra o desafio, o teste do fluxo completo em produção e a varredura de
segredos no histórico do Git foram feitos em 17/12/2026, sem achado crítico.

1. **Congelamento durante a avaliação (21 a 31/12/2026).** Nada de merge na `main` (cada merge
   publica em produção), salvo correção indispensável, pelo fluxo normal e com o health conferido
   depois. Conferir de tempos em tempos que o serviço no Render e o banco no Neon continuam de pé.
2. **Conta de avaliação.** Conta comum `avaliacao` em produção, criada para quem avalia; a senha
   foi só no e-mail. Desativar (`is_active=False`) a partir de 01/01/2027.
3. **Dados fictícios em produção.** 4 pessoas profissionais (e-mails `@example.com`, registros
   `DEMO-*`) com 2 consultas futuras cada, cadastrados pela API em 17/12/2026.
4. **Backlog sem prazo** (só se o projeto continuar), da 008 completa: triagem das melhorias
   M-001 a M-046 de `docs/DECISOES_E_ERROS.md`; autorização por papel (M-046); endereço real de
   quem chama no Render para os limites (M-030); comando de dados de demonstração com testes;
   job manual na CI para a conta de avaliação; staging de verdade (M-045).
