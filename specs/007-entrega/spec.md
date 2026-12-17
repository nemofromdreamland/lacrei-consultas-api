# Feature Specification: Documentação de entrega do desafio

**Feature Branch**: `007-entrega`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "007-entrega — documentação que o desafio da Lacrei Saúde exige para a entrega. Escopo: seção 'Escopo da 007-entrega' do docs/ROADMAP.md (itens obrigatórios 1 a 4, opcionais 5 a 7, descartados e prazo); nada fora dela. Nome curto 'entrega', pasta specs/007-entrega/ igual à branch existente 007-entrega (não criar outra branch). A spec não muda código da aplicação: só README.md, docs/ e, se preciso, AGENTS.md. Na seção 'Uso de IA e Refatoração', o agente levanta os fatos nos erros E-0xx de docs/DECISOES_E_ERROS.md, nos handoffs e nas revisões dos PRs; o texto final é revisado pela pessoa responsável (requisito). Staging de verdade fica fora (só documentado), salvo decisão diferente no clarify. Mudar o status da 007 no docs/ROADMAP.md para 'em especificação' nesta branch."

## Contexto

As specs 001 a 006 entregaram todo o código que o desafio técnico da Lacrei Saúde pede,
obrigatório e bônus: CRUD de profissionais e de consultas, busca por profissional, JWT, CORS,
limites, logs, Docker, CI/CD com deploy no Render e banco no Neon, Swagger e a cobrança com
divisão de valores pela Asaas (mock e sandbox). Está tudo na `main` e em produção.

Falta documentação que o desafio cobra no critério "README completo + rollback", e alguns
opcionais que ajudam quem avalia. A fonte de escopo é a seção "Escopo da 007-entrega" de
`docs/ROADMAP.md`, que se baseia na versão do desafio publicada no Notion da Lacrei Saúde e
conferida em 14/12/2026. A pessoa responsável se candidata à trilha de **Voluntariado
(Desenvolvimento Back-end)**. A entrega vence em **18/12/2026, 23h59 (horário de Brasília)**.

Esta spec **não muda código da aplicação**, configuração, dependências, CI nem banco. Ela mexe
só em `README.md`, em arquivos de `docs/` e, se preciso, no `AGENTS.md`, além dos próprios
artefatos em `specs/007-entrega/`.

Quem lê o resultado é principalmente a **pessoa avaliadora** da Lacrei Saúde, que abre o
repositório público sem ter acompanhado o projeto e precisa achar cada item do critério em
poucos minutos. Em segundo lugar, quem continuar o projeto depois (pessoa ou agente).

**Termos usados aqui:**

- **Pessoa avaliadora**: quem da Lacrei Saúde lê o repositório para avaliar a entrega.
- **Pessoa responsável**: a autora da entrega, que revisa e aprova os textos.
- **Agente**: o assistente de IA (Claude Code ou Codex) que escreve os rascunhos.
- **Fonte registrada**: um fato que já está escrito no repositório ou no GitHub: erros E-0xx,
  desvios e melhorias de `docs/DECISOES_E_ERROS.md`, ADRs, `handoff.md` das specs, revisões e
  descrições dos PRs #2 a #10.
- **Staging**: um ambiente de homologação, separado da produção, onde uma versão é conferida
  antes de ir ao ar.

## Clarifications

### Session 2026-12-14

A pessoa responsável respondeu a primeira pergunta delegando todas: "para todas as perguntas
siga com o recomendado e o que for a melhor prática". Cada resposta abaixo é a recomendação do
agente, aceita por essa delegação; qualquer uma pode ser revista antes do plan.

- Q: Como a seção "Uso de IA e Refatoração" trata o E-028 (conexão de produção do Neon colada no
  chat com o agente)? → A: Com franqueza e brevidade: afirma que nenhum dado pessoal real e
  nenhuma chave, token ou senha **em uso** ficou exposto, e cita o E-028 em 2 ou 3 linhas (o que
  houve, a troca imediata da senha, que a senha exposta não vale mais e a regra nova: segredo lido
  sem eco, nunca recortado à mão), com link para o E-028 (FR-007).
