# Feature Specification: Fundação do serviço de consultas

**Feature Branch**: `001-fundacao`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Fundação do serviço de gerenciamento de consultas da Lacrei Saúde: subir de forma reproduzível com um comando, informar sua saúde (aplicação e banco), responder qualquer erro num formato previsível com identificador da requisição e verificar automaticamente cada alteração (estilo, testes, empacotamento). Fora de escopo: cadastros de domínio, autenticação e deploy em nuvem."

## Contexto

O serviço será avaliado por pessoas que clonam o repositório e o rodam do zero, e depois servirá
de base para integrações (pagamentos, deploy, monitoramento). Esta spec entrega só a fundação:
nenhum dado de domínio (profissionais, consultas) é criado aqui.

## Clarifications

### Session 2026-12-08

- Q: Quando o banco não responde na inicialização, quanto tempo a aplicação espera e o que faz ao
  esgotar o prazo? → A: Até 60 s (configurável), com nova tentativa a cada 1 s; ao esgotar,
  encerra com código de saída diferente de zero e mensagem dizendo que o banco não respondeu no
  prazo.
- Q: Quais campos a resposta de saúde (pública) traz? → A: Exatamente quatro chaves: `status`,
  `database`, `environment` e `version`. `status` e `database` valem `"ok"` ou `"unavailable"`;
  `version` vale `"dev"` quando não informada no empacotamento. Limite de 3 s na verificação do
  banco; 200 quando tudo está disponível, 503 quando o banco não está. Códigos legíveis por
  máquina ficam em inglês; mensagens para pessoas ficam em português.
- Q: O formato do identificador de requisição gerado pelo serviço fica na spec ou no plano? →
  A: No plano. A spec exige só que seja único e obedeça às mesmas regras do identificador aceito
  (até 128 caracteres entre letras, números, `-`, `_` e `.`).
- Q: O escopo desta spec está correto (CORS, limitação de taxa, cobertura mínima, checagem de
  segurança de produção)? → A: CORS e limitação de taxa (429) ficam fora e vão para a spec 002. A
  cobertura mínima de 70% na verificação automática fica dentro. A checagem de segurança de
  implantação para produção também sai e vai para a spec 002, junto com as proteções que ela
  exige (HSTS, redirecionamento para HTTPS, cookies seguros). Isso não conflita com a constituição:
  a regra vale para o ambiente de produção, que só passa a existir na spec de deploy, e a spec 002
  coloca a checagem na verificação automática antes disso.
- Q: O que conta como "empacotamento" na verificação automática? → A: Só construir a imagem de
  contêiner da aplicação, sem publicar. O teste de fumaça (subir a imagem e consultar a saúde)
  fica para a spec 005.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subir o serviço completo com um comando (Priority: P1)

A pessoa avaliadora clona o repositório, copia o arquivo de configuração de exemplo e executa um
único comando documentado no README. A aplicação e o banco de dados sobem juntos, a aplicação
espera o banco ficar disponível e passa a responder sem nenhum outro passo manual.

**Why this priority**: sem isso ninguém consegue avaliar nada; todas as outras histórias dependem
de o serviço estar no ar.

**Independent Test**: em uma máquina com apenas os pré-requisitos do README instalados, partir de
um clone limpo, copiar o arquivo de exemplo, rodar o comando e verificar que o serviço responde
no endereço documentado em menos de 5 minutos.

**Acceptance Scenarios**:

1. **Given** um clone limpo e os pré-requisitos do README instalados, **When** a pessoa copia o
   arquivo de configuração de exemplo e executa o comando único, **Then** aplicação e banco sobem
   e o serviço responde em menos de 5 minutos.
2. **Given** o banco ainda está inicializando, **When** a aplicação inicia, **Then** ela espera o
   banco ficar disponível antes de aceitar tráfego, sem falhar nem exigir reinício manual.
3. **Given** o repositório clonado, **When** alguém procura segredos versionados (chaves, senhas,
   tokens), **Then** não encontra nenhum, e cada configuração necessária está descrita no arquivo
   de exemplo.

---

### User Story 2 - Consultar a saúde do serviço (Priority: P2)

A pessoa operadora (ou um orquestrador de contêineres) consulta um endereço de saúde público e
recebe, em JSON, se a aplicação e o banco estão disponíveis, em qual ambiente o serviço roda e
qual versão do código está no ar.

