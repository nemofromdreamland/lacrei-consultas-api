# Feature Specification: Segurança, autenticação e logs

**Feature Branch**: `002-seguranca-auth-logs`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Segurança, autenticação e logs da API de consultas. Deve cobrir: autenticação JWT (djangorestframework-simplejwt) para obter e renovar token, com as rotas de token públicas e todo o resto exigindo autenticação; CORS com lista explícita de origens por variável de ambiente, nunca `*`; SanitizedCharField para todo texto de entrada (constituição P3); throttling ativo, respondendo 429 no envelope de erro existente; logs de acesso em JSON estruturado, com request_id, sem corpo da requisição, cabeçalho Authorization, senha, token ou dados pessoais. Pendências herdadas da 001: `manage.py check --deploy` sem alertas rodando na CI (seção Vigência da constituição 1.1.0); HSTS, redirecionamento para HTTPS e cookies seguros em produção (FR-006 da 001); M-006 de docs/DECISOES_E_ERROS.md (o log de erro inesperado não pode expor a mensagem da exceção quando ela trouxer dados pessoais). Fora de escopo: profissionais e consultas (specs 003 e 004), deploy, rollback e schema OpenAPI (spec 005), pagamentos (006)."

## Contexto

A spec 001 entregou a fundação: serviço no ar com um comando, endereço de saúde, envelope de erro
único com identificador da requisição e verificação automática. Hoje a permissão padrão já nega
tudo, exceto o endereço de saúde, mas ainda não existe forma de se autenticar.

Esta spec cria a camada de segurança que as specs de domínio (003 profissionais, 004 consultas,
006 pagamentos) vão usar: obter e renovar credenciais de acesso, limitar abuso, aceitar só
navegadores de origens autorizadas, limpar o texto que entra, registrar cada acesso sem expor
dados pessoais e endurecer a configuração de produção. Nenhum dado de domínio é criado aqui.

## Clarifications

### Session 2026-12-09

- Q: Quando um campo de texto chega com marcação HTML, a API recusa a requisição ou remove a
  marcação e aceita o resto? → A: Recusa com 400 `validation_error`, indicando o campo. Nada é
  removido em silêncio.
- Q: Quanto tempo valem os tokens de acesso e de renovação, e o de renovação é trocado a cada
  uso? → A: Acesso 15 min, renovação 24 h, sem rotação. Os dois valores são configuráveis por
  variável de ambiente.
- Q: O registro de acesso traz um identificador interno da conta autenticada? → A: Não. Nenhum
  registro identifica a conta (nem por identificador interno); o identificador da requisição é o
  único elo entre resposta e log.
- Q: A senha fica fora da regra de texto, mesmo com a constituição P3 pedindo sanitização de toda
  entrada? → A: Sim. A senha só tem tamanho máximo verificado e nunca é alterada: ela nunca é
  exibida, guardada como texto nem registrada em log, então o risco que a sanitização combate não
  se aplica a ela. (Atualizado depois do `/speckit-analyze`, achado D1: a decisão original era
  registrar a isenção só em ADR, sem emenda; isso contrariava a Governance da constituição. A
  exceção passou a constar da P3 na constituição 1.2.0, e o ADR desta spec explica a decisão.)
- Q: Em produção, o endereço de saúde continua respondendo por HTTP sem redirecionar para HTTPS?
  → A: Sim. O endereço de saúde é a única rota isenta do redirecionamento (responde por HTTP e por
  HTTPS); todas as outras redirecionam. A spec 005 confirma o comportamento da plataforma e pode
  retirar a exceção.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Obter e renovar credencial de acesso (Priority: P1)

A pessoa cliente da API (um sistema integrado ou a equipe da Lacrei Saúde) tem uma conta criada
pela equipe de operação. Ela envia nome de usuário e senha ao endereço de obtenção de token e
recebe um par de tokens: um de acesso, de vida curta, que vai em cada chamada às rotas
protegidas, e um de renovação, de vida mais longa, que serve só para obter um novo token de
acesso sem reenviar a senha.

