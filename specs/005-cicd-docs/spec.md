# Feature Specification: Entrega contínua, deploy e documentação da API

**Feature Branch**: `005-cicd-docs`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Spec 005-cicd-docs (diretório specs/005-cicd-docs; a branch 005-cicd-docs já foi criada a partir da main): entrega contínua, deploy e documentação da API. Escopo do ROADMAP: build da imagem, deploy no Render (serviço web com a imagem Docker do projeto) com banco PostgreSQL gerenciado no Neon, documentação Swagger/OpenAPI gerada a partir do código, procedimento de rollback documentado (docs/ROLLBACK.md) e README atualizado para quem chega sem contexto. Inclui as pendências registradas em docs/DECISOES_E_ERROS.md: M-004 (schema OpenAPI do health e das respostas de erro da 001, inclusive o 503 do health com corpo de saúde), M-009 (rotas de token e respostas 401 e 429), M-011 (rotas de profissionais e o 409 conflict), M-016 (rotas de consultas, os motivos do 409 e o 400 de parâmetro de lista repetido). A constituição (P7 e seção Vigência) exige a partir desta spec que o schema OpenAPI seja gerado do código e descreva todos os endpoints e respostas de erro; a documentação da API é uma das rotas públicas permitidas. Pendências que os ADRs apontam para a 005 por causa do deploy: M-005 (migrations fora do entrypoint, ADR 0007), M-007 (limites de requisição com cache compartilhado e THROTTLE_NUM_PROXIES do proxy da plataforma, ADR 0013), M-008 (exceção do health no redirecionamento HTTPS, ADR 0015), M-010 (collation ICU pt-BR-x-icu no Neon, ADR 0019) e a medição do 503 do health com o banco real (ADR 0006). A CI atual (lint, testes com PostgreSQL 17, build sem publicar) continua obrigatória; o deploy só acontece depois da CI verde na main. Segredos (chaves do Render, Neon, Asaas, DATABASE_URL) nunca no Git. Próximos números livres: ADR 0026, E-021, M-022. Fora do escopo: Asaas (spec 006) e página estática de CORS (spec 007)."

## Contexto

As specs 001 a 004 entregaram a API completa para uso local: fundação (saúde, envelope de erro,
imagem de contêiner, CI), segurança (token de acesso, limites de requisição, CORS, regra de texto,
logs em JSON), cadastro de profissionais e agendamento de consultas. Hoje a API só roda no
computador de quem clona o repositório; a CI confere lint, testes e o build da imagem, mas nada é
publicado.

Esta spec coloca a API no ar e a documenta:

- **Deploy**: a imagem do projeto roda numa plataforma de hospedagem (Render), com banco
  PostgreSQL gerenciado (Neon), acessível por HTTPS num endereço público.
- **Entrega contínua**: cada mudança que entra na `main` com a CI verde chega à produção sem passo
  manual de build; um pull request nunca publica nada.
- **Documentação da API**: um schema OpenAPI (descrição da API em formato padrão, lida por
  ferramentas) gerado a partir do código, e uma página interativa (Swagger UI) para ler e
  experimentar as rotas. A constituição (P7, seção Vigência) exige isso a partir desta spec, com
  todos os endpoints e respostas de erro.
- **Rollback**: um procedimento escrito para voltar à versão anterior quando um deploy der
  errado.
- **README**: o ponto de partida para quem chega sem contexto, com o endereço de produção, a
  documentação e os comandos.

Esta spec também fecha pendências que as specs anteriores deixaram para quando houvesse
ambiente de produção:

- Schema OpenAPI de todas as rotas existentes: health e erros da 001 (M-004), token e respostas
  401 e 429 da 002 (M-009), profissionais e o 409 `conflict` da 003 (M-011), consultas, os motivos
  do 409 e o 400 de parâmetro de lista repetido da 004 (M-016). Até aqui esses contratos vivem só
  em `specs/00N-*/contracts/`.
