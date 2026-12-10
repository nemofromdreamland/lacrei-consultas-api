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

## Clarifications

### Session 2026-12-09

- Q: Que campos o cadastro tem, além do nome social obrigatório? → A: Cadastro estruturado:
  pronomes (opcional), profissão em lista fechada, registro no conselho profissional, endereço
  dividido (logradouro, número, complemento opcional, bairro, cidade, UF, CEP), e-mail obrigatório
  e telefone opcional (detalhe em FR-005).
- Q: Algum dado impede um segundo cadastro igual (409)? → A: Registro profissional e e-mail, cada
  um único entre os cadastros ativos (a restrição a ativos veio com a resposta sobre exclusão). O
  registro é comparado sem diferença de maiúsculas, minúsculas e
  espaços; o e-mail, sem diferença de maiúsculas e minúsculas (detalhe em FR-008).
- Q: Como a lista é dividida em páginas e em que ordem? → A: Por número de página (`page`), 20
  por página, com `page_size` escolhido pela pessoa cliente até 100; página inexistente responde
  404. Ordem padrão por nome social A→Z, com desempate pelo identificador; `ordering` aceita
  `nome_social`, `criado_em` e `atualizado_em`, crescente ou decrescente (`-`), e campo fora da
  lista responde 400 (detalhe em FR-009).
- Q: Que filtros e busca a lista aceita? → A: Filtros exatos por `profissao`, `uf` e `cidade`
  (cidade sem diferença de maiúsculas e minúsculas) e busca `q` por trecho do nome social (sem
  diferença de maiúsculas e minúsculas), todos combináveis; profissão ou UF fora da lista
  responde 400. E-mail, telefone e registro não são filtros (detalhe em FR-010).
- Q: A exclusão apaga o registro de vez ou só o desativa? → A: Exclusão lógica: o cadastro fica
  inativo, some de todas as rotas (404) e os dados ficam guardados para o histórico de consultas;
  registro e e-mail só precisam ser únicos entre cadastros ativos, então a pessoa pode ser
  recadastrada; não há rota de reativação (detalhe em FR-012).
- Q: O que acontece com as consultas futuras de quem é excluído? → A: A exclusão é recusada com
  409 enquanto houver consulta futura ligada; a equipe cancela ou remarca antes. A regra é aplicada
  pela spec 004, quando as consultas existirem (detalhe em FR-013).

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
podendo restringir a lista por profissão, UF, cidade e trecho do nome social (FR-010).

**Why this priority**: a escolha da pessoa profissional numa consulta (spec 004) depende de achar
o cadastro sem saber o identificador.

**Independent Test**: com alguns cadastros criados, listar e conferir que todos aparecem na ordem
definida; aplicar cada filtro e conferir que só os cadastros correspondentes aparecem.

**Acceptance Scenarios**:

1. **Given** 25 cadastros, **When** a pessoa lista os profissionais, **Then** recebe 200 com o
   total 25, os 20 primeiros em ordem alfabética de nome social e o endereço da página 2 (FR-009,
   FR-009a).
2. **Given** nenhum cadastro, **When** a pessoa lista, **Then** recebe 200 com total 0 e lista
   vazia.
3. **Given** cadastros existentes, **When** a pessoa pede `ordering=-criado_em`, **Then** recebe
   os mais recentes primeiro.
4. **Given** cadastros de psicologia em SP e de nutrição em RJ, **When** a pessoa lista com
   `profissao=psicologia&uf=sp`, **Then** só os de psicologia em SP aparecem; com `q=ANA`, só os
   que têm "ana" no nome social.
5. **Given** `profissao=astrologia`, `uf=XX` ou `ordering=cpf`, **When** a pessoa lista, **Then**
   recebe 400 no envelope; com `page=999`, recebe 404; nunca 500.
6. **Given** nenhuma credencial, **When** a pessoa lista, **Then** recebe 401 no envelope de erro.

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
4. **Given** um identificador inexistente ou de cadastro excluído, **When** a pessoa tenta
   atualizar, **Then** recebe 404.
5. **Given** nenhuma credencial, **When** a pessoa tenta atualizar, **Then** recebe 401.
6. **Given** uma atualização que tentaria trocar o identificador ou as datas de controle, **When**
   a pessoa a envia, **Then** esses campos não mudam.

---

### User Story 4 - Excluir um cadastro (Priority: P2)

A pessoa cliente retira do cadastro uma pessoa profissional que deixou de atender pela Lacrei
Saúde. A exclusão é lógica: o cadastro fica inativo e some de todas as rotas, mas os dados ficam
guardados para o histórico de consultas (FR-012).

**Why this priority**: quem não atende mais não pode continuar aparecendo para receber consultas.

**Independent Test**: criar um cadastro, excluí-lo, conferir o 204, que ele não aparece mais na
busca, na lista nem na atualização, que continua guardado como inativo, e que um cadastro novo com
o mesmo registro e e-mail é aceito.

**Acceptance Scenarios**:

