# Feature Specification: Cadastro de profissionais de saúde

**Feature Branch**: `003-profissionais`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "003-profissionais — CRUD de profissionais de saúde. App apps/profissionais/ com modelo, serializers, viewset, filtros e testes. Rotas em /api/v1/profissionais/, PK UUID, todas protegidas por JWT (autenticação da spec 002). Constituição P5: nome social é o campo principal de identificação; nome civil não é coletado; só os dados necessários (LGPD). Campos de partida, a fechar no clarify: nome social, profissão, endereço e contato. Todo texto com SanitizedCharField; erros no envelope padrão; regras em services.py. Testes APITestCase cobrindo caminho feliz, 400, 404, 401 e 409 se houver regra de negócio (ex.: duplicidade). Cobertura total >= 70%. Fora de escopo: consultas (004), schema OpenAPI e deploy (005, M-004/M-009), pagamentos (006). Branch 003-profissionais."

## Contexto

A spec 001 entregou a fundação (serviço no ar, saúde, envelope de erro, CI) e a 002 a camada de
segurança (token de acesso, limites, CORS, regra de texto, logs em JSON). Ainda não existe nenhum
dado de domínio.

Esta spec cria o primeiro: o cadastro de profissionais de saúde que atendem pela Lacrei Saúde. A
spec 004 (consultas) vai ligar cada consulta a uma pessoa profissional deste cadastro, e a 006
(pagamentos) vai usar o cadastro para a divisão de valores. O cadastro segue a missão da Lacrei:
a pessoa profissional é identificada pelo nome social, o nome civil nunca é pedido e só entram os
dados que o atendimento precisa (constituição P5, LGPD).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cadastrar e consultar uma pessoa profissional (Priority: P1)

A pessoa cliente da API (a equipe da Lacrei Saúde ou um sistema integrado), autenticada com o
token da spec 002, cadastra uma pessoa profissional de saúde informando nome social, profissão,
endereço e contato. Recebe o cadastro criado, com um identificador próprio, e consegue buscá-lo
depois por esse identificador.

**Why this priority**: sem cadastrar e ler uma pessoa profissional não há o que listar, editar,
excluir nem ligar a uma consulta (spec 004).

**Independent Test**: com um token válido, criar um cadastro, conferir o 201 com o identificador,
buscar o cadastro pelo identificador e conferir que os dados voltam iguais aos enviados (depois da
remoção de espaços nas pontas).

**Acceptance Scenarios**:

1. **Given** um token de acesso válido, **When** a pessoa envia um cadastro completo e válido,
   **Then** recebe 201 com o cadastro criado, incluindo o identificador gerado pelo serviço.
2. **Given** um cadastro existente, **When** a pessoa o busca pelo identificador, **Then** recebe
   200 com os dados do cadastro.
3. **Given** um identificador que não corresponde a nenhum cadastro (ou que não tem o formato de
   identificador), **When** a pessoa o busca, **Then** recebe 404 no envelope de erro
   (`not_found`).
4. **Given** um cadastro sem campo obrigatório, com texto acima do tamanho máximo, com HTML ou com
   caractere de controle, **When** a pessoa o envia, **Then** recebe 400 no envelope de erro
   (`validation_error`), com o campo problemático em `details`, e nada é gravado.
5. **Given** nenhuma credencial ou um token inválido, **When** a pessoa tenta criar ou buscar um
   cadastro, **Then** recebe 401 no envelope de erro, e nada é gravado.
6. **Given** um cadastro com um campo de nome civil (ou qualquer campo que não faz parte do
   cadastro), **When** a pessoa o envia, **Then** esse campo não é gravado nem devolvido.

---

### User Story 2 - Listar profissionais (Priority: P1)

A pessoa cliente lista os cadastros de profissionais para escolher quem vai atender uma consulta,
podendo restringir a lista pelos critérios definidos no clarify.

**Why this priority**: a escolha da pessoa profissional numa consulta (spec 004) depende de achar
o cadastro sem saber o identificador.

**Independent Test**: com alguns cadastros criados, listar e conferir que todos aparecem na ordem
definida; aplicar cada filtro e conferir que só os cadastros correspondentes aparecem.