- Ajustes de produção que dependiam de conhecer a plataforma: migrations fora da subida de cada
  instância (M-005, ADR 0007), limites de requisição corretos atrás do proxy da plataforma (M-007,
  ADR 0013), exceção do health no redirecionamento para HTTPS (M-008, ADR 0015), collation
  `pt-BR-x-icu` disponível no banco de produção (M-010, ADR 0019) e o tempo do 503 do health
  medido com o banco real (ADR 0006).

Nenhuma rota, regra de negócio ou formato de resposta das specs 001 a 004 muda nesta spec: ela
descreve o que já existe e o publica.

## Clarifications

### Session 2026-12-10

- Q: Os ajustes de produção que os ADRs deixaram para a 005 (M-005, M-007, M-008, M-010 e a
  medição do 503 do ADR 0006) entram nesta spec, além do schema (M-004, M-009, M-011, M-016)? →
  A: Entram todos; cada um sai desta spec resolvido (detalhe em FR-005 a FR-009 e FR-033).
- Q: Como um merge na `main` com a CI verde dispara o deploy no Render? → A: Um job de deploy
  na CI, só na `main` e só depois de lint, testes e build verdes, chama o gancho de deploy do
  Render (URL secreta guardada nos segredos do GitHub); o Render constrói a imagem do `Dockerfile`
  daquele commit; o mesmo job faz a conferência de fumaça no health. Sem registro de imagens e sem
  o deploy automático próprio do Render (detalhe em FR-016 a FR-019).
- Q: Como contar os limites de requisição em produção, para valerem os números dos contratos da
  002 com mais de um processo (M-007)? → A: Contagem compartilhada no próprio PostgreSQL (cache
  em banco nativo do Django, sem dependência nem serviço novo), exata entre processos e
  instâncias e preservada em reinícios, com `THROTTLE_NUM_PROXIES` igual ao número de proxies do
  Render, medido (detalhe em FR-007). *Ajuste no plan (2026-12-10)*: a documentação do DRF diz
  que os limites nativos podem deixar passar alguns pedidos a mais quando chegam ao mesmo tempo;
  "exata" vale para pedidos em sequência (FR-007 e `research.md` R6).
- Q: Onde as migrations rodam em produção, para rodarem uma única vez por deploy e antes de a
  versão nova receber tráfego (M-005)? → A: Plano gratuito do Render; o job de deploy da CI
  aplica as migrations no Neon logo antes de chamar o gancho de deploy, com a conexão do Neon nos
  segredos do GitHub; o entrypoint de produção deixa de rodar `migrate` (o compose local
  continua); as migrations precisam ser compatíveis com a versão anterior, que atende até a nova
  subir (detalhe em FR-006, FR-019 e FR-030).
- Q: Em produção, a página de documentação e o schema OpenAPI ficam públicos, sem token? → A:
  Sim, públicos em todos os ambientes, inclusive produção; as rotas de dados continuam exigindo
  token (detalhe em FR-020).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Usar a API no ar por HTTPS (Priority: P1)

A pessoa avaliadora do desafio (ou um sistema integrado) acessa a API num endereço público por
HTTPS, sem clonar o repositório: confere a saúde do serviço, obtém um token com uma conta criada
pela equipe e cadastra profissionais e consultas, com as mesmas regras e respostas do ambiente
local.

**Why this priority**: é o objetivo do ROADMAP para esta spec; sem a API no ar, documentação e
rollback não têm o que descrever.

**Independent Test**: com o endereço de produção e uma conta da API, chamar o health, obter um
token, criar uma pessoa profissional e uma consulta para ela, listar as consultas dessa pessoa
profissional e cancelar a consulta; cada passo responde como no quickstart da spec 004.

**Acceptance Scenarios**:

1. **Given** o serviço publicado, **When** a pessoa chama o health por HTTPS, **Then** recebe 200
   com `status`, `database` conectado, `environment` igual a `production` e `version` igual ao
   identificador do commit publicado.
2. **Given** o serviço publicado, **When** a pessoa chama qualquer rota por HTTP sem criptografia,
   **Then** é redirecionada para o mesmo caminho em HTTPS, exceto onde a decisão sobre o health
   (M-008) disser outra coisa.
