# Roadmap

Ordem de execução das specs. Atualize o status conforme as regras abaixo.

| Spec | Objetivo | Status | Branch / PR |
| --- | --- | --- | --- |
| 001-fundacao | Projeto, Docker, health, erros JSON, CI mínima (lint, testes e build) | concluída | `001-fundacao` · [PR #2](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/2) |
| 002-seguranca-auth-logs | JWT, CORS, sanitização, throttling, logs | concluída | `002-seguranca-auth-logs` · [PR #3](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/3) |
| 003-profissionais | CRUD de profissionais | concluída | `003-profissionais` · [PR #4](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/4) |
| 004-consultas | CRUD de consultas e busca por profissional | concluída | `004-consultas` · [PR #5](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/5) |
| 005-cicd-docs | Build, deploy Render + Neon, Swagger, rollback, README | concluída | `005-cicd-docs` · [PR #6](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/6) |
| 006-asaas-mock | Cobrança com split: mock e sandbox | em revisão | `006-asaas-mock` · [PR #9](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/9) |
| 007-demo-estatica (opcional) | Página estática que prova o CORS | a fazer | |

Status possíveis: a fazer · em especificação · em implementação · em revisão · concluída.
Regra: só uma spec fica "em implementação" por vez.

Quem muda o status, sempre na branch da spec (nunca commit direto na `main` para isso):
- "em especificação": quem roda o `/speckit-specify`.
- "em implementação": ao começar o `/speckit-implement`.
- "em revisão": ao abrir o PR.
- "concluída": no último commit da branch, antes do merge.