**Why this priority**: é o primeiro sinal de que a fundação funciona e é o que orquestradores e
monitoramento usam para decidir reinicializações.

**Independent Test**: com o serviço no ar, consultar o endereço de saúde sem credenciais e
conferir `status` "ok", ambiente e versão; depois parar o banco e conferir `status` "unavailable"
com status HTTP de serviço indisponível (503).

**Acceptance Scenarios**:

1. **Given** aplicação e banco disponíveis, **When** alguém consulta o endereço de saúde sem
   autenticação, **Then** recebe sucesso (200) com `status` "ok", `database` "ok", o ambiente
   (`environment`) e a versão do código (`version`).
2. **Given** o banco não responde, **When** alguém consulta o endereço de saúde, **Then** recebe
   serviço indisponível (503) com `status` "unavailable" e `database` "unavailable", ainda com
   ambiente e versão, sem detalhes internos do banco.
3. **Given** o serviço roda em homologação, **When** alguém consulta o endereço de saúde,
   **Then** `environment` identifica o ambiente de homologação.

---

### User Story 3 - Erros sempre no mesmo formato (Priority: P2)

A pessoa cliente da API recebe qualquer erro (rota inexistente, método não permitido, falha
interna) no mesmo formato estruturado: código legível por máquina, mensagem em português,
detalhes opcionais e o identificador da requisição. Toda resposta, de sucesso ou erro, é JSON e
traz o identificador da requisição.

**Why this priority**: as specs seguintes (cadastros, pagamentos) dependem desse contrato; se ele
não existir desde o início, cada endpoint inventa o seu formato.

**Independent Test**: chamar uma rota inexistente, um método não permitido no endereço de saúde e
uma rota que provoca falha interna (em ambiente de teste); conferir o formato, o status, o
identificador e a ausência de detalhes internos.

**Acceptance Scenarios**:

1. **Given** o serviço no ar, **When** a pessoa chama uma rota inexistente, **Then** recebe 404
   em JSON no formato padrão, com código legível por máquina e mensagem em português.
2. **Given** o endereço de saúde aceita apenas consulta, **When** a pessoa usa outro método,
   **Then** recebe 405 no formato padrão.
3. **Given** uma falha inesperada durante o atendimento, **When** a resposta é gerada, **Then** a
   pessoa recebe 500 no formato padrão, sem stack trace, consultas ao banco ou caminhos de
   arquivo, e o erro fica registrado no log com o mesmo identificador da requisição.
4. **Given** a pessoa envia um identificador de requisição válido, **When** recebe a resposta,
   **Then** o mesmo identificador volta na resposta (cabeçalho e, em erros, no corpo).
5. **Given** a pessoa não envia identificador, **When** recebe a resposta, **Then** a resposta
   traz um identificador novo, gerado pelo serviço.

---

### User Story 4 - Verificação automática de cada alteração (Priority: P3)

A pessoa mantenedora envia uma alteração (push ou pull request) e o repositório executa
automaticamente verificação de estilo, testes com cobertura e empacotamento da aplicação. Qualquer
falha marca a verificação como reprovada.

**Why this priority**: protege as entregas seguintes contra regressões, mas o serviço já é
avaliável sem ela.

**Independent Test**: abrir um pull request com uma alteração que quebra o estilo (ou um teste) e
conferir que a verificação é reprovada; corrigir e conferir que é aprovada.

**Acceptance Scenarios**:

1. **Given** um push ou pull request, **When** a verificação roda, **Then** executa estilo,
   formatação, testes com cobertura e empacotamento.
2. **Given** uma alteração com erro de estilo, teste falhando, cobertura abaixo de 70% ou falha
   no empacotamento, **When** a verificação roda, **Then** ela é marcada como reprovada.

---

### Edge Cases

- **Banco fora do ar na inicialização**: a aplicação espera o banco, tentando de novo
  a cada 1 segundo, por até 60 segundos (valor configurável); se o prazo esgotar, encerra com
  código de saída diferente de zero e mensagem clara dizendo que o banco não respondeu no prazo,
  para que o orquestrador a reinicie.
- **Banco cai com o serviço já no ar**: o endereço de saúde passa a responder `status`
  "unavailable" (503); as demais rotas que precisam do banco respondem 500 no formato padrão, sem detalhes
  internos.
- **Banco lento**: a verificação do banco no endereço de saúde tem limite de 3 segundos; acima
  disso, conta como indisponível, para o endereço de saúde nunca ficar pendurado.