**Acceptance Scenarios**:

1. **Given** cadastros existentes, **When** a pessoa lista os profissionais, **Then** recebe 200
   com os cadastros, na ordem e com a divisão em páginas definidas em FR-009.
2. **Given** nenhum cadastro, **When** a pessoa lista, **Then** recebe 200 com uma lista vazia.
3. **Given** cadastros de profissões diferentes, **When** a pessoa aplica um filtro previsto em
   FR-010, **Then** só os cadastros correspondentes aparecem.
4. **Given** um valor de filtro ou de página inválido, **When** a pessoa lista, **Then** recebe
   resposta prevista em FR-011, nunca 500.
5. **Given** nenhuma credencial, **When** a pessoa lista, **Then** recebe 401 no envelope de erro.

---

### User Story 3 - Atualizar um cadastro (Priority: P2)

A pessoa cliente corrige ou atualiza dados de uma pessoa profissional (por exemplo, mudança de
endereço ou de contato), enviando o cadastro inteiro ou só os campos alterados.

**Why this priority**: dados de contato e endereço mudam; sem atualização, o cadastro envelhece e
o único caminho seria excluir e recriar, o que quebraria o vínculo com consultas.

**Independent Test**: criar um cadastro, alterar um campo com atualização parcial, conferir o 200
e que só aquele campo mudou; repetir com atualização completa.

**Acceptance Scenarios**:

1. **Given** um cadastro existente, **When** a pessoa envia a atualização completa válida,
   **Then** recebe 200 com o cadastro atualizado.
2. **Given** um cadastro existente, **When** a pessoa envia só alguns campos válidos, **Then**
   recebe 200, só esses campos mudam e os outros ficam como estavam.
3. **Given** uma atualização com dado inválido, **When** a pessoa a envia, **Then** recebe 400 no
   envelope e o cadastro fica como estava.
4. **Given** um identificador inexistente, **When** a pessoa tenta atualizar, **Then** recebe 404.
5. **Given** nenhuma credencial, **When** a pessoa tenta atualizar, **Then** recebe 401.
6. **Given** uma atualização que tentaria trocar o identificador ou as datas de controle, **When**
   a pessoa a envia, **Then** esses campos não mudam.

---

### User Story 4 - Excluir um cadastro (Priority: P2)

A pessoa cliente retira do cadastro uma pessoa profissional que deixou de atender pela Lacrei
Saúde, conforme a forma de exclusão definida em FR-012.

**Why this priority**: manter quem não atende mais expõe dados pessoais sem necessidade (LGPD) e
permite marcar consultas com quem não atende.

**Independent Test**: criar um cadastro, excluí-lo, conferir o 204 e que ele não aparece mais na
busca por identificador nem na lista.

**Acceptance Scenarios**:

1. **Given** um cadastro existente, **When** a pessoa o exclui, **Then** recebe 204 sem corpo, e
   o cadastro deixa de aparecer na busca (404) e na lista.
2. **Given** um identificador inexistente ou já excluído, **When** a pessoa tenta excluir,
   **Then** recebe 404.
3. **Given** nenhuma credencial, **When** a pessoa tenta excluir, **Then** recebe 401 e nada é
   excluído.

---

### User Story 5 - Recusar cadastro duplicado (Priority: P3)

Se o clarify definir uma regra de unicidade (FR-008), a pessoa cliente que tenta cadastrar ou
atualizar para dados que já pertencem a outra pessoa profissional recebe um conflito claro, em vez
de criar um cadastro repetido.

**Why this priority**: duplicidade espalha consultas da mesma pessoa em dois cadastros; depende da
regra que o clarify fechar.

**Independent Test**: criar um cadastro, tentar criar outro com o mesmo dado único e conferir o
409; tentar atualizar um segundo cadastro para o dado do primeiro e conferir o 409.

**Acceptance Scenarios**:

1. **Given** um cadastro existente, **When** a pessoa cria outro com o mesmo dado único, **Then**
   recebe 409 no envelope de erro, e nada é gravado.
2. **Given** dois cadastros, **When** a pessoa atualiza o segundo com o dado único do primeiro,
   **Then** recebe 409, e o segundo fica como estava.
