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
| 007-entrega | Documentação que o desafio exige: Uso de IA, rollback e decisões no README, LGPD, arquitetura e ambientes | em revisão | `007-entrega` · [PR #11](https://github.com/nemofromdreamland/lacrei-consultas-api/pull/11) |

Status possíveis: a fazer · em especificação · em implementação · em revisão · concluída.
Regra: só uma spec fica "em implementação" por vez.

Quem muda o status, sempre na branch da spec (nunca commit direto na `main` para isso):
- "em especificação": quem roda o `/speckit-specify`.
- "em implementação": ao começar o `/speckit-implement`.
- "em revisão": ao abrir o PR.
- "concluída": no último commit da branch, antes do merge.

## Escopo da 007-entrega (entrada para o `/speckit-specify`)

Origem: a versão do desafio publicada no Notion da Lacrei Saúde e conferida em 14/12/2026. A
pessoa responsável se candidata à trilha de **Voluntariado (Desenvolvimento Back-end)**. A
entrega vence em **18/12/2026, 23h59 (Brasília)**. Depois da 006 (PR #9), todo o código pedido
pelo desafio, obrigatório e bônus, está na `main` e em produção. Faltam itens de documentação,
alguns obrigatórios. Esta spec **não muda código da aplicação**; ao rodar o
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

## Depois da 007-entrega

Passos para depois do merge da 007, em ordem. Não são spec: não mudam código. Se um deles exigir
mudança no repositório, ela entra por branch e PR, como qualquer outra.

1. **Merge e deploy.** Com a CI verde, o merge publica em produção. Conferir que o `version` de
   `GET /api/v1/health/` em produção é o commit do merge.
2. **Verificação como quem avalia.** Clonar o repositório público numa pasta nova e seguir o
   README ao pé da letra: `cp .env.example .env` → `docker compose up --build` → criar usuário →
   token → um `curl` de cada CRUD → testes com cobertura. Também: abrir os links relativos do
   README e de `docs/` no GitHub; procurar `.env`, chaves e tokens em todo o histórico do Git (não
   só na versão atual); abrir a Swagger UI em produção; conferir as contagens do README (testes,
   cobertura) contra a última CI. O que falhar vira correção por PR antes do e-mail.
3. **Acesso de quem avalia à produção.** Sem conta, a Swagger UI em produção só mostra as rotas.
   A pessoa responsável decide entre: (a) criar uma conta de avaliação em produção, só com dados
   fictícios, e mandar usuário e senha **só no e-mail**, nunca no repositório; (b) deixar o teste
   só no ambiente local com Docker, como o README ensina. Recomendado: (a).
4. **E-mail de entrega** (a pessoa responsável envia), para o endereço indicado no desafio.
   Assunto: `[Desafio Técnico - Back-end - Voluntariado] - <nome>`. Corpo: link do repositório
   público, link da Swagger UI em produção, acesso de avaliação (se escolhida a opção a), aviso
   de que a primeira chamada demora alguns segundos (plano gratuito do Render suspende o serviço
   sem uso) e o texto sobre a motivação, escrito pela pessoa responsável. Acordar o serviço antes
   de enviar. Enviar até o meio do dia 18/12, com folga para o prazo das 23h59.
5. **Congelamento durante a avaliação (21 a 31/12/2026).** Nada de merge na `main` (cada merge
   publica em produção), salvo correção indispensável, pelo fluxo normal e com o health conferido
   depois. Conferir de tempos em tempos que o serviço no Render e o banco no Neon continuam de pé.
6. **Backlog sem prazo** (só se o projeto continuar): staging de verdade (segundo serviço no Render,
   branch do banco no Neon e job na CI) e as melhorias M-0xx de `docs/DECISOES_E_ERROS.md`.

Cronograma sugerido: **15/12** `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` →
`/speckit-tasks` → `/speckit-analyze`; **16/12** implementação, com o rascunho de "Uso de IA e
Refatoração" revisado pela pessoa responsável no mesmo dia; **17/12** `/speckit-converge`, PR,
merge e os passos 1 a 3; **18/12** folga para correções e o e-mail (passo 4).