**Why this priority**: sem isso nenhuma rota de domínio das specs 003 a 006 pode ser usada, já
que todas exigem autenticação.

**Independent Test**: com uma conta criada pelo comando de administração, obter o par de tokens,
chamar uma rota protegida com o token de acesso (sucesso), chamar a mesma rota sem token (401),
renovar o token de acesso com o de renovação e conferir que o novo token funciona.

**Acceptance Scenarios**:

1. **Given** uma conta ativa, **When** a pessoa envia nome de usuário e senha corretos ao
   endereço de obtenção de token, sem estar autenticada, **Then** recebe 200 com um token de
   acesso e um token de renovação.
2. **Given** um token de acesso válido, **When** a pessoa chama uma rota protegida enviando-o,
   **Then** a chamada é aceita.
3. **Given** nenhuma credencial, **When** a pessoa chama uma rota protegida, **Then** recebe 401
   no envelope de erro (`not_authenticated`).
4. **Given** um token de renovação válido, **When** a pessoa o envia ao endereço de renovação,
   **Then** recebe 200 com um novo token de acesso.
5. **Given** nome de usuário inexistente, senha errada ou conta inativa, **When** a pessoa pede um
   token, **Then** recebe 401 no envelope de erro com a mesma mensagem nos três casos, sem
   revelar qual deles ocorreu.
6. **Given** um token de acesso expirado, adulterado ou malformado, **When** a pessoa chama uma
   rota protegida, **Then** recebe 401 no envelope de erro.
7. **Given** um token de renovação expirado, adulterado ou um token de acesso no lugar dele,
   **When** a pessoa pede renovação, **Then** recebe 401 no envelope de erro.

---

### User Story 2 - Rastrear cada acesso sem expor dados pessoais (Priority: P1)

A pessoa operadora precisa saber o que aconteceu com uma requisição específica (quem reclamou
informa o identificador da requisição que veio na resposta). Cada requisição atendida gera um
registro de acesso estruturado, legível por máquina, com o identificador da requisição, o
método, o caminho, o status e o tempo de resposta. Nenhum registro, de acesso ou de erro, traz
corpo da requisição, credenciais, tokens, senhas ou dados pessoais.

**Why this priority**: a API vai tratar dados de saúde (specs 003 e 004); os registros precisam
nascer seguros antes do primeiro dado de domínio, e o M-006 da 001 ficou pendente para cá.

**Independent Test**: fazer requisições de sucesso, de erro e de obtenção de token (com senha e
cabeçalho de autorização) e conferir nos registros: um registro de acesso por requisição, em
formato estruturado, com o identificador igual ao da resposta, e nenhuma ocorrência da senha, do
token, do conteúdo do cabeçalho de autorização ou do corpo enviado. Provocar uma falha inesperada
cuja mensagem contém um dado pessoal e conferir que o dado não aparece no registro.

**Acceptance Scenarios**:

1. **Given** o serviço no ar, **When** qualquer requisição é atendida (sucesso ou erro), **Then**
   é gerado exatamente um registro de acesso estruturado com identificador da requisição,
   método, caminho (sem parâmetros de consulta), status HTTP e duração em milissegundos.
2. **Given** uma requisição de obtenção de token, **When** os registros são inspecionados,
   **Then** não contêm a senha, o nome de usuário, os tokens emitidos nem o corpo enviado.
3. **Given** uma requisição com cabeçalho de autorização, **When** os registros são inspecionados,
   **Then** o conteúdo do cabeçalho não aparece em nenhum registro.
4. **Given** uma falha inesperada cuja mensagem interna contém um dado pessoal (ex.: um e-mail),
   **When** o erro é registrado, **Then** o registro traz o tipo do erro, o local da falha e o
   identificador da requisição, mas não a mensagem original nem o dado pessoal.
5. **Given** uma requisição com parâmetros de consulta, **When** o acesso é registrado, **Then**
   os parâmetros não aparecem no registro.