3. **Given** uma conta da API em produção, **When** a pessoa obtém um token e o usa nas rotas de
   profissionais e consultas, **Then** as respostas (status, corpo, envelope de erro) são as
   mesmas dos contratos das specs 002 a 004.
4. **Given** a lista de profissionais em produção, **When** a pessoa pede a ordem por nome,
   **Then** recebe 200 na ordem da collation `pt-BR-x-icu` (M-010), e não 500.
5. **Given** um erro inesperado em produção, **When** a resposta volta, **Then** vem no envelope,
   sem stack trace, SQL nem caminho interno, e o log da plataforma tem a linha correspondente com
   o mesmo `request_id`, sem dado pessoal.

---

### User Story 2 - Ler e experimentar a API pela documentação (Priority: P1)

Quem vai integrar com a API (ou avaliar o desafio) abre a página de documentação, vê todas as
rotas com seus parâmetros, corpos, respostas de sucesso e de erro, autentica-se com o token e
experimenta as chamadas ali mesmo. Ferramentas (geradores de cliente, testes de contrato) leem o
mesmo conteúdo como schema OpenAPI.

**Why this priority**: a constituição (P7) exige o schema gerado do código a partir desta spec, e
quatro melhorias de prioridade alta (M-004, M-009, M-011, M-016) esperam por ele.

**Independent Test**: abrir a página de documentação sem token, conferir que cada rota da API
aparece com suas respostas de erro, obter um token pela própria página, autorizar e criar uma
consulta; baixar o schema e validá-lo sem alertas.

**Acceptance Scenarios**:

1. **Given** o serviço no ar (local ou produção), **When** a pessoa abre a página de documentação
   sem token, **Then** a página carrega (rota pública permitida pela constituição P3) e lista
   todas as rotas da API.
2. **Given** o schema, **When** a pessoa procura o health, **Then** encontra o 200 e o 503, ambos
   com o corpo de saúde (`status`, `database`, `environment`, `version`), e não o envelope de
   erro no 503 (M-004, constituição P4).
3. **Given** o schema, **When** a pessoa procura as rotas de token, **Then** encontra obter e
   renovar, sem exigência de autenticação, com o 400, o 401 e o 429 no envelope (M-009).
4. **Given** o schema, **When** a pessoa procura qualquer rota protegida, **Then** encontra o
   esquema de autenticação por token (Bearer) e a resposta 401 no envelope.
5. **Given** o schema, **When** a pessoa procura as rotas de profissionais e de consultas,
   **Then** encontra os parâmetros de filtro, ordem e paginação de cada lista, o 400 de parâmetro
   repetido, o 404, o 409 `conflict` com os motivos de `details` de cada rota (M-011, M-016) e o
   429.
6. **Given** qualquer resposta de erro descrita no schema, **When** a pessoa lê o formato,
   **Then** é o envelope `{"error": {"code", "message", "details", "request_id"}}` da spec 001.
7. **Given** a página de documentação, **When** a pessoa obtém um token, autoriza e executa uma
   chamada protegida, **Then** a chamada funciona sem sair da página.

---

### User Story 3 - Publicar cada mudança aprovada sem passo manual (Priority: P1)

A pessoa responsável faz o merge de um pull request com a CI verde; a nova versão chega à
produção sozinha, e o health mostra o commit publicado. Um pull request, ou um push em outra
branch, nunca publica. Se a CI falha, nada é publicado.

**Why this priority**: sem entrega contínua, cada deploy depende de alguém lembrar a ordem dos
passos; o ROADMAP pede build e deploy nesta spec.

**Independent Test**: fazer o merge de uma mudança pequena com a CI verde e conferir que, em até o
tempo do SC-002, o health de produção mostra o novo commit; abrir um pull request e conferir que a
produção não muda.

**Acceptance Scenarios**:

1. **Given** um merge na `main`, **When** a CI termina verde, **Then** o deploy da nova versão
   começa sem intervenção e, ao terminar, o health responde 200 com o novo commit em `version`.
2. **Given** um merge na `main`, **When** algum passo da CI falha, **Then** nenhuma versão nova é
   publicada e a produção continua na versão anterior.
3. **Given** um pull request aberto ou um push em outra branch, **When** a CI roda, **Then** nada
   é publicado.