- Q: O que conta como "falha gerada pela IA" e de quais fontes ela sai? → A: Só os registros
  cuja origem cita um agente (Claude Code ou Codex), sozinho ou junto com a pessoa responsável:
  os E-0xx com esse campo "Origem" e os achados aceitos das revisões dos PRs (`/code-review`,
  `/speckit-analyze`). Os que têm origem só no ambiente, na plataforma ou numa dependência ficam
  fora. Uma categoria do desafio sem registro (por exemplo, tipagem) é declarada como "sem caso
  registrado", nunca preenchida com exemplo inventado; se a participação do Codex não tiver
  registro, a seção diz só o que os registros mostram (FR-004, FR-005).
- Q: Onde ficam as seções de LGPD e de ambientes? → A: No próprio README, como seções curtas
  (até cerca de 20 linhas cada), com links para os ADRs e para `docs/ROLLBACK.md`; sem arquivo
  novo em `docs/` além do `docs/ARQUITETURA.md` (FR-012, FR-014).
- Q: O staging de verdade entra nesta spec? → A: Não. Fica só documentado no README e vira a
  melhoria **M-045** em `docs/DECISOES_E_ERROS.md`, com o custo estimado e o motivo de ficar para
  depois (prazo de 18/12 e congelamento da `main` durante a avaliação) (FR-013).
- Q: Esta spec precisa de ADR? → A: Sim, um: **ADR 0040**, "Produção única, sem staging, com
  staging documentado", com "Do que abrimos mão" preenchido. A organização da documentação
  (o que fica no README e o que fica em `docs/`) não é decisão técnica e não vira ADR (FR-022).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entender como a IA foi usada e corrigida (Priority: P1)

A pessoa avaliadora abre o README e encontra a seção "Uso de IA e Refatoração". Em poucos
parágrafos, ela entende onde a IA foi usada (Claude Code, Codex e Spec Kit, e em que etapas),
vê exemplos concretos de falhas que a IA gerou (de segurança, de modelagem, de testes ou de
tipagem), como cada uma foi corrigida, onde a pessoa responsável decidiu diferente da IA, e o que
foi feito para que nenhum token, credencial ou dado pessoal real entrasse nos prompts, incluindo,
com franqueza, o caso em que isso falhou e como foi tratado.

**Why this priority**: é item obrigatório do desafio e o único que depende de relato da pessoa
responsável, não só de fatos técnicos; sem revisão humana dentro do prazo, ele atrasa a entrega.

**Independent Test**: ler só a seção no README e conferir que cada falha citada tem um link ou
identificador (E-0xx, PR, ADR) que leva à fonte registrada, e que a pessoa responsável marcou o
texto como revisado.

**Acceptance Scenarios**:

1. **Given** o README da branch, **When** a pessoa avaliadora procura "Uso de IA", **Then**
   encontra uma seção com quatro partes: onde a IA foi usada, falhas geradas, como foram
   refatoradas e a garantia sobre dados nos prompts (LGPD).
2. **Given** a seção escrita, **When** se confere cada falha citada, **Then** cada uma aponta
   para uma fonte registrada (E-0xx, revisão de PR, handoff ou ADR), e nenhuma é inventada.
3. **Given** a seção escrita, **When** ela fala da garantia sobre credenciais, **Then** não
   afirma que nenhuma credencial entrou em prompt; afirma que nenhum dado pessoal real foi
   exposto e que nenhuma chave, token ou senha exposta continua valendo (FR-007).
4. **Given** o rascunho do agente, **When** a pessoa responsável o revisa, **Then** o texto final
   inclui os pontos em que ela decidiu diferente da IA, e a revisão fica registrada (FR-006).

---

### User Story 2 - Achar rollback, decisões técnicas e testes no próprio README (Priority: P1)

A pessoa avaliadora quer conferir o critério "README completo + rollback" sem sair do README.
Ela encontra um resumo do fluxo de rollback, uma lista das decisões técnicas principais com o
motivo de cada uma, e a explicação de como os testes são escritos (APITestCase) e como rodar os
de uma app.

**Why this priority**: são os itens obrigatórios 2 a 4 do desafio; hoje o rollback é só um link
e as decisões estão espalhadas em 39 ADRs.

**Independent Test**: ler só o README e responder, sem abrir outro arquivo: como voltar a
produção para uma versão anterior, por que o projeto usa cada escolha principal, e qual comando
roda os testes de uma app.

**Acceptance Scenarios**:

1. **Given** o README, **When** a pessoa avaliadora procura "rollback", **Then** encontra os
   caminhos resumidos (revert pela CI, rollback pelo painel do Render, restauração do banco no
   Neon e a regra de migrations que torna o revert seguro), com os limites em números (por
   exemplo, quantos deploys e quantas horas para trás) e link para `docs/ROLLBACK.md`.