1. **Given** um cadastro ativo, **When** a pessoa o exclui, **Then** recebe 204 sem corpo; o
   cadastro deixa de aparecer na lista e responde 404 na busca e na atualização, e continua
   guardado como inativo.
2. **Given** um identificador inexistente ou de cadastro já excluído, **When** a pessoa tenta
   excluir, **Then** recebe 404.
3. **Given** um cadastro excluído, **When** a pessoa cria um cadastro novo com o mesmo registro e
   e-mail, **Then** recebe 201.
4. **Given** nenhuma credencial, **When** a pessoa tenta excluir, **Then** recebe 401 e nada muda.

---

### User Story 5 - Recusar cadastro duplicado (Priority: P2)

A pessoa cliente que tenta cadastrar, ou atualizar um cadastro, com registro profissional ou
e-mail que já pertencem a outra pessoa profissional recebe um conflito claro, em vez de criar um
cadastro repetido (FR-008).

**Why this priority**: duplicidade espalharia as consultas da mesma pessoa em dois cadastros.

**Independent Test**: criar um cadastro, tentar criar outro com o mesmo registro (com outra
grafia de maiúsculas e espaços) e conferir o 409; repetir com o mesmo e-mail em maiúsculas;
tentar atualizar um segundo cadastro para o registro do primeiro e conferir o 409.

**Acceptance Scenarios**:

1. **Given** um cadastro com registro `CRP 06/12345`, **When** a pessoa cria outro com registro
   `crp06/12345`, **Then** recebe 409 no envelope de erro com o campo de registro em `details`, e
   nada é gravado.
2. **Given** um cadastro com e-mail `ana@exemplo.org`, **When** a pessoa cria outro com
   `ANA@exemplo.org`, **Then** recebe 409 com o campo de e-mail em `details`.
3. **Given** dois cadastros, **When** a pessoa atualiza o segundo com o registro ou o e-mail do
   primeiro, **Then** recebe 409, e o segundo fica como estava.
4. **Given** um cadastro, **When** a pessoa o atualiza mantendo o próprio registro e e-mail,
   **Then** recebe 200, sem conflito.
5. **Given** dois pedidos simultâneos com o mesmo registro, **When** chegam ao serviço, **Then** um
   recebe 201 e o outro 409, nunca dois cadastros e nunca 500.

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
- Profissional com consultas futuras: exclusão recusada com 409 (FR-013), a aplicar quando a spec
  004 criar as consultas; nesta spec toda exclusão de cadastro ativo responde 204.
- Dois pedidos simultâneos de exclusão do mesmo cadastro: um recebe 204 e o outro 204 ou 404,
  nunca 500; o cadastro termina inativo.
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
- **FR-005**: O cadastro DEVE ter exatamente estes campos de dados, além do identificador e das
  datas de controle:

  | Campo | Obrigatório | Regra |
  | --- | --- | --- |
  | nome social | sim | texto, até 120 caracteres |
  | pronomes | não | texto, até 30 caracteres (ex.: `ela/dela`) |
  | profissão | sim | um valor da lista fechada: medicina, psicologia, enfermagem, nutrição, fisioterapia, odontologia, fonoaudiologia, terapia ocupacional, serviço social, outra |
  | registro profissional | sim | texto, até 30 caracteres (ex.: `CRP 06/12345`) |
  | logradouro | sim | texto, até 200 caracteres |
  | número | sim | texto, até 20 caracteres (aceita `s/n`) |
  | complemento | não | texto, até 100 caracteres |
  | bairro | sim | texto, até 100 caracteres |
  | cidade | sim | texto, até 100 caracteres |
  | UF | sim | sigla de uma das 27 unidades da federação; aceita qualquer caixa, guardada em maiúsculas |
  | CEP | sim | 8 dígitos |
  | e-mail | sim | formato de e-mail, até 254 caracteres |
  | telefone | não | 10 ou 11 dígitos (DDD + número) |

  Profissão fora da lista, UF inexistente, CEP ou telefone fora do formato e e-mail inválido
  DEVEM resultar em 400 no envelope, com o campo em `details`. Campos opcionais podem ser omitidos
  ou enviados vazios.
- **FR-006**: Todo campo de texto do cadastro DEVE passar pela regra de texto da spec 002 (remove
  espaços nas pontas; recusa HTML, caracteres de controle e excesso de tamanho com 400) e ter
  tamanho máximo definido.
- **FR-007**: O cadastro DEVE guardar e devolver as datas de criação e de última alteração, que não
  podem ser enviadas pela pessoa cliente.

**Regras de negócio**

- **FR-008**: O registro profissional e o e-mail DEVEM ser únicos entre os cadastros ativos
  (cadastros excluídos não contam, ver FR-012). O registro é comparado sem diferença de
  maiúsculas, minúsculas e espaços (`crp 06/12345`, `CRP 06/12345` e `CRP06/12345` são o mesmo
  registro); o e-mail, sem diferença de maiúsculas e minúsculas. Os
  valores são guardados e devolvidos como foram enviados (depois da remoção de espaços nas
  pontas). Criar ou atualizar um cadastro com registro ou e-mail de outro cadastro ativo DEVE responder
  409 no envelope de erro, indicando o campo em conflito em `details`, sem gravar nada, inclusive
  com pedidos simultâneos. Atualizar um cadastro mantendo o próprio registro ou e-mail NÃO é
  conflito.