---

### User Story 3 - Limitar abuso com resposta 429 previsível (Priority: P2)

Quem tenta adivinhar senhas ou sobrecarregar a API é barrado depois de um número de requisições
por janela de tempo e recebe 429 no envelope de erro, com a indicação de quando pode tentar de
novo. O endereço de obtenção de token tem um limite mais apertado que as demais rotas, porque é
onde ataques de força bruta acontecem.

**Why this priority**: protege as credenciais e a disponibilidade, mas o serviço já é utilizável
sem ela.

**Independent Test**: com limites baixos configurados para o teste, exceder o limite do endereço
de token e de uma rota protegida e conferir 429 no envelope, com o tempo de espera informado.

**Acceptance Scenarios**:

1. **Given** uma origem que excedeu o limite de pedidos de token na janela, **When** faz mais um
   pedido, **Then** recebe 429 no envelope de erro (`throttled`) com cabeçalho informando em
   quantos segundos pode tentar de novo, mesmo com credenciais corretas.
2. **Given** uma pessoa autenticada que excedeu o limite geral, **When** faz mais uma chamada,
   **Then** recebe 429 no envelope de erro com o tempo de espera.
3. **Given** a janela de tempo terminou, **When** a mesma origem faz uma nova requisição, **Then**
   ela é atendida normalmente.

---

### User Story 4 - Aceitar navegadores só de origens autorizadas (Priority: P2)

Uma aplicação web hospedada em um endereço autorizado pela equipe chama a API pelo navegador. A
API informa ao navegador que aquela origem pode ler as respostas; qualquer outra origem não
recebe essa autorização. A lista de origens vem da configuração do ambiente e nunca aceita
"qualquer origem".

**Why this priority**: só importa quando existir cliente web (spec 007, opcional), mas a regra
precisa estar certa desde já para não ser afrouxada depois.

**Independent Test**: com uma origem configurada, simular uma chamada de navegador dessa origem e
de outra não listada, inclusive a verificação prévia que o navegador faz antes de chamadas com
autorização, e conferir quem recebe a permissão.

**Acceptance Scenarios**:

1. **Given** a origem A está na lista configurada, **When** um navegador em A chama a API,
   **Then** a resposta autoriza a origem A.
2. **Given** a origem B não está na lista, **When** um navegador em B chama a API, **Then** a
   resposta não traz autorização para B.
3. **Given** a origem A está na lista, **When** o navegador faz a verificação prévia de uma
   chamada a rota protegida (sem credencial, como os navegadores fazem), **Then** a verificação é
   respondida com sucesso e autoriza o cabeçalho de autorização, sem exigir autenticação.
4. **Given** a configuração de origens contém o valor "qualquer origem" (`*`), **When** o serviço
   inicia, **Then** ele se recusa a iniciar e diz qual configuração está inválida.

---

### User Story 5 - Texto de entrada limpo e com tamanho máximo (Priority: P2)

Toda entrada de texto da API passa por uma regra única: sem marcação HTML, sem caracteres de
controle, sem espaços sobrando nas pontas e com tamanho máximo. As specs de domínio (nome social,
observações de consulta etc.) reaproveitam essa regra em vez de reinventá-la.

**Why this priority**: é exigência da constituição (P3) e pré-requisito das specs 003 e 004, mas
nesta spec só o endereço de token recebe texto.

**Independent Test**: validar textos com marcação HTML, caracteres de controle, espaços nas
pontas e acima do tamanho máximo com a regra reutilizável, e conferir o resultado de cada caso;
enviar ao endereço de token um nome de usuário com marcação e com tamanho excessivo.

**Acceptance Scenarios**:

1. **Given** um texto com marcação HTML, **When** passa pela regra de texto, **Then** é recusado
   com 400 (`validation_error`) indicando o campo, sem nenhuma parte do texto ser removida ou
   aceita.
2. **Given** um texto com caracteres de controle (exceto quebra de linha e tabulação nos campos
   que aceitam várias linhas), **When** passa pela regra, **Then** é recusado com 400 indicando o
   campo.