2. **Given** o README, **When** a pessoa avaliadora abre "Decisões técnicas", **Then** cada
   decisão tem uma linha de motivo e um link para o ADR correspondente, e todo link abre.
3. **Given** o README, **When** a pessoa avaliadora procura como os testes são feitos, **Then**
   lê que os testes usam `APITestCase` do DRF contra PostgreSQL e encontra o comando para rodar
   os testes de uma app.

---

### User Story 3 - Ver num só lugar o que é feito e o que não é feito pela LGPD (Priority: P2)

A pessoa avaliadora, sabendo que a Lacrei Saúde atende a comunidade LGBTQIAPN+ e trata dados de
saúde, quer ver como a API protege dados pessoais. Ela encontra num só lugar o que já é feito e
o que ainda não é feito, dito com franqueza.

**Why this priority**: opcional pelo desafio, mas ligado à missão da Lacrei Saúde; os fatos já
existem, espalhados em ADRs e na constituição.

**Independent Test**: ler só a seção de LGPD e conferir cada afirmação contra o ADR ou o código
citado.

**Acceptance Scenarios**:

1. **Given** a seção de LGPD, **When** a pessoa avaliadora a lê, **Then** encontra ao menos:
   nome social como identificação e sem nome civil, dados mínimos, CPF/CNPJ que nunca é
   guardado, logs sem dados pessoais e exclusão lógica, cada um com link para a fonte.
2. **Given** a mesma seção, **When** procura o que falta, **Then** encontra o que não é feito
   (por exemplo, a falta de política de retenção, M-012 e M-015), sem linguagem que prometa mais
   do que existe.

---

### User Story 4 - Entender como seriam staging e produção separados (Priority: P2)

A pessoa avaliadora quer saber como o projeto separaria homologação e produção. Ela lê que hoje
só existe produção, o que já está pronto para um staging (as settings aceitam `APP_ENV=staging`)
e o que faltaria criar, com o motivo de não ter sido criado agora.

**Why this priority**: opcional; o desafio aceita "como seria (ou foi)". Documentar custa pouco;
criar um staging de verdade custa tempo que o prazo não tem.

**Independent Test**: ler só a seção de ambientes e listar os passos que faltariam para ter um
staging, sem consultar outro arquivo.

**Acceptance Scenarios**:

1. **Given** a seção de ambientes, **When** a pessoa avaliadora a lê, **Then** fica claro que
   hoje só existe produção (e o ambiente local), sem sugerir que existe um staging no ar.
2. **Given** a mesma seção, **When** procura o que faltaria, **Then** encontra os passos (segundo
   serviço no Render, branch do banco no Neon, job na CI e variáveis) e o registro como melhoria
   em `docs/DECISOES_E_ERROS.md`.

---

### User Story 5 - Entender a arquitetura sem ler o código (Priority: P3)

Quem chega ao projeto (pessoa avaliadora ou quem for continuar) abre `docs/ARQUITETURA.md` e
entende as apps e suas responsabilidades, o caminho de uma requisição e o fluxo da cobrança com o
webhook da Asaas.

**Why this priority**: opcional; o arquivo está previsto na estrutura do `AGENTS.md` e ainda não
existe, e ajuda a avaliação de "arquitetura limpa", mas o README já cobre o uso da API.

**Independent Test**: ler só `docs/ARQUITETURA.md` e descrever, sem abrir o código, por onde
passa uma requisição autenticada até a resposta de erro no envelope padrão.

**Acceptance Scenarios**:

1. **Given** `docs/ARQUITETURA.md`, **When** se lê a parte das apps, **Then** cada app de `apps/`
   aparece com sua responsabilidade, igual à estrutura descrita no `AGENTS.md`.
2. **Given** o mesmo arquivo, **When** se lê o caminho de uma requisição, **Then** aparecem, na
   ordem em que atuam, os middlewares, a autenticação, a validação, as regras de negócio e o
   envelope de erro.
3. **Given** o mesmo arquivo, **When** se lê o fluxo da cobrança, **Then** aparecem o pedido da
   cobrança, a chamada à Asaas (ou ao mock), o aviso do webhook com token próprio e a mudança de
   situação da cobrança.

---

### Edge Cases