3. **Given** dois pedidos simultâneos com o mesmo dado único, **When** chegam ao serviço, **Then**
   um recebe 201 e o outro 409, nunca dois cadastros e nunca 500.

---

### Edge Cases

- Identificador fora do formato de identificador na rota (ex.: `/profissionais/abc/`): 404, como um
  identificador inexistente, nunca 500.
- Corpo que não é JSON ou não é um objeto: 400 no envelope (`parse_error` ou `validation_error`).
- Campo de texto só com espaços: após a remoção das pontas fica vazio e é tratado como ausente
  (400 se obrigatório).
- Campos desconhecidos no corpo (inclusive nome civil, identificador e datas de controle): ignorados,
  nunca gravados.
- Método não previsto na rota (ex.: `PUT` na lista): 405 no envelope.
- Rota sem barra final: 404 no envelope, como no resto da API (ADR 0004).
- Profissional com consultas ligadas: comportamento definido em FR-013, a aplicar quando a spec 004
  criar as consultas.
- Excesso de requisições: 429 no envelope, pelo limite de pessoas autenticadas da spec 002.

## Requirements *(mandatory)*

### Functional Requirements

**Rotas e acesso**

- **FR-001**: O serviço DEVE oferecer o cadastro de profissionais em `/api/v1/profissionais/`
  (lista e criação) e `/api/v1/profissionais/<id>/` (busca, atualização completa, atualização
  parcial e exclusão).
- **FR-002**: Todas essas rotas DEVEM exigir o token de acesso da spec 002; sem credencial válida,
  401 no envelope de erro (constituição P3).
- **FR-003**: Cada cadastro DEVE ter um identificador gerado pelo serviço, no formato UUID, que não
  pode ser escolhido nem alterado pela pessoa cliente.

**Dados do cadastro**

- **FR-004**: O cadastro DEVE ter o nome social como campo principal de identificação, obrigatório,
  e NÃO DEVE ter campo de nome civil (constituição P5).
- **FR-005**: O cadastro DEVE ter os campos de profissão, endereço e contato
  [NEEDS CLARIFICATION: quais campos exatos, quais são obrigatórios, tamanhos máximos e formato: a
  profissão é texto livre ou lista fechada? o endereço é um texto único ou dividido (logradouro,
  cidade, UF, CEP)? o contato é telefone, e-mail ou os dois? entra registro profissional
  (ex.: CRM, CRP) ou pronomes?].
- **FR-006**: Todo campo de texto do cadastro DEVE passar pela regra de texto da spec 002 (remove
  espaços nas pontas; recusa HTML, caracteres de controle e excesso de tamanho com 400) e ter
  tamanho máximo definido.
- **FR-007**: O cadastro DEVE guardar e devolver as datas de criação e de última alteração, que não
  podem ser enviadas pela pessoa cliente.

**Regras de negócio**

- **FR-008**: O serviço DEVE aplicar a regra de unicidade
  [NEEDS CLARIFICATION: existe dado que não pode se repetir entre profissionais (ex.: e-mail,
  registro profissional, nenhum)? se existir, a comparação ignora maiúsculas e minúsculas?]; se
  houver regra, a violação DEVE responder 409 no envelope de erro, inclusive com pedidos
  simultâneos.

**Lista**

- **FR-009**: A lista DEVE seguir a ordem e a divisão em páginas definidas no clarify (ver
  "Pontos a fechar no clarify", itens 3 e 4).
- **FR-010**: A lista DEVE aceitar os filtros definidos no clarify (item 5).
- **FR-011**: Parâmetro de lista inválido (página inexistente, valor de filtro fora do formato)
  DEVE ter resposta definida no plano a partir das escolhas do clarify, sempre no envelope de erro
  ou com lista vazia, nunca 500.

**Exclusão**

- **FR-012**: A exclusão DEVE responder 204 e o cadastro excluído DEVE deixar de aparecer na busca
  e na lista [NEEDS CLARIFICATION: a exclusão apaga o registro de vez (física) ou só o marca como
  inativo e o esconde (lógica)? e o que acontece com as consultas futuras de quem é excluído: a
  exclusão é recusada com 409, as consultas são canceladas ou ficam como estão?].