4. **Given** uma mudança que torna o schema inválido ou gera alerta na geração, **When** a CI roda,
   **Then** a CI falha, como já falha com lint, testes, cobertura abaixo de 70% ou alerta do
   `check --deploy`.
5. **Given** uma versão nova com migration, **When** o deploy roda, **Then** a migration é
   aplicada uma única vez, antes de a nova versão receber tráfego, mesmo que a plataforma suba
   mais de uma instância (M-005).
6. **Given** um deploy cuja nova versão não fica saudável (health sem 200), **When** a plataforma
   confere a saúde, **Then** a versão anterior continua atendendo.

---

### User Story 4 - Voltar à versão anterior quando um deploy der errado (Priority: P2)

Depois de um deploy com defeito, a pessoa responsável segue `docs/ROLLBACK.md` e volta a produção
para a última versão boa, sabendo o que fazer com migrations já aplicadas e com o banco.

**Why this priority**: o deploy automático só é seguro se houver caminho de volta conhecido e
ensaiado; mas a API já é útil no ar sem o procedimento escrito.

**Independent Test**: publicar uma versão de ensaio, seguir o `docs/ROLLBACK.md` e conferir, pelo
`version` do health, que a versão anterior voltou a atender dentro do tempo do SC-003.

**Acceptance Scenarios**:

1. **Given** um deploy com defeito sem migration nova, **When** a pessoa segue o procedimento,
   **Then** a versão anterior volta a atender e o health mostra o commit anterior.
2. **Given** um deploy com defeito que aplicou migration, **When** a pessoa segue o procedimento,
   **Then** o documento diz como decidir entre reverter a migration, manter o banco e voltar só o
   código, ou corrigir para a frente, e como conferir que os dados continuam íntegros.
3. **Given** dados corrompidos por um defeito, **When** a pessoa segue o procedimento, **Then** o
   documento diz como restaurar o banco para um momento anterior com os recursos do banco
   gerenciado e qual é a janela de restauração disponível.
4. **Given** o rollback feito, **When** a pessoa termina, **Then** o documento indica como
   registrar o ocorrido (erro E-NNN em `docs/DECISOES_E_ERROS.md`) e como impedir que o próximo
   merge publique a versão com defeito de novo.

---

### User Story 5 - Entender e rodar o projeto só pelo README (Priority: P2)

Uma pessoa que nunca viu o projeto (avaliadora, nova pessoa da equipe ou outro agente) lê o
README e, sem a conversa que o criou, sabe o que a API faz, onde ela está no ar, onde está a
documentação, como rodar localmente, como testar, como o deploy e o rollback funcionam e onde
estão as decisões.

**Why this priority**: a constituição (P7) pede o README atualizado na mesma branch que muda setup,
comandos ou variáveis; esta spec muda os três.

**Independent Test**: uma pessoa sem contexto segue só o README, sobe a API localmente, roda os
testes e faz uma chamada autenticada ao endereço de produção, dentro do tempo do SC-005.

**Acceptance Scenarios**:

1. **Given** o README, **When** a pessoa o lê, **Then** encontra o endereço de produção, o da
   documentação interativa e o do schema.
2. **Given** o README, **When** a pessoa segue a seção de execução local, **Then** sobe a API com o
   contêiner e roda os testes sem consultar outro arquivo.
3. **Given** o README, **When** a pessoa procura as variáveis de ambiente de produção, **Then**
   encontra o nome e o propósito de cada uma, sem nenhum valor secreto.
4. **Given** o README, **When** a pessoa procura como o deploy e o rollback funcionam, **Then**
   encontra o resumo do fluxo e o link para `docs/ROLLBACK.md`.
5. **Given** o README, **When** a pessoa procura as decisões do projeto, **Then** encontra o link
   para `docs/DECISOES_E_ERROS.md`, os ADRs e o `docs/ROADMAP.md`.

---

### Edge Cases

- **Primeira requisição depois de tempo parado**: planos gratuitos de hospedagem e de banco podem
  suspender o serviço e o banco sem uso. A primeira chamada pode demorar mais que as seguintes; o
  README diz quanto (medido) e o health não pode responder 503 só porque o banco estava acordando,
  se o banco responder dentro do limite do health.