- **Fato sem fonte registrada**: se o agente não acha uma falha da IA em nenhuma fonte
  registrada, ela não entra no texto; a pessoa responsável pode acrescentá-la no próprio relato,
  marcada como lembrança dela.
- **Fonte que contradiz uma afirmação desejada**: o E-028 contradiz a frase "nenhuma credencial
  entrou nos prompts"; a fonte prevalece, e o texto não faz essa afirmação (User Story 1,
  cenário 3). Revisão da pessoa responsável em 14/12/2026: a seção não cita o E-028; o registro continua em `docs/DECISOES_E_ERROS.md`.
- **Origem da falha nem sempre é a IA**: vários E-0xx têm origem no ambiente, na plataforma ou
  numa dependência (por exemplo, E-003, E-013, E-016, E-022); a seção de IA cita como "falha
  gerada pela IA" só os que têm um agente como origem ou coautor (FR-005).
- **Categoria ou agente sem registro**: em 14/12/2026 nenhum E-0xx tem o Codex como origem; a
  seção diz isso, em vez de preencher com exemplo. A categoria tipagem tem um caso, o E-029
  (inteiro aceito no lugar de UUID), classificado no plano (research R1) e confirmado pela pessoa
  responsável na revisão.
- **Número que mudou**: contagens (testes, cobertura, ADRs, tempos medidos) citadas nos textos
  novos têm de ser iguais às da última CI ou da fonte citada no dia do PR.
- **Revisão da pessoa responsável não chega a tempo**: o PR não é aberto como pronto com a seção
  de IA só no rascunho do agente; o cronograma prevê a revisão em 16/12.
- **Segredo em documentação**: os textos novos não podem trazer chave, token, senha, conexão de
  banco nem o host de produção da Asaas, nem valores de exemplo que pareçam reais; o teste
  transversal da 006, que lê todo arquivo versionado, tem de continuar passando.
- **Link relativo quebrado**: um link do README ou de `docs/` que não abre no GitHub conta como
  falha desta spec.

## Requirements *(mandatory)*

### Functional Requirements

**Limites da spec**

- **FR-001**: A spec MUST alterar só `README.md`, arquivos de `docs/` (incluindo o novo
  `docs/ARQUITETURA.md`), o `AGENTS.md` se preciso, e os artefatos de `specs/007-entrega/`.
  Nenhum arquivo de `apps/`, `config/`, testes, dependências, Docker, CI ou migrations MUST mudar.
- **FR-002**: A spec MUST cobrir só os itens 1 a 7 da seção "Escopo da 007-entrega" do
  `docs/ROADMAP.md`. A página estática que provaria o CORS (antiga `007-demo-estatica`) MUST
  ficar fora, como o ROADMAP descarta.
- **FR-003**: O status da 007 no `docs/ROADMAP.md` MUST passar a "em especificação" nesta branch,
  e seguir as regras de status do próprio ROADMAP nas fases seguintes.

**Item 1 — Uso de IA e Refatoração (obrigatório)**

- **FR-004**: O README MUST ter uma seção "Uso de IA e Refatoração", curta (no máximo cerca de
  uma tela), com quatro partes: (a) onde a IA foi usada: Claude Code, Codex e Spec Kit, e em que
  etapas (especificação, plano, implementação, revisão); (b) falhas que a IA gerou, com pelo menos
  um exemplo concreto em cada categoria que o desafio cita (segurança, modelagem, testes,
  tipagem) para a qual exista fonte registrada, e a categoria sem registro declarada como "sem
  caso registrado"; (c) como cada falha citada foi refatorada; (d) o cuidado para que nenhum
  token, credencial ou dado pessoal real entrasse nos prompts (LGPD).
- **FR-005**: Cada falha citada em FR-004 MUST vir de uma fonte registrada e MUST trazer o
  identificador dela (E-0xx, número do PR, ADR ou spec do handoff). Conta como falha da IA só o
  registro cuja origem cita um agente (Claude Code ou Codex), sozinho ou com a pessoa
  responsável: E-0xx com esse campo "Origem" e achados aceitos das revisões dos PRs
  (`/code-review`, `/speckit-analyze`); origem só no ambiente, na plataforma ou numa dependência
  fica fora. O agente MUST levantar os fatos nessas fontes e MUST NOT inventar falha, número,
  episódio nem participação de um agente que os registros não mostrem.
