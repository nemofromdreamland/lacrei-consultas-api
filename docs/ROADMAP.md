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
| 007-entrega | Documentação que o desafio exige: Uso de IA, rollback e decisões no README, LGPD, arquitetura e ambientes | a fazer | `007-entrega` |

Status possíveis: a fazer · em especificação · em implementação · em revisão · concluída.
Regra: só uma spec fica "em implementação" por vez.

Quem muda o status, sempre na branch da spec (nunca commit direto na `main` para isso):
- "em especificação": quem roda o `/speckit-specify`.
- "em implementação": ao começar o `/speckit-implement`.
- "em revisão": ao abrir o PR.
- "concluída": no último commit da branch, antes do merge.

## Escopo da 007-entrega (entrada para o `/speckit-specify`)

Origem: a versão do desafio publicada no Notion da Lacrei Saúde e conferida em 14/12/2026. A
pessoa responsável se candidata à trilha de **Voluntariado (Desenvolvimento Back-end)**, não à de
Tech Lead. A entrega vence em **18/12/2026, 23h59 (Brasília)**. Depois da 006 (PR #9), todo o
código pedido pelo desafio, obrigatório e bônus, está na `main` e em produção. Faltam itens de
documentação, alguns obrigatórios. Esta spec **não muda código da aplicação**; ao rodar o
`/speckit-specify`, use o nome curto `entrega` para a pasta ser `specs/007-entrega/`, igual à
branch.

**Obrigatórios pelo desafio** (critério "README completo + rollback"):

1. **Seção "Uso de IA e Refatoração" no README**, curta. O desafio pede: onde a IA foi usada
   (Claude Code, Codex, Spec Kit), quais falhas ela gerou (ex.: segurança, modelagem, testes ou
   tipagem), como o resultado foi refatorado, e a garantia de que nenhum token, credencial ou dado
   pessoal real entrou nos prompts (LGPD). As falhas vêm do que já está registrado (erros E-0xx de
   `docs/DECISOES_E_ERROS.md`, handoffs e revisões dos PRs), com exemplos concretos. O texto é o
   relato da pessoa responsável: o agente levanta os fatos, ela confere e acrescenta onde decidiu
   diferente da IA. A seção vazia "Uso de IA" de `docs/DECISOES_E_ERROS.md` é preenchida ou passa
   a apontar para o README.
2. **Fluxo de rollback dentro do README**: o desafio pede o fluxo "no README", e hoje há só um
   link. Basta um resumo dos caminhos (revert pela CI, rollback pelo painel do Render, restauração
   do banco no Neon, regra de migrations que torna o revert seguro), com link para
   `docs/ROLLBACK.md`.
3. **Seção "Decisões técnicas" no README**: as decisões principais, uma linha de motivo cada,
   com link para o ADR.
4. **Testes com APITestCase no README**: dizer que os testes usam `APITestCase` e como rodar os de
   uma app.

**Opcionais incluídos nesta spec:**

5. **Ambientes**: documentar como seriam staging e produção separados. Hoje só existe produção, e
   as settings já aceitam `APP_ENV=staging`. O desafio aceita "como seria (ou foi)". Um staging
   de verdade (segundo serviço no Render + branch do banco no Neon + job na CI) fica fora e vira
   melhoria, salvo decisão diferente no `/speckit-clarify`.
6. **LGPD**: reunir num só lugar o que já é feito (nome social, dados mínimos, CPF/CNPJ que nunca
   é guardado, logs sem dados pessoais, exclusão lógica) e dizer com franqueza o que não é feito.
7. **`docs/ARQUITETURA.md`**: previsto na estrutura do `AGENTS.md`, ainda não existe. Apps e
   responsabilidades, o caminho de uma requisição (middlewares, autenticação, envelope de erro) e
   o fluxo da cobrança com o webhook da Asaas.

**Descartado:** a antiga `007-demo-estatica` (página estática que provaria o CORS). O desafio
não pede, e o CORS já tem testes e exemplo `curl` no README.

**Fora do código, depois do merge** (a pessoa responsável faz): enviar o e-mail de entrega para o
endereço indicado no desafio, com a trilha no assunto, o link do repositório público, o link do
deploy e o texto sobre a motivação.