- **Banco de produção indisponível**: o health responde 503 com o corpo de saúde no tempo da spec
  001 (até 4 s, SC-002 da 001), medido com o banco real (ADR 0006).
- **Collation ICU ausente no banco**: se o banco de produção não tiver `pt-BR-x-icu`, a lista de
  profissionais falharia; o deploy deve detectar isso antes de receber tráfego, não na primeira
  chamada à lista (M-010).
- **IP real atrás do proxy**: os limites de requisição por IP precisam contar o IP da pessoa, e não
  o do proxy da plataforma; e um cliente não pode forjar o IP para escapar do limite (M-007).
- **Mais de uma instância ou mais de um processo**: os limites de requisição não podem se
  multiplicar pelo número de processos nem zerar a cada deploy (M-007, ADR 0013); a contagem é
  compartilhada no banco (FR-007).
- **Duas migrations ao mesmo tempo**: duas instâncias subindo juntas não podem aplicar a mesma
  migration em paralelo (M-005).
- **Deploy com variável obrigatória ausente**: a nova versão não sobe (falha com a lista de nomes
  ausentes, comportamento da 001) e a anterior continua atendendo.
- **Segredo exposto por engano**: o procedimento de rollback ou o README diz como trocar a chave
  de assinatura, a senha do banco e as chaves da plataforma, e o que isso causa (tokens emitidos
  deixam de valer quando a chave de assinatura muda).
- **Documentação e código divergentes**: o schema é gerado do código, então não pode descrever rota
  que não existe; mas os motivos do 409 e os exemplos são escritos à mão e podem envelhecer: a CI
  ou um teste precisa pegar a divergência de pelo menos o conjunto de rotas e de códigos de status.
- **Página de documentação e o endurecimento de produção**: a página precisa funcionar com HTTPS
  obrigatório, HSTS e a política de CORS da 002 (nenhuma origem liberada para isso).
- **CORS em produção**: até a spec 007 não há origem de navegador conhecida; produção sobe com a
  lista vazia (nenhuma origem), e isso precisa estar documentado.

## Requirements *(mandatory)*

### Functional Requirements

**Deploy e ambiente de produção**

- **FR-001**: A API DEVE estar publicada num endereço público por HTTPS, rodando a imagem de
  contêiner do projeto (a mesma do `Dockerfile`, com as settings de produção) na plataforma
  Render, com banco PostgreSQL 17 gerenciado no Neon.
- **FR-002**: O ambiente de produção DEVE usar `APP_ENV=production`, `DEBUG` desligado,
  `ALLOWED_HOSTS` explícito com o domínio publicado e passar no `check --deploy` sem alertas com
  as mesmas variáveis (constituição, Restrições de Produção).
- **FR-003**: Toda configuração de produção DEVE vir de variáveis de ambiente definidas na
  plataforma. Nenhum segredo (chave de assinatura, senha ou endereço completo de conexão do banco,
  chaves de API da plataforma, do banco ou da Asaas) PODE ir para o Git, para a imagem ou para o
  log. O `.env.example` e o README DEVEM listar cada variável nova, sem valor secreto.
- **FR-004**: A conexão com o banco de produção DEVE ser criptografada (TLS) e DEVE recusar
  conexão sem criptografia.
- **FR-005**: O banco de produção DEVE oferecer a collation `pt-BR-x-icu`; isso DEVE ser
  conferido antes de a versão receber tráfego, e a lista de profissionais ordenada por nome DEVE
  responder 200 em produção (M-010).
- **FR-006**: As migrations DEVEM ser aplicadas uma única vez por deploy, pelo job de deploy da
  CI, no banco de produção, logo antes de chamar o gancho de deploy; se a migration falhar, o
  gancho NÃO DEVE ser chamado. A imagem em produção NÃO DEVE rodar `migrate` ao subir (M-005, ADR
  0007); o compose local PODE continuar migrando na subida. Toda migration DEVE ser compatível
  com a versão anterior do código, que continua atendendo até a nova ficar saudável (ex.: coluna
  nova com valor padrão ou opcional; remoção de coluna só num deploy seguinte ao que deixou de
  usá-la).