- **Configuração obrigatória ausente em produção** (ex.: chave secreta, hosts permitidos): o
  serviço se recusa a iniciar e informa qual variável falta, sem exibir valores de outras.
- **Identificador de requisição inválido** enviado pela pessoa cliente (vazio, maior que 128
  caracteres ou com caracteres fora de letras, números, `-`, `_` e `.`): é descartado e um novo é
  gerado, para evitar injeção em logs.
- **Rota inexistente sem credenciais**: responde 404 no formato padrão (não 401), já que nenhuma
  rota de domínio existe nesta spec.
- **Erro levantado fora da camada de API** (ex.: no roteamento ou em middleware): também volta em
  JSON no formato padrão, nunca em página HTML.
- **Versão do código desconhecida** (ex.: rodando localmente sem informação de build): o endereço
  de saúde informa `version` como "dev" em vez de falhar.

## Requirements *(mandatory)*

### Functional Requirements

**Subida reproduzível**

- **FR-001**: O serviço completo (aplicação + banco de dados) DEVE subir com um único comando a
  partir de um clone limpo, sendo copiar o arquivo de configuração de exemplo o único passo manual.
- **FR-002**: O arquivo de configuração de exemplo DEVE listar todas as configurações necessárias,
  cada uma com descrição, e valores que funcionam para avaliação local sem edição.
- **FR-003**: Nenhum segredo (chave secreta, senha, token) DEVE estar versionado no repositório.
- **FR-004**: A aplicação DEVE aguardar o banco ficar disponível antes de aceitar tráfego,
  tentando a cada 1 s, com prazo máximo configurável (padrão 60 s). Se o prazo esgotar, DEVE
  encerrar com código de saída diferente de zero e mensagem clara dizendo que o banco não
  respondeu no prazo.
- **FR-005**: Em produção, o serviço DEVE se recusar a iniciar quando faltar configuração
  obrigatória, indicando o nome da configuração ausente.
- **FR-006**: Em produção, o modo de depuração DEVE ficar desligado e os hosts aceitos DEVEM ser
  explícitos. A verificação de segurança de implantação da plataforma e as proteções que ela exige
  (HSTS, redirecionamento para HTTPS, cookies seguros) ficam para a spec 002.
- **FR-007**: O README DEVE descrever pré-requisitos, o passo a passo de subida e como conferir
  que o serviço está no ar.

**Saúde**

- **FR-008**: O serviço DEVE expor um endereço de saúde acessível sem autenticação, que aceita
  apenas consulta (leitura).
- **FR-009**: A resposta de saúde DEVE ter exatamente as chaves `status`, `database`,
  `environment` e `version`. DEVE responder 200 com `status` e `database` iguais a "ok" quando
  aplicação e banco estiverem disponíveis, e 503 com `status` e `database` iguais a
  "unavailable" quando o banco não responder em até 3 s.
- **FR-010**: `environment` DEVE identificar o ambiente (desenvolvimento, homologação ou
  produção) e `version` DEVE informar a versão do código em execução, valendo "dev" quando não
  informada no empacotamento.
- **FR-011**: A resposta de saúde NÃO DEVE expor detalhes internos (endereço do banco, mensagens
  de erro do banco, credenciais).

**Formato de respostas e erros**

- **FR-012**: Toda resposta do serviço, de sucesso ou erro, DEVE ser JSON, inclusive para erros
  gerados fora da camada de API.
- **FR-013**: Todo erro DEVE seguir o formato padrão com: código legível por máquina, mensagem em
  português do Brasil com linguagem neutra, detalhes (ou vazio) e identificador da requisição.
- **FR-014**: No mínimo os casos rota inexistente (404), método não permitido (405) e falha
  interna (500) DEVEM usar o formato padrão, cada um com seu código legível por máquina.
- **FR-015**: Respostas de erro NÃO DEVEM conter stack trace, consultas ao banco ou caminhos de
  arquivo, em nenhum ambiente exposto a clientes.
- **FR-016**: Toda falha inesperada DEVE ser registrada em log com o identificador da requisição,
  sem dados pessoais, corpo da requisição, senhas ou tokens.

**Identificador da requisição**

- **FR-017**: Toda resposta DEVE carregar o identificador da requisição em um cabeçalho.
- **FR-018**: Se a pessoa cliente enviar um identificador válido, o serviço DEVE reaproveitá-lo;
  caso contrário (ausente ou inválido), DEVE gerar um novo e único, que obedeça às mesmas regras
  do identificador aceito (até 128 caracteres entre letras, números, `-`, `_` e `.`). O formato
  concreto do identificador gerado é definido no plano.