- **FR-006**: O texto final da seção MUST ser revisado pela pessoa responsável, que confere os
  fatos e acrescenta onde decidiu diferente da IA. A revisão MUST ficar registrada (no handoff da
  007 e na descrição do PR), e a tarefa da seção MUST NOT ser marcada como concluída sem ela.
- **FR-007**: A parte (d) de FR-004 MUST NOT afirmar de forma absoluta que nenhuma credencial
  entrou em prompt. MUST afirmar que nenhum dado pessoal real foi exposto e que nenhuma chave,
  token ou senha exposta continua valendo, e a regra de ler segredos sem eco. Revisão da pessoa responsável em 14/12/2026: a seção não cita o E-028; o registro continua em `docs/DECISOES_E_ERROS.md`
  (antes, este requisito pedia citar o E-028 em 2 ou 3 linhas).
- **FR-008**: A seção "Uso de IA" de `docs/DECISOES_E_ERROS.md`, hoje vazia, MUST ser preenchida
  ou passar a apontar para a seção do README, sem duplicar o texto.

**Item 2 — Rollback no README (obrigatório)**

- **FR-009**: O README MUST trazer o fluxo de rollback resumido: os caminhos de
  `docs/ROLLBACK.md` (revert pela CI, rollback pelo painel do Render, restauração do banco no
  Neon), a regra de migrations que torna o revert seguro, os limites em números e o link para
  `docs/ROLLBACK.md`. O resumo MUST NOT contradizer o `docs/ROLLBACK.md`.

**Item 3 — Decisões técnicas no README (obrigatório)**

- **FR-010**: O README MUST ter uma seção "Decisões técnicas" com as decisões principais, uma
  linha de motivo cada e link para o ADR correspondente. A seleção MUST cobrir ao menos: stack e
  banco, autenticação, formato de erro, exclusão e cancelamento lógicos, sobreposição de
  consultas, deploy e CI, documentação da API e integração com a Asaas. A lista completa continua
  no índice de `docs/DECISOES_E_ERROS.md`, com link a partir da seção.

**Item 4 — Testes com APITestCase no README (obrigatório)**

- **FR-011**: A seção de testes do README MUST dizer que os testes usam `APITestCase` do DRF,
  contra PostgreSQL, e o que cada endpoint cobre (caminho feliz, 400, 401, 404 e, com regra de
  negócio, 409), e MUST trazer o comando para rodar os testes de uma app, com exemplo.

**Item 5 — Ambientes (opcional incluído)**

- **FR-012**: Uma seção curta do README (até cerca de 20 linhas) MUST descrever como seriam
  staging e produção separados: o que
  existe hoje (ambiente local e produção), o que já está pronto (`APP_ENV=staging` aceito pelas
  settings de produção) e os passos que faltariam (segundo serviço no Render, branch do banco no
  Neon, job na CI, variáveis), sem sugerir que um staging existe.
- **FR-013**: Um staging de verdade MUST ficar fora desta spec e MUST ser registrado como a
  melhoria **M-045** em `docs/DECISOES_E_ERROS.md`, com o custo estimado e o motivo de ficar para
  depois (prazo de 18/12/2026 e congelamento da `main` durante a avaliação). A decisão MUST
  virar o ADR 0040 (FR-022).

**Item 6 — LGPD (opcional incluído)**

- **FR-014**: Uma seção curta do README (até cerca de 20 linhas) MUST reunir o que a API faz
  pela LGPD (nome social sem
  nome civil, dados mínimos, CPF/CNPJ só em trânsito, logs sem dados pessoais, exclusão lógica,
  segredos fora do Git), cada item com link para o ADR, a constituição ou o README.
- **FR-015**: A mesma seção MUST dizer o que não é feito, citando as melhorias registradas (por
  exemplo, retenção dos cadastros inativos e das consultas antigas, M-012 e M-015), sem prometer
  conformidade total com a LGPD.

**Item 7 — Arquitetura (opcional incluído)**

- **FR-016**: `docs/ARQUITETURA.md` MUST existir e descrever: (a) as apps de `apps/` e a
  responsabilidade de cada uma, coerentes com a estrutura do `AGENTS.md`; (b) o caminho de uma
  requisição (middlewares, autenticação, serializer, regras em `services.py`, envelope de erro);
  (c) o fluxo da cobrança com o webhook da Asaas.
- **FR-017**: O README MUST ter link para `docs/ARQUITETURA.md` na lista de documentação.