- **FR-007**: Os limites de requisição por IP DEVEM contar o IP da pessoa cliente atrás do proxy
  da plataforma, sem permitir que um cabeçalho forjado pelo cliente troque o IP contado
  (`THROTTLE_NUM_PROXIES` igual ao número de proxies do Render, medido). Em produção, a contagem
  DEVE ficar no próprio banco PostgreSQL, compartilhada entre todos os processos e instâncias e
  preservada em reinícios e deploys, de modo que o limite efetivo não se multiplique pelo número
  de processos ou instâncias nem zere a cada deploy (ex.: 5 pedidos de token por minuto por IP,
  não 5 por processo). Pedidos em sequência DEVEM ser contados exatamente; sob pedidos
  simultâneos do mesmo cliente, alguns a mais PODEM passar, limitação documentada dos limites
  nativos do DRF ("may allow a few extra requests through"), registrada no ADR da spec
  (M-007, ADR 0013). Local e nos
  testes, o comportamento atual (memória e cache desligado, E-008) PODE continuar.
- **FR-008**: A exceção do health no redirecionamento para HTTPS DEVE ser mantida ou retirada
  conforme a forma como a plataforma confere a saúde do serviço, e a decisão DEVE estar
  registrada (M-008, ADR 0015).
- **FR-009**: O health em produção DEVE responder 503 com o corpo de saúde em até 4 s quando o
  banco estiver indisponível (SC-002 da 001), medido com o banco real (ADR 0006).
- **FR-010**: O `version` do health em produção DEVE ser o identificador do commit publicado.
- **FR-011**: A plataforma DEVE usar o health para decidir se a nova versão recebe tráfego; uma
  versão que não responde 200 no health não PODE substituir a anterior.
- **FR-012**: A primeira conta da API em produção DEVE ser criada por um procedimento documentado
  que não grava a senha em arquivo versionado, em log nem em histórico de CI.
- **FR-013**: Os logs da aplicação em produção DEVEM continuar em JSON, sem dados pessoais,
  tokens ou corpo de requisição (constituição P3, ADR 0014), e DEVEM ser consultáveis no painel da
  plataforma.

**Entrega contínua**

- **FR-014**: A CI atual (lint, formatação, `check --deploy`, testes com PostgreSQL 17 e cobertura
  mínima de 70%, build da imagem) DEVE continuar rodando em todo push e pull request.
- **FR-015**: A CI DEVE gerar o schema OpenAPI a partir do código e falhar se a geração der erro ou
  alerta.
- **FR-016**: Um push na `main` com todos os passos da CI verdes DEVE publicar a nova versão em
  produção sem passo manual, por um job de deploy da CI que só roda na `main` e depende de lint,
  testes e build terem passado; o job chama o gancho de deploy do Render. Pull request, push em
  outra branch ou CI com falha NÃO DEVEM publicar. O deploy automático próprio do Render DEVE
  ficar desligado, para a CI ser o único gatilho.
- **FR-017**: A versão publicada DEVE ser exatamente o commit que passou na CI: o Render constrói
  a imagem a partir do `Dockerfile` desse commit (sem registro de imagens intermediário).
- **FR-018**: Depois do deploy, o mesmo job da CI DEVE fazer uma conferência automática de fumaça
  (health 200 com o commit esperado em `version`), esperando o deploy terminar por um tempo
  máximo definido; se falhar ou passar do tempo, o job DEVE ficar vermelho.
- **FR-019**: As credenciais do job de deploy são duas, a URL do gancho de deploy do Render e a
  conexão com o banco de produção no Neon (para as migrations), e DEVEM ficar nos segredos do
  repositório no GitHub, nunca no código nem no log; só o job de deploy, na `main`, PODE lê-las;
  o job DEVE ter só as permissões que usa.

**Documentação da API (OpenAPI e Swagger)**