- **FR-019**: O identificador DEVE aparecer nos registros de log daquela requisição, para ligar
  resposta e log.

**Verificação automática**

- **FR-020**: Cada push e cada pull request DEVEM disparar automaticamente verificação de estilo,
  de formatação, testes com cobertura e empacotamento da aplicação.
- **FR-021**: A verificação DEVE ser reprovada se qualquer etapa falhar, incluindo cobertura total
  abaixo de 70%.
- **FR-022**: Os testes DEVEM rodar contra o mesmo tipo de banco de dados usado em produção.

### Key Entities

- **Estado de saúde**: resultado de uma consulta ao endereço de saúde. Atributos: status geral
  (`status`: "ok" ou "unavailable"), estado do banco (`database`: "ok" ou "unavailable"),
  ambiente (`environment`) e versão do código (`version`, "dev" quando não informada). Não é
  persistido.
- **Erro padronizado**: corpo de qualquer resposta de erro. Atributos: código legível por máquina,
  mensagem em português, detalhes (opcional), identificador da requisição.
- **Identificador da requisição**: valor que acompanha uma requisição de ponta a ponta (cabeçalho
  de entrada, cabeçalho de resposta, corpo de erro e log). Até 128 caracteres seguros.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Uma pessoa que nunca viu o projeto, seguindo só o README, tem o serviço respondendo
  em menos de 5 minutos a partir de um clone limpo (excluído o tempo de instalar os
  pré-requisitos), com 1 passo manual (copiar o arquivo de exemplo) e 1 comando.
- **SC-002**: O endereço de saúde responde em menos de 1 segundo com banco disponível e em no
  máximo 4 segundos com banco indisponível.
- **SC-003**: 100% das respostas de erro dos casos 404, 405 e 500 seguem o formato padrão e trazem
  o identificador da requisição, verificado por testes automatizados.
- **SC-004**: 0 respostas de erro contêm stack trace, consulta ao banco ou caminho de arquivo,
  verificado por testes automatizados.
- **SC-005**: 0 segredos versionados no repositório.
- **SC-006**: 100% dos pushes e pull requests passam pela verificação automática, e uma alteração
  que quebra estilo, testes, cobertura ou empacotamento é reprovada em todas as tentativas.
- **SC-007**: Cobertura de testes da fundação igual ou acima de 70% (meta: 85%).

## Assumptions

- Pré-requisitos da pessoa avaliadora: Git e um ambiente de contêineres com orquestração local
  instalados; o tempo de instalá-los não conta para os 5 minutos. A primeira subida pode baixar
  imagens, o que depende da conexão; os 5 minutos consideram uma conexão doméstica comum.
- O ambiente ("desenvolvimento", "homologação", "produção") e a versão do código são informados
  por configuração no momento da implantação ou do empacotamento; o serviço não os descobre
  sozinho.
- O prazo de espera pelo banco (60 s), o limite da verificação de saúde (3 s) e o tamanho máximo
  do identificador da requisição (128 caracteres) são padrões razoáveis e podem ser ajustados no
  plano sem mudar a spec.
- "Empacotamento" significa só gerar a imagem de contêiner da aplicação com sucesso; publicar a
  imagem em um registro faz parte do deploy, fora de escopo. O teste de fumaça (subir a imagem e
  consultar a saúde na verificação automática) fica para a spec 005.
- Códigos legíveis por máquina (chaves e valores da resposta de saúde, códigos de erro) ficam em
  inglês; mensagens para pessoas ficam em português do Brasil.
- A mensagem em português do erro é genérica e segura (ex.: "Recurso não encontrado."); detalhes
  técnicos ficam só no log.
- A configuração de origens permitidas para navegadores (CORS) não é necessária nesta spec, pois
  não há cliente web; ela entra na spec 002 e seguirá a constituição (só origens listadas em
  variável de ambiente).
- Fora de escopo: cadastros de domínio (profissionais, consultas), autenticação e emissão de
  tokens, deploy em nuvem e monitoramento externo. Vão para a spec 002: CORS, limitação de taxa
  (429), a verificação de segurança de implantação para produção e as proteções que ela exige
  (HSTS, redirecionamento para HTTPS, cookies seguros).