3. **Given** um texto com espaços nas pontas, **When** passa pela regra, **Then** os espaços são
   removidos e o restante é aceito.
4. **Given** um texto acima do tamanho máximo do campo, **When** passa pela regra, **Then** é
   recusado com 400 indicando o campo e o limite.

---

### User Story 6 - Produção endurecida e verificada a cada alteração (Priority: P3)

A pessoa mantenedora quer ter certeza de que a configuração de produção segue as recomendações de
segurança da plataforma antes de existir um ambiente de produção (spec 005). A verificação
automática passa a rodar a checagem de segurança de implantação com a configuração de produção e
reprova a alteração que gerar qualquer alerta. Em produção, o serviço só atende por HTTPS:
redireciona HTTP para HTTPS, instrui os navegadores a usar só HTTPS (HSTS) e marca os cookies que
emitir como seguros.

**Why this priority**: cumpre a seção Vigência da constituição (desde a 1.1.0) e o FR-006 da 001, mas não
muda o comportamento visível em desenvolvimento.

**Independent Test**: rodar a checagem de segurança de implantação com a configuração de produção
e conferir zero alertas; desligar localmente uma das proteções e conferir que o mesmo comando
que a verificação automática roda termina com falha; em configuração de produção, chamar a API
por HTTP e conferir o redirecionamento.

**Acceptance Scenarios**:

1. **Given** a configuração de produção, **When** a checagem de segurança de implantação roda,
   **Then** termina sem nenhum alerta.
2. **Given** uma alteração que desliga uma proteção exigida pela checagem, **When** a verificação
   automática roda, **Then** é reprovada.
3. **Given** o serviço com configuração de produção, **When** recebe uma requisição por HTTP,
   **Then** responde com redirecionamento permanente para o mesmo endereço em HTTPS, exceto no
   endereço de saúde, que responde normalmente.
4. **Given** o serviço com configuração de produção, **When** responde por HTTPS, **Then** a
   resposta traz a instrução HSTS.
5. **Given** o serviço em desenvolvimento, **When** recebe requisições por HTTP, **Then** atende
   normalmente, sem redirecionar.

---

### Edge Cases

- **Rota inexistente sem credenciais**: continua respondendo 404 no envelope (como na 001), não
  401, para não exigir autenticação de algo que não existe.
- **Endereço de saúde**: continua público e não sofre limite de requisições, porque
  orquestradores o consultam a cada poucos segundos; em produção, é a única rota isenta do
  redirecionamento para HTTPS, para as verificações internas da plataforma e do contêiner, que
  chegam por HTTP, não falharem com o redirecionamento (a spec 005 confirma e pode retirar a
  exceção).
- **Endereços de token com método diferente de envio (POST)**: 405 no envelope.
- **Corpo do pedido de token vazio, sem campos obrigatórios ou não-JSON**: 400 no envelope
  (`validation_error` ou `parse_error`), sem 500.
- **Senha**: nunca é alterada pela regra de texto (remover espaços ou marcação mudaria a senha da
  pessoa); só tem tamanho máximo verificado. Nome de usuário passa pela regra de texto.
- **Cabeçalho de autorização com esquema errado** (ex.: `Basic`) **ou sem o token**: 401 no
  envelope, com o cabeçalho que indica o esquema esperado.
- **Conta desativada depois de emitir tokens**: o token de acesso deixa de ser aceito e a renovação
  é recusada (401).
- **Pedidos de token com credenciais erradas**: contam para o limite do endereço de token, para
  frear força bruta.
- **Pessoa autenticada e anônima atrás do mesmo endereço IP**: o limite de quem está autenticado
  é contado por conta; o de quem não está, por endereço de origem.
- **Lista de origens vazia ou ausente**: nenhuma origem de navegador é autorizada; o serviço
  inicia normalmente.