- **FR-013**: A regra sobre consultas ligadas, definida em FR-012, DEVE ficar registrada nesta
  spec e num ADR, para a spec 004 aplicar; nesta spec não existem consultas.

**Erros, registros e organização**

- **FR-014**: Todo erro DEVE sair no envelope `{"error": {"code", "message", "details",
  "request_id"}}` (constituição P4), com mensagens em português do Brasil e linguagem neutra.
- **FR-015**: Os registros (logs) NÃO DEVEM conter dados do cadastro (nome social, endereço,
  contato) nem o corpo da requisição (constituição P3); o registro de acesso da spec 002 já traz
  método, rota e status.
- **FR-016**: As regras de negócio (unicidade, exclusão) DEVEM ficar numa camada de serviços
  separada das rotas, testável sem requisição HTTP.

### Pontos a fechar no clarify

O pedido desta spec reserva estas decisões para a pessoa responsável. Nenhuma tem valor padrão
nesta versão da spec:

1. Campos exatos do cadastro, obrigatoriedade, tamanhos e formato (FR-005).
2. Regra de unicidade e resposta 409 (FR-008).
3. Divisão da lista em páginas: com ou sem paginação, tamanho da página e se a pessoa cliente pode
   escolher o tamanho (FR-009).
4. Ordem padrão da lista e se a pessoa cliente pode escolher outra (FR-009).
5. Filtros e busca da lista (FR-010).
6. Exclusão física ou lógica, e o que acontece com consultas futuras de quem é excluído (FR-012).

### Key Entities

- **Profissional**: pessoa profissional de saúde que atende pela Lacrei Saúde. Identificador
  UUID gerado pelo serviço; nome social (identificação principal, obrigatório); profissão;
  endereço; contato; datas de criação e de última alteração. Não tem nome civil. Na spec 004, cada
  consulta vai apontar para um Profissional.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Uma pessoa com token válido, seguindo só o quickstart, cria, busca, lista, atualiza e
  exclui um cadastro em menos de 5 minutos.
- **SC-002**: 100% das rotas de profissionais respondem 401 sem credencial, verificado por testes
  automatizados para cada método.
- **SC-003**: 100% das respostas de erro das rotas de profissionais (400, 401, 404, 405, 409)
  seguem o envelope padrão com `request_id`, verificado por testes.
- **SC-004**: 0 campos de nome civil no cadastro e 0 campos desconhecidos gravados, verificado por
  teste que envia esses campos e confere a resposta e o banco.
- **SC-005**: 0 ocorrências de nome social, endereço ou contato de teste nos registros gerados
  pelos testes de profissionais, verificado por busca automática nos registros capturados.
- **SC-006**: Se houver regra de unicidade, 2 pedidos simultâneos com o mesmo dado único resultam
  em exatamente 1 cadastro, verificado por teste.
- **SC-007**: Cobertura de testes total continua igual ou acima de 70% (meta: 85%).

## Assumptions

- Quem usa o cadastro são as contas da API criadas pela equipe de operação (spec 002); não há
  papéis nem permissões diferentes entre contas: toda conta autenticada pode ler e alterar todos os
  cadastros. Permissões por papel ficariam para uma spec futura.
- A pessoa profissional não acessa a API nem tem conta; o cadastro é feito pela equipe.
- Os limites de requisição, a regra de texto, o envelope de erro e o registro de acesso são os das
  specs 001 e 002, sem mudança.
- Códigos legíveis por máquina (códigos de erro) ficam em inglês; nomes de campos e mensagens ficam
  em português do Brasil, com linguagem neutra.
- O schema OpenAPI das rotas de profissionais fica para a spec 005 (constituição P7, seção
  Vigência; melhorias M-004 e M-009); até lá o contrato vive em
  `specs/003-profissionais/contracts/`.
- Fora de escopo: consultas e a busca de consultas por profissional (spec 004), schema OpenAPI,
  deploy e rollback (spec 005), pagamentos e dados bancários para divisão de valores (spec 006).