**Lista**

- **FR-009**: A lista DEVE ser dividida em páginas por número (`page`, a partir de 1), com 20
  cadastros por página. A pessoa cliente PODE pedir outro tamanho com `page_size`, de 1 a 100;
  valor acima de 100 é tratado como 100 e valor que não é número inteiro positivo é ignorado (vale
  o padrão de 20). A resposta DEVE trazer o total de cadastros que atendem aos filtros, os
  endereços da página seguinte e da anterior (ou nulo) e a lista da página. Página inexistente ou
  fora do formato DEVE responder 404 no envelope (`not_found`).
- **FR-009a**: A ordem padrão da lista DEVE ser por nome social em ordem alfabética crescente,
  com desempate pelo identificador, para que a paginação nunca repita nem pule cadastros. A pessoa
  cliente PODE escolher a ordem com `ordering`, aceitando só `nome_social`, `criado_em` e
  `atualizado_em`, cada um crescente ou decrescente (prefixo `-`); campo fora dessa lista DEVE
  responder 400 no envelope (`validation_error`), com o parâmetro em `details`.
- **FR-010**: A lista DEVE aceitar, combináveis entre si (todos precisam ser atendidos):
  - `profissao`: valor exato da lista fechada de FR-005;
  - `uf`: sigla exata de UF (sem diferença de maiúsculas e minúsculas: `sp` vale `SP`);
  - `cidade`: nome exato da cidade, sem diferença de maiúsculas e minúsculas (acentos contam:
    `São Paulo` não casa com `Sao Paulo`);
  - `q`: trecho do nome social, sem diferença de maiúsculas e minúsculas (acentos contam).
  Parâmetro vazio é ignorado. E-mail, telefone, registro e endereço detalhado NÃO DEVEM ser
  filtros, para não levar dado de contato à URL.
- **FR-011**: `profissao` fora da lista fechada ou `uf` inexistente DEVEM responder 400 no
  envelope (`validation_error`), com o parâmetro em `details`. Busca e cidade sem resultado
  devolvem 200 com lista vazia. Nenhum parâmetro de lista PODE resultar em 500. `cidade` e `q`
  passam pela regra de texto da spec 002 e têm tamanho máximo (100 e 120 caracteres).

**Exclusão**

- **FR-012**: A exclusão DEVE ser lógica: responde 204 sem corpo e marca o cadastro como inativo,
  sem apagar os dados. Um cadastro inativo DEVE ser tratado como inexistente em todas as rotas de
  profissionais: não aparece na lista e responde 404 na busca, na atualização e numa nova
  exclusão. Os dados do cadastro inativo ficam guardados para que consultas passadas (spec 004)
  continuem indicando quem atendeu. Não há rota de reativação nesta spec: quem volta a atender
  ganha um cadastro novo, o que FR-008 permite.
- **FR-013**: Quando a spec 004 criar as consultas, a exclusão DEVE ser recusada com 409 no
  envelope enquanto houver consulta futura ligada ao cadastro (a equipe cancela ou remarca antes),
  e um cadastro inativo NÃO DEVE poder receber consulta nova. Nesta spec não existem consultas: a
  regra fica registrada aqui e num ADR, e a camada de serviços da exclusão DEVE ter um ponto único
  onde a 004 acrescenta a verificação.

**Erros, registros e organização**

- **FR-014**: Todo erro DEVE sair no envelope `{"error": {"code", "message", "details",
  "request_id"}}` (constituição P4), com mensagens em português do Brasil e linguagem neutra.
- **FR-015**: Os registros (logs) NÃO DEVEM conter dados do cadastro (nome social, endereço,
  contato) nem o corpo da requisição (constituição P3); o registro de acesso da spec 002 já traz
  método, rota e status.
- **FR-016**: As regras de negócio (unicidade, exclusão) DEVEM ficar numa camada de serviços
  separada das rotas, testável sem requisição HTTP.

### Key Entities

- **Profissional**: pessoa profissional de saúde que atende pela Lacrei Saúde. Identificador
  UUID gerado pelo serviço; nome social (identificação principal, obrigatório); pronomes;
  profissão (lista fechada); registro profissional; endereço (logradouro, número, complemento,
  bairro, cidade, UF, CEP); e-mail; telefone; situação ativo/inativo, que só a exclusão muda e
  que não é exibida nem enviada pela pessoa cliente (FR-012); datas de criação e de última
  alteração (FR-005). Não tem nome civil. Na spec 004, cada consulta vai apontar para um
  Profissional.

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
- **SC-006**: 2 pedidos simultâneos com o mesmo registro profissional (ou o mesmo e-mail)
  resultam em exatamente 1 cadastro e 1 resposta 409, verificado por teste.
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