- **Origem configurada com formato inválido** (sem esquema `http://`/`https://`, com caminho ou
  barra final): o serviço se recusa a iniciar e diz qual valor está inválido.
- **Falha inesperada antes de identificar a requisição** ou fora da camada de API: o registro de
  erro também omite a mensagem original da exceção.
- **Registros gerados pelo Django** (ex.: aviso de requisição suspeita, erro interno do
  servidor): saem no mesmo formato estruturado e seguem as mesmas regras de omissão. A mensagem
  desses avisos é a do próprio Django e pode citar um valor técnico da requisição (ex.: o
  cabeçalho `Host` recusado), nunca credencial, corpo ou dado pessoal.
- **Valores de configuração de segurança em produção** (ex.: duração do HSTS): vêm com padrão
  seguro e podem ser ajustados por variável de ambiente sem gerar alerta na checagem.

## Requirements *(mandatory)*

### Functional Requirements

**Autenticação**

- **FR-001**: O serviço DEVE oferecer um endereço público de obtenção de token que recebe nome de
  usuário e senha e, se a conta existir, estiver ativa e a senha conferir, responde 200 com um
  token de acesso e um token de renovação.
- **FR-002**: O serviço DEVE oferecer um endereço público de renovação que recebe um token de
  renovação válido e responde 200 com um novo token de acesso.
- **FR-003**: O token de acesso DEVE valer 15 minutos e o de renovação 24 horas, ambos
  configuráveis por variável de ambiente. A renovação NÃO DEVE emitir novo token de renovação
  (sem rotação): o mesmo token de renovação serve até expirar, já que a revogação é a melhoria
  M-001 e não entra nesta spec.
- **FR-004**: Credenciais inválidas (usuário inexistente, senha errada, conta inativa) DEVEM
  resultar em 401 no envelope de erro, com a mesma mensagem e o mesmo código para os três casos.
- **FR-005**: Toda rota, exceto obtenção e renovação de token e endereço de saúde, DEVE continuar
  exigindo autenticação; sem credencial válida, a resposta DEVE ser 401 no envelope de erro.
- **FR-006**: Token expirado, adulterado, malformado ou do tipo errado (renovação usado como
  acesso e vice-versa) DEVE resultar em 401 no envelope de erro, sem detalhes do motivo técnico.
- **FR-007**: Contas DEVEM ser criadas só pela equipe de operação, pelo comando de administração
  já documentado; não há cadastro público nesta spec.

**Limite de requisições**

- **FR-008**: O serviço DEVE limitar o número de requisições por janela de tempo, com limites
  distintos para: pedidos ao endereço de token (por endereço de origem, mais restrito),
  requisições anônimas (por endereço de origem) e requisições autenticadas (por conta).
- **FR-009**: Ao exceder um limite, a resposta DEVE ser 429 no envelope de erro (`throttled`), com
  cabeçalho indicando em quantos segundos tentar de novo.
- **FR-010**: Os limites DEVEM ser configuráveis por variável de ambiente, com padrões definidos no
  plano e documentados no arquivo de exemplo.
- **FR-011**: O endereço de saúde NÃO DEVE sofrer limite de requisições.

**Origens de navegador (CORS)**

- **FR-012**: O serviço DEVE autorizar chamadas de navegador apenas das origens listadas na
  variável de ambiente `CORS_ALLOWED_ORIGINS` (constituição P3); origens fora da lista não recebem
  autorização.
- **FR-013**: O serviço DEVE se recusar a iniciar se a lista contiver `*` ou uma origem em formato
  inválido, indicando o valor problemático; lista vazia significa nenhuma origem autorizada.
- **FR-014**: A verificação prévia do navegador (preflight) de uma origem autorizada DEVE ser
  respondida sem exigir autenticação e DEVE permitir o envio do cabeçalho de autorização e do
  identificador da requisição; o identificador DEVE ser legível pelo navegador na resposta.
- **FR-015**: O serviço NÃO DEVE autorizar envio de cookies de navegador entre origens (a
  autenticação é por token no cabeçalho).