**Qualidade transversal**

- **FR-018**: Todo texto novo MUST seguir a constituição (P5 e P7): português do Brasil,
  linguagem neutra, números concretos, termos técnicos explicados na primeira aparição.
- **FR-019**: Todo número citado (testes, cobertura, quantidade de ADRs, tempos medidos) MUST
  vir de uma fonte registrada ou da última CI, e MUST ser conferido no dia do PR.
- **FR-020**: Todo link relativo novo ou alterado no README e em `docs/` MUST abrir no GitHub.
- **FR-021**: Nenhum texto novo MUST conter chave, token, senha, conexão de banco, dado pessoal
  real nem o host de produção da Asaas; a suíte de testes (inclusive o teste transversal que lê
  todo arquivo versionado) MUST continuar passando.
- **FR-022**: Ao fim da spec, o README, o `docs/ROADMAP.md` e o `docs/DECISOES_E_ERROS.md` MUST
  estar atualizados, como manda o `CLAUDE.md`. A spec MUST ter um ADR, o **ADR 0040**
  ("Produção única, sem staging, com staging documentado"), com "Do que abrimos mão"
  preenchido e a linha no índice de `docs/DECISOES_E_ERROS.md`. A organização da documentação
  não vira ADR.

### Key Entities

- **Seção de documentação**: um trecho do README ou de um arquivo de `docs/` que atende um item
  do escopo (1 a 7). Atributos: item atendido, arquivo, fontes citadas, quem revisou.
- **Fonte registrada**: um fato já escrito no repositório ou no GitHub (E-0xx, M-0xx, ADR,
  handoff, revisão de PR). Atributos: identificador, origem (IA, pessoa responsável, plataforma),
  link.
- **Falha da IA**: um subconjunto das fontes registradas, cuja origem é um agente. Atributos:
  categoria (segurança, modelagem, testes, tipagem ou outra), correção, fonte.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Uma pessoa que nunca viu o projeto acha, só pelo README, cada um dos quatro itens
  obrigatórios (uso de IA, rollback, decisões técnicas, testes) em até 5 minutos no total.
- **SC-002**: 100% das falhas da IA citadas na seção "Uso de IA e Refatoração" têm identificador
  de fonte registrada, e a seção cita pelo menos 4 falhas concretas.
- **SC-003**: 100% dos links relativos do README e de `docs/` abrem no GitHub na branch do PR.
- **SC-004**: 100% das decisões da seção "Decisões técnicas" têm link para um ADR existente.
- **SC-005**: Nenhum arquivo fora de `README.md`, `docs/`, `AGENTS.md` e `specs/007-entrega/`
  muda entre a `main` e a branch (conferido pelo diff do PR).
- **SC-006**: A suíte inteira continua passando na CI do PR, com a mesma contagem de testes da
  `main` (722 em 14/12/2026) e cobertura igual.
- **SC-007**: A pessoa responsável registra a revisão da seção de IA até 16/12/2026, e o PR é
  aberto até 17/12/2026, com folga para o prazo de 18/12/2026, 23h59.
- **SC-008**: Nenhuma afirmação dos textos novos é desmentida por uma fonte registrada (conferido
  no `/speckit-converge` e na revisão do PR).

## Assumptions

- O escopo é exatamente o da seção "Escopo da 007-entrega" do `docs/ROADMAP.md`, que
  representa o desafio conferido no Notion em 14/12/2026; se o desafio mudar até a entrega, a
  pessoa responsável avisa.
- As revisões dos PRs #2 a #10 e os handoffs das specs 002 a 006 estão acessíveis ao agente (no
  repositório e pelo `gh`); a spec 001 não tem handoff.
- As seções novas entram no README atual, sem reescrever as seções existentes; mudanças nelas se
  limitam a links e a acréscimos necessários para FR-009 e FR-011.
- A seção LGPD e a seção de ambientes ficam no próprio README (Clarifications); o único arquivo
  novo em `docs/`, fora o ADR 0040, é o `docs/ARQUITETURA.md`.
- O texto de motivação do e-mail de entrega, o próprio e-mail e o acesso de avaliação em
  produção são passos posteriores ("Depois da 007-entrega" no ROADMAP) e não fazem parte desta
  spec.
- Os textos são para a pessoa avaliadora: diretos, sem jargão não explicado, sem repetir o que
  já está em outro arquivo além de um resumo e um link.