- **FR-020**: A API DEVE servir o schema OpenAPI gerado a partir do código e uma página
  interativa de documentação, ambos sob `/api/v1/` e públicos, sem token (exceção "documentação
  da API" da constituição P3), em todos os ambientes, inclusive produção. Nenhuma outra rota
  passa a ser pública. O schema DEVE sair em JSON. A página interativa responde 200 em HTML,
  por ser uma página para pessoas e não uma resposta de recurso da API (interpretação da P4
  confirmada no plan, ADR 0032); erros nessas duas rotas DEVEM sair no envelope JSON.
- **FR-021**: O schema DEVE descrever todas as rotas existentes (health, obter e renovar token,
  profissionais e consultas), com métodos, parâmetros de caminho e de consulta, corpos de pedido,
  respostas de sucesso e o esquema de autenticação por token (Bearer) nas rotas protegidas.
- **FR-022**: Cada operação DEVE listar as respostas de erro que pode dar, no envelope
  `{"error": {"code", "message", "details", "request_id"}}`, com os códigos (`code`) possíveis:
  400, 401, 404, 405 quando aplicável, 409, 415 quando aplicável, 429 e 500 (M-004, M-009, M-011,
  M-016). O 405 vale para qualquer método que a rota não aceita; por isso é descrito uma vez, na
  descrição geral do schema, e não em cada operação (o OpenAPI só lista métodos que existem;
  `research.md` R10).
- **FR-023**: O health DEVE aparecer com o 200 e o 503 descritos pelo corpo de saúde, e não pelo
  envelope de erro (constituição P4, M-004).
- **FR-024**: As rotas de token DEVEM aparecer sem exigência de autenticação, com o 401 de
  credencial inválida e o 429 do limite de pedidos de token (M-009).
- **FR-025**: As rotas de profissionais e de consultas DEVEM descrever o 409 `conflict` com os
  motivos de `details` de cada rota, como nos contratos das specs 003 e 004 (M-011, M-016): e-mail
  ou registro já cadastrado; horário que cruza outra consulta; consulta já começou; consulta
  cancelada; exclusão de profissional com consulta que ainda não terminou.
- **FR-026**: As listas de profissionais e de consultas DEVEM descrever os parâmetros de filtro,
  ordem e paginação, o formato da página e o 400 de parâmetro de lista repetido (M-016, ADR 0025).
- **FR-027**: O schema e a página DEVEM usar português do Brasil com linguagem neutra nas
  descrições (constituição P5 e P7), e nenhum exemplo PODE trazer dado pessoal real, segredo ou
  token válido.
- **FR-028**: Testes automáticos DEVEM conferir que o schema cobre todas as rotas da API e que cada
  rota protegida declara o 401, de forma que uma rota nova sem documentação faça a CI falhar.
- **FR-029**: A página de documentação DEVE funcionar em produção com HTTPS obrigatório, HSTS e a
  política de CORS da 002, sem liberar origem nova.

**Rollback e documentação do projeto**

- **FR-030**: `docs/ROLLBACK.md` DEVE descrever, em passos numerados: como identificar a última
  versão boa; como voltar o código; o que fazer com migrations já aplicadas (reverter, manter ou
  corrigir para a frente, e como escolher); como restaurar o banco para um momento anterior e qual
  a janela disponível; como conferir o resultado pelo health; como registrar o ocorrido.
- **FR-031**: O procedimento de rollback DEVE ser ensaiado uma vez em produção (ou num ambiente
  igual) durante esta spec, com o tempo medido registrado no documento.
- **FR-032**: O README DEVE trazer: o que a API faz; endereço de produção, da documentação e do
  schema; execução local com contêiner; testes; variáveis de ambiente (nomes e propósito); fluxo
  de CI e deploy; link para o rollback; como criar a primeira conta em produção; links para
  ROADMAP, decisões e ADRs.
- **FR-033**: Toda decisão técnica desta spec DEVE virar ADR a partir do número 0026, com a linha no
  índice de `docs/DECISOES_E_ERROS.md`; erros a partir de E-021 e melhorias a partir de M-022. As
  melhorias M-004, M-005, M-007, M-008, M-009, M-010, M-011 e M-016 DEVEM ser marcadas como
  resolvidas no mesmo PR, e os ADRs 0006, 0007, 0013, 0015 e 0019 DEVEM apontar para o ADR que
  fechou a pendência de cada um. Dependência nova DEVE ser
  registrada na tabela de dependências (constituição P8).
- **FR-034**: Nenhuma rota, regra de negócio, mensagem ou formato de resposta das specs 001 a 004
  PODE mudar nesta spec; os 437 testes existentes DEVEM continuar passando. Exceção prevista no
  contrato de configuração: a lista de variáveis obrigatórias de produção troca as `POSTGRES_*` por
  `DATABASE_URL` (FR-004), e os testes dessa lista ajustam os dados de entrada e a mensagem
  esperada, sem nenhum teste apagado nem afrouxado (achado I2 do analyze).

### Key Entities

- **Versão publicada**: o commit da `main` que passou na CI e está atendendo em produção;
  identificado pelo `version` do health. Cada deploy produz uma; o rollback volta a uma anterior.
- **Ambiente de produção**: serviço web na plataforma de hospedagem, banco gerenciado e o conjunto
  de variáveis de ambiente (segredos e configuração) que só existe na plataforma.
- **Schema OpenAPI**: descrição da API gerada do código; servida pela API e validada na CI.
- **Procedimento de rollback**: o documento `docs/ROLLBACK.md` com os passos e o tempo medido no
  ensaio.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% das rotas da API aparecem no schema, e 100% das rotas protegidas declaram o 401;
  a geração do schema termina sem erro nem alerta.
- **SC-002**: Do merge na `main` até o health de produção mostrar o novo commit passam no máximo
  15 min, com a CI incluída (medido em pelo menos um deploy real).
- **SC-003**: No ensaio, o rollback para a versão anterior (sem restauração de banco) leva no
  máximo 10 min, do início do procedimento até o health mostrar o commit anterior.
- **SC-004**: Em produção, com o serviço já ativo, o health responde 200 em até 1 s em 9 de 10
  chamadas seguidas, e responde 503 com corpo de saúde em até 4 s com o banco indisponível.
- **SC-005**: Uma pessoa sem contexto, seguindo só o README, sobe a API localmente e roda os testes
  em até 20 min (sem contar downloads), e faz uma chamada autenticada à produção pela página de
  documentação em até 5 min.
- **SC-006**: O quickstart da spec 004 (passos 1 a 13), executado contra produção, dá as mesmas
  respostas (status e envelope) que dá localmente.
- **SC-007**: Nenhum segredo de produção aparece no repositório, no histórico de commits da spec,
  na imagem nem nos logs da CI (conferido por busca antes do PR).
- **SC-008**: Os 437 testes existentes e os novos passam, com cobertura total de pelo menos 70%
  (meta de 85%, constituição P2).

## Assumptions

- Um único ambiente publicado (produção). Homologação (`APP_ENV=staging`) já é aceita pelas
  settings, mas não é criada nesta spec.
- Planos gratuitos do Render e do Neon (confirmado no clarify), adequados a um desafio técnico,
  com uma única instância do serviço web: o serviço e o banco podem
  ser suspensos sem uso, e a primeira chamada depois disso é mais lenta (registrado no README com
  o tempo medido). Sem domínio próprio: o endereço é o fornecido pela plataforma.
- A pessoa responsável cria as contas, o serviço e o banco nas plataformas e cadastra os segredos;
  os agentes só preparam a configuração versionada e os passos, e pedem confirmação antes de
  qualquer ação externa.
- O banco de produção começa vazio; não há migração de dados do ambiente local.
- CORS em produção começa sem nenhuma origem liberada; a spec 007 (página estática) acrescenta a
  origem dela.
- O monitoramento além do health da plataforma e dos logs do painel (alertas, métricas, rastreio)
  fica fora desta spec.
- Fora do escopo: cobrança com a Asaas (spec 006), página estática de CORS (spec 007), domínio
  próprio, homologação, revogação de token (M-001), `statement_timeout` no health (M-003, salvo se
  a medição do ADR 0006 mostrar que é necessário), retenção de dados (M-012, M-015) e restrição de
  sobreposição no banco (M-014).