**Texto de entrada**

- **FR-016**: O serviço DEVE ter uma regra única e reutilizável para campos de texto de entrada
  que: remove espaços nas pontas; recusa caracteres de controle (exceto quebra de linha e
  tabulação em campos de várias linhas); recusa marcação HTML (nunca a remove em silêncio); e recusa
  texto acima do tamanho máximo do campo, sempre com 400 no envelope indicando o campo.
- **FR-017**: Todo campo de texto de entrada da API DEVE usar essa regra, exceto senhas, que só
  têm tamanho máximo verificado e nunca são alteradas nem recusadas pela regra de texto. Essa
  exceção está prevista na P3 desde a constituição 1.2.0 e DEVE ser explicada em ADR desta spec,
  com a justificativa (a senha nunca é exibida, guardada como texto nem registrada em log).
- **FR-018**: Tentativas de burlar a regra com HTML codificado (ex.: entidades como `&lt;script&gt;`)
  ou com marcação incompleta DEVEM ter o mesmo tratamento que marcação comum.

**Registros (logs)**

- **FR-019**: Cada requisição atendida DEVE gerar exatamente um registro de acesso, em formato
  estruturado legível por máquina (um objeto JSON por linha), com: data e hora, nível,
  identificador da requisição, método, caminho sem parâmetros de consulta, status HTTP e duração
  em milissegundos.
- **FR-020**: Todos os registros da aplicação e do Django (acesso, erros, avisos de segurança)
  DEVEM sair no mesmo formato estruturado, com o identificador da requisição quando houver.
  Exceção: as linhas de início e parada dos processos do servidor de aplicação (gunicorn), que
  não trazem dados de requisição, continuam em texto.
- **FR-021**: Nenhum registro DEVE conter: corpo da requisição ou da resposta, cabeçalho de
  autorização, cookies, senhas, tokens, parâmetros de consulta, dados pessoais ou qualquer
  identificação da conta autenticada (nem nome de usuário, nem identificador interno).
- **FR-022**: O registro de falha inesperada DEVE trazer o tipo do erro, o local da falha
  (sequência de chamadas) e o identificador da requisição, sem a mensagem original da exceção e
  sem valores de variáveis (resolve a M-006).
- **FR-023**: Falhas de autenticação DEVEM ser registradas como aviso, com identificador da
  requisição e motivo genérico, sem o nome de usuário informado.

**Produção**

- **FR-024**: Com a configuração de produção, a checagem de segurança de implantação da plataforma
  DEVE terminar sem alertas.
- **FR-025**: A verificação automática de cada push e pull request DEVE rodar essa checagem com a
  configuração de produção e DEVE ser reprovada se houver qualquer alerta.
- **FR-026**: Em produção, o serviço DEVE redirecionar requisições HTTP para HTTPS, enviar a
  instrução HSTS e marcar como seguros todos os cookies que emitir. O endereço de saúde é a única
  exceção ao redirecionamento: responde por HTTP e por HTTPS.
- **FR-027**: Em desenvolvimento e nos testes, nenhuma dessas proteções de HTTPS DEVE impedir o uso
  por HTTP local.

**Documentação**

- **FR-028**: O arquivo de configuração de exemplo DEVE descrever cada variável nova (origens
  permitidas, limites de requisição, durações de token e configurações de HTTPS), com valores que
  funcionam localmente sem edição.
- **FR-029**: O README DEVE explicar como criar uma conta, obter e renovar tokens e como enviar o
  token de acesso às rotas protegidas (cabeçalho e exemplos de linha de comando). Como esta spec
  não cria rota protegida de domínio, o exemplo de chamada a uma rota protegida que responde com
  sucesso entra no README da spec 003.

### Key Entities

- **Conta de acesso**: identidade que pode obter tokens. Atributos relevantes: nome de usuário,
  senha (guardada só em forma irreversível), situação ativa ou inativa. Criada pela equipe de
  operação; não é a pessoa profissional nem a paciente das specs seguintes.
- **Token de acesso**: credencial de vida curta enviada a cada chamada protegida. Não é guardado
  pelo serviço.
- **Token de renovação**: credencial de vida mais longa usada só para obter novo token de acesso.
  Nesta spec, não é revogável (ver M-001).
- **Registro de acesso**: linha estruturada por requisição (data e hora, nível, identificador da
  requisição, método, caminho, status, duração). Não guarda nada do conteúdo da requisição.
- **Lista de origens autorizadas**: configuração do ambiente com as origens de navegador aceitas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Uma pessoa com conta criada, seguindo só o README, obtém e renova um token em menos
  de 5 minutos. O uso do token numa rota protegida é verificado pelos testes automatizados nesta
  spec (rota protegida só de teste) e pelo README a partir da spec 003.
- **SC-002**: 100% das rotas, exceto as 3 públicas (obtenção de token, renovação e saúde),
  respondem 401 sem credencial, verificado por testes automatizados.
- **SC-003**: 0 ocorrências de senha, token, conteúdo do cabeçalho de autorização, corpo da
  requisição, parâmetros de consulta ou dado pessoal de teste nos registros gerados pela suíte de
  testes de logs, verificado por busca automática nos registros capturados.
- **SC-004**: 100% das requisições atendidas nos testes geram exatamente 1 registro de acesso
  estruturado, cujo identificador é igual ao da resposta.
- **SC-005**: Ao exceder o limite do endereço de token, 100% das requisições seguintes na mesma
  janela recebem 429 no envelope, inclusive com credenciais corretas.
- **SC-006**: A checagem de segurança de implantação com a configuração de produção termina com 0
  alertas, e a verificação automática é reprovada em 100% das alterações que introduzem um alerta.
- **SC-007**: 0 origens fora da lista recebem autorização de navegador, verificado por testes.
- **SC-008**: Cobertura de testes total continua igual ou acima de 70% (meta: 85%).

## Assumptions

- A autenticação usa nome de usuário e senha das contas do próprio serviço, criadas pelo comando
  de administração já citado no AGENTS.md; não há cadastro público, recuperação de senha, logout
  nem revogação de token nesta spec (revogação é a melhoria M-001).
- Como ainda não existe rota de domínio protegida, o comportamento "token válido é aceito" e os
  limites para pessoas autenticadas são verificados com uma rota protegida que existe só nos
  testes; nenhuma rota nova de domínio é exposta.
- Os valores padrão dos limites de requisição e da duração do HSTS ficam no plano; para orientação,
  algo na ordem de 5 pedidos de token por minuto por origem, 60 requisições anônimas e 1000
  autenticadas por hora. Valores ficam em variáveis de ambiente para a spec 005 ajustar.
- A contagem dos limites fica na memória de cada processo do servidor; com mais de um processo, o
  limite efetivo pode ser multiplicado pelo número de processos. Um armazenamento compartilhado
  fica para quando houver mais de uma instância (spec 005).
- "Cookies seguros" vale para qualquer cookie que o serviço venha a emitir; a API autentica por
  token no cabeçalho e não depende de cookies.
- As proteções de produção valem também para homologação (`APP_ENV=staging`), que usa a mesma
  configuração de produção desde a 001.
- O serviço fica atrás de um proxy que termina o HTTPS (como nas plataformas de deploy previstas
  para a 005); o reconhecimento de que a requisição original foi HTTPS é detalhado no plano.
- O registro de acesso substitui o log de acesso do servidor de aplicação, que a 001 deixou
  desligado (ADR 0008), para haver um único registro por requisição.
- Códigos legíveis por máquina (chaves dos registros, códigos de erro) ficam em inglês; mensagens
  para pessoas ficam em português do Brasil, com linguagem neutra.
- Fora de escopo: profissionais e consultas (specs 003 e 004), deploy, rollback e schema OpenAPI
  (spec 005), pagamentos e o token secreto do webhook (spec 006), página estática de demonstração
  do CORS (spec 007).
