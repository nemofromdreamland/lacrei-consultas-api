# API de Consultas · Lacrei Saúde

API REST (Django 5.2 + Django REST Framework) para gerenciar profissionais de saúde e consultas.
Desafio técnico da Lacrei Saúde.

A API cadastra pessoas profissionais de saúde (identificadas pelo nome social), agenda consultas
com elas, sem horários sobrepostos, e cobra as consultas por PIX ou boleto, dividindo o valor entre
a pessoa profissional e a Lacrei Saúde. Quem usa a API obtém um token com usuário e senha e envia esse
token em cada chamada. Todas as respostas são JSON, e todo erro sai no mesmo formato.

| O quê | Endereço |
| --- | --- |
| API em produção | `https://lacrei-consultas-api.onrender.com/api/v1/` |
| Documentação interativa (Swagger UI) | `/api/v1/docs/` |
| Schema OpenAPI 3 em JSON | `/api/v1/schema/` |
| Saúde do serviço | `/api/v1/health/` |

## Para quem avalia

Os itens que o desafio pede no README, cada um com link direto:

- [Uso de IA e Refatoração](#uso-de-ia-e-refatoração): onde a IA foi usada, falhas e correções.
- [Rollback](#rollback): como voltar produção para uma versão anterior.
- [Decisões técnicas](#decisões-técnicas): escolhas principais, com link para cada ADR.
- [Testes, cobertura e lint](#testes-cobertura-e-lint): `APITestCase` e como rodar os de uma app.
- [Ambientes](#ambientes): local e produção hoje, e como seria um staging.
- [LGPD e dados pessoais](#lgpd-e-dados-pessoais): o que a API faz e o que ainda não faz.
- [docs/ARQUITETURA.md](docs/ARQUITETURA.md): apps, caminho de uma requisição e fluxo da cobrança.

### Teste em 2 minutos

Em produção, pela Swagger UI. Usuário e senha da conta de avaliação vão no e-mail de entrega,
nunca no repositório. A conta é comum (não administra nada) e só existe durante a avaliação.

1. Abra `https://lacrei-consultas-api.onrender.com/api/v1/docs/`. Se o serviço estiver parado
   (15 min sem uso), a primeira resposta leva cerca de 50 s: é o plano gratuito do Render.
2. Em `POST /api/v1/auth/token/`, clique em **Try it out**, preencha usuário e senha e execute.
   Copie o valor de `access` (vale 15 min).
3. Clique em **Authorize** no topo, cole o token e confirme.
4. `GET /api/v1/profissionais/`: 4 cadastros fictícios. Copie o `id` de um deles.
5. `GET /api/v1/consultas/` com o parâmetro `profissional` igual a esse `id`: é a busca de
   consultas pela pessoa profissional.
6. Regras de negócio: `DELETE /api/v1/profissionais/{id}/` dessa pessoa responde 409, porque há
   consulta agendada; `POST /api/v1/consultas/` no mesmo horário de uma consulta dela também
   responde 409. Sem o token, qualquer uma dessas rotas responde 401.

Os dados de produção são fictícios (e-mails `@example.com`, registros com o prefixo `DEMO`).
Para rodar tudo no seu computador: [Subir o serviço](#subir-o-serviço) e
[Autenticação](#autenticação).

## O que esta versão entrega

Esta versão reúne a **fundação** (spec `001-fundacao`), a camada de **segurança, autenticação e
logs** (spec `002-seguranca-auth-logs`), o **cadastro de profissionais** (spec
`003-profissionais`), o **agendamento de consultas** (spec `004-consultas`), a **entrega
contínua, o deploy e a documentação da API** (spec `005-cicd-docs`) e a **cobrança das consultas
com divisão de valores** (spec `006-asaas-mock`). Próximos passos em
[docs/ROADMAP.md](docs/ROADMAP.md). Hoje o serviço já tem:

- subida completa (banco PostgreSQL 17 + API) com **um comando**;
- `GET /api/v1/health/`, público, que informa se a API e o banco estão respondendo;
- **toda** resposta em JSON, inclusive erros fora do DRF (rota inexistente, método não permitido,
  host inválido, falha interna), sempre no mesmo formato de erro;
- identificador de requisição `X-Request-ID` em toda resposta, no corpo dos erros e nos logs;
- **autenticação JWT**: obter e renovar token; toda rota, exceto token, health, documentação da
  API e o webhook da Asaas (que tem token próprio), exige `Authorization: Bearer <token>` e
  responde 401 sem ele;
- **limites de requisição** (5 pedidos de token por minuto por IP, por exemplo), com 429;
- **CORS** só para as origens listadas em `CORS_ALLOWED_ORIGINS`;
- **regra única de texto** de entrada: recusa HTML e caracteres de controle e limita o tamanho;
- **logs em JSON**, uma linha por registro, sem senha, token, corpo nem dado pessoal;
- **cadastro de profissionais de saúde** em `/api/v1/profissionais/`: criar, buscar, listar
  (paginada, ordenada e com filtros), atualizar e excluir, com nome social como identificação
  principal, sem nome civil, unicidade de registro e e-mail (409) e exclusão lógica;
- **consultas** em `/api/v1/consultas/`: agendar, buscar, listar a agenda de uma pessoa
  profissional (por período e situação), remarcar e cancelar, com duração de 15 a 240 minutos,
  bloqueio de horário sobreposto (409), só o nome social da pessoa atendida e cancelamento lógico;
  a exclusão de uma pessoa profissional com consulta agendada passa a responder 409;
- **cobranças** em `/api/v1/cobrancas/`: pedir a cobrança de uma consulta (PIX ou boleto, de
  R$ 10,00 a R$ 5.000,00), com a parte da pessoa profissional (80% por padrão) enviada à carteira
  dela na Asaas; buscar, listar e cancelar; uma cobrança ativa por consulta; o CPF ou CNPJ de
  quem paga é conferido e repassado, mas nunca guardado;
- **contas de recebimento** em `/api/v1/contas-recebimento/`: a carteira da Asaas de cada pessoa
  profissional, exigida antes da primeira cobrança;
- **webhook da Asaas** em `/api/v1/webhooks/asaas/`: o aviso de pagamento, vencimento, remoção
  ou estorno muda a situação da cobrança, com token próprio e sem efeito repetido;
- **mock da Asaas** como padrão, sem rede e sem conta na Asaas; o sandbox (ambiente de testes da
  Asaas) é opcional ([docs/ASAAS.md](docs/ASAAS.md));
- **produção endurecida**: HTTPS obrigatório, HSTS e cookies seguros, conferidos pela checagem de
  segurança do Django na CI;
- verificação automática (GitHub Actions) de lint, formatação, schema OpenAPI, checagem de
  produção, testes com cobertura e build da imagem em todo push e pull request;
- **documentação da API** gerada do código: schema OpenAPI 3 e página Swagger UI, públicas, com
  todas as rotas e respostas de erro;
- **deploy contínuo**: cada merge na `main` com a CI verde aplica as migrations no banco de
  produção e publica o mesmo commit no Render, conferindo o health no fim
  ([Deploy](#deploy-e-produção));
- **rollback** documentado em [docs/ROLLBACK.md](docs/ROLLBACK.md).

## Pré-requisitos

- Git e Docker com `docker compose` v2.
- Só para rodar testes e lint fora do contêiner: Python 3.13 e Poetry 2.
- Portas 8000 (API) e 5432 (banco) livres no computador. Se estiverem ocupadas, mude
  `WEB_HOST_PORT` e `POSTGRES_HOST_PORT` no `.env`.

## Subir o serviço

Um passo e um comando:

```bash
cp .env.example .env
docker compose up --build
```

Medido num clone limpo: 43 s do comando até o health responder 200, com as imagens base do
Python e do PostgreSQL já baixadas; na primeira vez, some o download delas (algumas centenas de MB). A aplicação espera o banco responder (nova tentativa a cada
1 s, por até 60 s), aplica as migrations e sobe o gunicorn em `http://localhost:8000`.

As migrations rodam na subida porque o `docker-compose.yml` define
`RUN_MIGRATIONS_ON_START=true`. A imagem sozinha (como em produção) não migra ao subir: lá, quem
migra é o job `deploy` da CI.

Os valores do `.env.example` funcionam localmente sem edição. O `.env` nunca vai para o Git nem
para a imagem Docker.

Com o serviço no ar, a documentação interativa fica em `http://localhost:8000/api/v1/docs/`
([Documentação da API](#documentação-da-api)).

## Variáveis de ambiente

Cada variável está descrita no [.env.example](.env.example).

| Variável | Para quê | Padrão | Obrigatória em produção |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | Chave de assinatura do Django | — | sim |
| `DJANGO_DEBUG` | Páginas de depuração em HTML (deixe `False`) | `False` | ignorada (`False` fixo) |
| `DJANGO_ALLOWED_HOSTS` | Hosts aceitos, separados por vírgula | `localhost,127.0.0.1` | sim |
| `APP_ENV` | Código do ambiente: `development`, `staging` ou `production` | `development` | sim (`staging` ou `production`) |
| `APP_VERSION` | Versão exibida no health; definida no build da imagem pela CI | vazia: vale `RENDER_GIT_COMMIT`; sem ela, `dev` | não |
| `RENDER_GIT_COMMIT` | Commit publicado, definido pelo próprio Render; o projeto só lê | — | não (o Render define) |
| `DATABASE_URL` | Conexão com o banco numa URL (`postgres://usuario:senha@host:porta/banco?sslmode=require`); se definida, prevalece sobre as `POSTGRES_*`. **Segredo** | — | **sim**, com `sslmode` `require`, `verify-ca` ou `verify-full` |
| `POSTGRES_DB` | Nome do banco | — | não (produção usa `DATABASE_URL`) |
| `POSTGRES_USER` | Usuário do banco | — | não |
| `POSTGRES_PASSWORD` | Senha do banco | — | não |
| `POSTGRES_HOST` | Host do banco (o compose usa `db`) | — | não |
| `POSTGRES_PORT` | Porta do banco | `5432` | não |
| `RUN_MIGRATIONS_ON_START` | `true` faz o contêiner aplicar as migrations ao subir; o compose já define | não migra | não (produção nunca migra ao subir) |
| `DB_WAIT_TIMEOUT` | Segundos de espera pelo banco na inicialização | `60` | não |
| `WEB_CONCURRENCY` | Número de workers do gunicorn | `2` | não |
| `WEB_HOST_PORT` | Porta da API publicada no computador (só compose) | `8000` | — |
| `POSTGRES_HOST_PORT` | Porta do banco publicada no computador (só compose) | `5432` | — |
| `CORS_ALLOWED_ORIGINS` | Origens de navegador autorizadas, separadas por vírgula ([CORS](#cors)) | vazio (nenhuma) | não |
| `JWT_ACCESS_TOKEN_MINUTES` | Validade do token de acesso, em minutos | `15` | não |
| `JWT_REFRESH_TOKEN_HOURS` | Validade do token de renovação, em horas | `24` | não |
| `THROTTLE_RATE_TOKEN` | Limite de pedidos de token por IP | `5/min` | não |
| `THROTTLE_RATE_ANON` | Limite de requisições anônimas por IP | `60/hour` | não |
| `THROTTLE_RATE_USER` | Limite de requisições autenticadas por conta | `1000/hour` | não |
| `THROTTLE_NUM_PROXIES` | Proxies confiáveis na frente do serviço, para achar o IP real | `0` | não (no Render: `1`, com a ressalva da seção [Variáveis do serviço no Render](#variáveis-do-serviço-no-render)) |
| `DJANGO_SECURE_HSTS_SECONDS` | Duração do HSTS em segundos (só produção) | `31536000` (1 ano) | não |
| `ASAAS_AMBIENTE` | Implementação da Asaas: `mock` (sem rede) ou `sandbox` (ambiente de testes da Asaas); não há opção de produção | `mock` | não |
| `ASAAS_API_KEY` | Chave da API do sandbox; obrigatória só com `sandbox`. No `.env`, entre aspas simples (`ASAAS_API_KEY='...'`), porque começa com `$`. **Segredo** | vazia | não |
| `ASAAS_WEBHOOK_TOKEN` | Token que a Asaas envia no cabeçalho `asaas-access-token`; de 32 a 255 caracteres, sem espaço. Vazia, o webhook recusa tudo com 401. **Segredo** | vazia | não (sem ela, o webhook fica desligado) |
| `PAGAMENTOS_PERCENTUAL_PROFISSIONAL` | Percentual do valor da cobrança que vai para a pessoa profissional (inteiro de 1 a 99) | `80` | não |

Com as settings de produção (`config.settings.production`), faltar qualquer variável obrigatória
(ou deixá-la vazia) impede a inicialização, com uma mensagem que lista só os nomes, por exemplo:
`Variáveis de ambiente obrigatórias ausentes: DATABASE_URL, DJANGO_SECRET_KEY`. Uma
`DATABASE_URL` sem `sslmode` seguro também impede, com a mensagem
`DATABASE_URL precisa de sslmode=require, verify-ca ou verify-full em produção.` Nenhuma mensagem
repete o valor da URL, que contém a senha. A imagem Docker usa as settings de produção por
padrão; o `docker-compose.yml` troca para development.

Em qualquer ambiente, um valor inválido nas variáveis novas da spec 002 (por exemplo
`CORS_ALLOWED_ORIGINS=*`, `THROTTLE_RATE_TOKEN=muitos` ou `JWT_ACCESS_TOKEN_MINUTES=0`) também
impede a inicialização, com uma mensagem que diz o nome da variável e a regra. O mesmo vale para
as variáveis da Asaas (spec 006): `ASAAS_AMBIENTE=producao`, `sandbox` sem `ASAAS_API_KEY`, token
curto ou percentual `100` impedem a subida, sem repetir o valor. Detalhes em
[docs/ASAAS.md](docs/ASAAS.md).

## Conferir a saúde

```bash
curl -i http://localhost:8000/api/v1/health/
```

Resposta esperada (`200`, em menos de 1 s):

```json
{"status": "ok", "database": "ok", "environment": "development", "version": "dev"}
```

Com o banco fora do ar, a resposta é `503` com o mesmo formato, em no máximo 4 s:

```bash
docker compose stop db
curl -i http://localhost:8000/api/v1/health/
# {"status": "unavailable", "database": "unavailable", "environment": "development", "version": "dev"}
docker compose start db
```

Só `GET` é aceito; qualquer outro método responde `405`.

## Erros e `X-Request-ID`

Todo erro vem no mesmo formato, em JSON, sem stack trace, SQL ou caminhos de arquivo:

```bash
curl -i -H "X-Request-ID: avaliacao-001" http://localhost:8000/api/v1/nao-existe/
```

```json
{
  "error": {
    "code": "not_found",
    "message": "Recurso não encontrado.",
    "details": null,
    "request_id": "avaliacao-001"
  }
}
```

- `code` é um código fixo em inglês (`not_found`, `method_not_allowed`, `bad_request`,
  `internal_error` etc.); `message` é o texto para pessoas, em português.
- O `X-Request-ID` enviado é reaproveitado se tiver de 1 a 128 caracteres entre letras, números,
  `.`, `_` e `-`. Ausente ou inválido, a API gera um UUID4. O valor final volta no cabeçalho
  `X-Request-ID`, em `error.request_id` e na chave `request_id` de todo log da requisição, o que
  liga uma reclamação ao registro exato no log.

Códigos que a spec 002 fez aparecer:

| Código | Status | Quando |
| --- | --- | --- |
| `not_authenticated` | 401 | rota protegida sem `Authorization` (ou com outro esquema, como `Basic`). **Antes da spec 002 era 403.** |
| `authentication_failed` | 401 | usuário ou senha errados, conta inativa ou apagada, `Bearer` sem token |
| `token_not_valid` | 401 | token expirado, adulterado, malformado ou do tipo errado (novo na 002) |
| `throttled` | 429 | limite de requisições excedido; o cabeçalho `Retry-After` diz em quantos segundos tentar de novo |
| `validation_error` | 400 | campo inválido, inclusive texto com HTML ou caractere de controle |

Código que a spec 003 fez aparecer:

| Código | Status | Quando |
| --- | --- | --- |
| `conflict` | 409 | o dado conflita com um cadastro existente (registro profissional ou e-mail de outro profissional ativo); `details` traz os campos em conflito |

Motivos do 409 que a spec 004 acrescentou (mesmo código `conflict` e mesma mensagem geral; o
motivo vai em `details`, sem dados de outra consulta):

| Rota | Motivo | `details` |
| --- | --- | --- |
| `POST`, `PUT`, `PATCH /consultas/` | horário cruza outra consulta agendada da mesma pessoa profissional | `{"inicio": ["Esta pessoa profissional já tem consulta agendada neste horário."]}` |
| `PUT`, `PATCH`, `DELETE /consultas/<id>/` | consulta já começou | `{"non_field_errors": ["Esta consulta já começou e não pode ser alterada nem cancelada."]}` |
| `PUT`, `PATCH`, `DELETE /consultas/<id>/` | consulta cancelada | `{"non_field_errors": ["Esta consulta está cancelada e não pode ser alterada nem cancelada."]}` |
| `DELETE /profissionais/<id>/` | consulta agendada que ainda não terminou | `{"non_field_errors": ["Há consulta agendada com esta pessoa profissional que ainda não terminou. Cancele ou remarque as futuras e aguarde o término das que estão em andamento antes de excluir o cadastro."]}` |

Código e motivos que a spec 006 acrescentou:

| Código | Status | Quando |
| --- | --- | --- |
| `payment_gateway_error` | 502 | a Asaas (ou o mock) não respondeu em 10 s, recusou o pedido ou respondeu algo ilegível, ao criar ou cancelar uma cobrança. Nada é gravado na criação e nada muda no cancelamento; `details` é `null` e nunca traz a mensagem da Asaas. Pode-se tentar de novo em alguns minutos |

| Rota | Motivo do 409 `conflict` | `details` |
| --- | --- | --- |
| `POST /cobrancas/` | consulta cancelada ou que já começou | `{"consulta": ["Esta consulta está cancelada e não pode receber cobrança."]}` (ou `já começou`) |
| `POST /cobrancas/` | pessoa profissional sem conta de recebimento | `{"consulta": ["A pessoa profissional desta consulta não tem conta de recebimento. Cadastre a conta antes de cobrar."]}` |
| `POST /cobrancas/` | a consulta já tem cobrança pendente ou paga | `{"consulta": ["Esta consulta já tem cobrança pendente ou paga."]}` |
| `DELETE /cobrancas/<id>/` | cobrança paga | `{"non_field_errors": ["Esta cobrança já foi paga e não pode ser cancelada. Faça o estorno no painel da Asaas."]}` |
| `DELETE /cobrancas/<id>/` | cobrança cancelada ou estornada | `{"non_field_errors": ["Esta cobrança já está cancelada ou estornada."]}` |
| `POST /contas-recebimento/` | a pessoa profissional já tem conta | `{"profissional": ["Esta pessoa profissional já tem conta de recebimento. Altere a existente."]}` |

Toda resposta 401 traz `WWW-Authenticate: Bearer realm="api"`. A mensagem é sempre a da tabela
do projeto, em português, sem o motivo técnico da biblioteca de JWT.

## Autenticação

Não há cadastro público: as contas são criadas pela equipe de operação. Com o serviço no ar:

```bash
docker compose exec web python manage.py createsuperuser --username equipe --email ""
```

**Obter tokens** (`POST /api/v1/auth/token/`, público):

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "equipe", "password": "<senha criada>"}'
# {"refresh": "<jwt>", "access": "<jwt>"}
```

O `access` vale 15 min e vai em toda chamada a rota protegida; o `refresh` vale 24 h e serve só
para pedir um novo `access`. Usuário inexistente, senha errada e conta inativa respondem o mesmo
401 `authentication_failed`, sem revelar qual foi o caso.

**Renovar o token de acesso** (`POST /api/v1/auth/token/refresh/`, público):

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/token/refresh/ \
  -H "Content-Type: application/json" -d '{"refresh": "<refresh>"}'
# {"access": "<jwt novo>"}
```

Não há rotação: a renovação devolve só um novo `access`, e o mesmo `refresh` vale até expirar.
Também não há logout nem revogação de token nesta versão (melhoria M-001).

**Chamar uma rota protegida**: envie o `access` no cabeçalho `Authorization`:

```bash
curl -i -H "Authorization: Bearer <access>" http://localhost:8000/api/v1/<rota>/
```

As rotas de profissionais, consultas, contas de recebimento e cobranças (seções abaixo) são as
rotas protegidas de domínio. Sem o cabeçalho, qualquer rota protegida responde 401
`not_authenticated`. O webhook da Asaas não usa este token: tem o próprio, no cabeçalho
`asaas-access-token` ([Webhook da Asaas](#webhook-da-asaas)). O health ignora o
cabeçalho: um token inválido enviado a ele continua recebendo 200.

## Profissionais

Cadastro das pessoas profissionais de saúde que atendem pela Lacrei Saúde (spec
`003-profissionais`). Todas as rotas exigem `Authorization: Bearer <access>`; sem ele, 401.

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/profissionais/` | 200 lista paginada | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/profissionais/` | 201 cadastro | 400, 401, 409, 429 |
| `GET` | `/api/v1/profissionais/<id>/` | 200 cadastro | 401, 404, 429 |
| `PUT` | `/api/v1/profissionais/<id>/` | 200 cadastro | 400, 401, 404, 409, 429 |
| `PATCH` | `/api/v1/profissionais/<id>/` | 200 cadastro | 400, 401, 404, 409, 429 |
| `DELETE` | `/api/v1/profissionais/<id>/` | 204 sem corpo | 401, 404, 409, 429 |

Outros métodos respondem 405. `<id>` é um UUID gerado pela API; um `<id>` que não é UUID, que não
existe ou de cadastro excluído responde 404.

**Campos** (contrato completo em
[specs/003-profissionais/contracts/profissionais.md](specs/003-profissionais/contracts/profissionais.md)):

| Campo | Obrigatório | Regra |
| --- | --- | --- |
| `nome_social` | sim | até 120 caracteres; é o campo principal de identificação |
| `pronomes` | não | até 30 (ex.: `ela/dela`) |
| `profissao` | sim | um código: `medicina`, `psicologia`, `enfermagem`, `nutricao`, `fisioterapia`, `odontologia`, `fonoaudiologia`, `terapia_ocupacional`, `servico_social`, `outra` |
| `registro_profissional` | sim | até 30 (ex.: `CRP 06/12345`) |
| `logradouro`, `numero`, `bairro`, `cidade` | sim | até 200, 20, 100 e 100 |
| `complemento` | não | até 100 |
| `uf` | sim | sigla de uma das 27 UFs, em qualquer caixa (guardada em maiúsculas) |
| `cep` | sim | 8 dígitos, sem hífen |
| `email` | sim | formato de e-mail, até 254 |
| `telefone` | não | 10 ou 11 dígitos (DDD + número), só números |

- **Não existe campo de nome civil**: enviado, ele é ignorado e não é gravado, como qualquer campo
  desconhecido. `id`, `criado_em` e `atualizado_em` são só de leitura.
- Todo texto passa pela regra de texto da spec 002 (espaços nas pontas removidos; HTML e
  caracteres de controle recusados com 400). Opcionais não preenchidos voltam como `""`.
- **Unicidade (409 `conflict`)**: registro profissional e e-mail são únicos entre os cadastros
  ativos. O registro é comparado sem diferença de maiúsculas, minúsculas e espaços (`CRP 06/12345`
  e `crp06/12345` são o mesmo); o e-mail, sem diferença de maiúsculas e minúsculas. O 409 traz em
  `details` só os campos em conflito, sem dados do outro cadastro. Dois pedidos simultâneos com o
  mesmo dado resultam em 1 cadastro e 1 resposta 409 (garantido por índice único no banco).
- **Exclusão lógica**: `DELETE` marca o cadastro como inativo e responde 204. Ele some da lista e
  responde 404 em todas as rotas, mas os dados ficam guardados para o histórico de consultas. O
  mesmo registro e e-mail podem ser usados num cadastro novo. Não há reativação.
- **Exclusão com consulta agendada (spec 004)**: enquanto houver consulta `agendada` do cadastro
  que ainda não terminou (futura ou em andamento), o `DELETE` responde 409 `conflict` e o
  cadastro continua ativo. Cancele ou remarque as futuras; as que estão em andamento, aguarde o
  término (não podem mais ser canceladas). Consultas passadas ou
  canceladas não impedem a exclusão e continuam disponíveis depois dela.

**Lista**: `GET /api/v1/profissionais/` aceita, combináveis entre si:

| Parâmetro | Efeito | Inválido |
| --- | --- | --- |
| `page` | número da página (a partir de 1) | 404 `not_found` |
| `page_size` | itens por página, padrão 20, máximo 100 | acima de 100 vira 100; não inteiro positivo vira 20 |
| `profissao` | código exato da lista | 400 |
| `uf` | sigla, em qualquer caixa | 400 |
| `cidade` | nome exato, sem diferença de caixa (acentos contam) | 400 se HTML ou acima de 100 |
| `q` | trecho do nome social, sem diferença de caixa (acentos contam) | 400 se HTML ou acima de 120 |
| `ordering` | `nome_social`, `criado_em`, `atualizado_em`, com `-` para decrescente, separados por vírgula | 400 |

A ordem padrão é por nome social em ordem alfabética do português (`Álvaro`, `ana`, `Ana`,
`Bruno`), usando a collation ICU `pt-BR-x-icu` do PostgreSQL; toda ordem termina pelo `id`, para a
paginação não repetir nem pular cadastros. A resposta traz `count`, `next`, `previous` e
`results`. E-mail, telefone e registro não são filtros, para não levar dado de contato à URL. Parâmetro
vazio ou só com espaços e desconhecido são ignorados; filtro ou `ordering` repetido
(`?uf=SP&uf=RJ`) responde 400 com o parâmetro em `details` (ADR 0025).

**Exemplos** (shell POSIX, como o Git Bash; o token vem da seção Autenticação). No Windows, o
`curl` do Git Bash não envia em UTF-8 os acentos de um `-d` (a API responde 400 `parse_error`):
grave o corpo num arquivo UTF-8 e use `--data-binary @corpo.json` (erro E-013).

```bash
AUTH="Authorization: Bearer <access>"

# Criar
curl -s -X POST http://localhost:8000/api/v1/profissionais/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "nome_social": "Ana Souza", "pronomes": "ela/dela", "profissao": "psicologia",
    "registro_profissional": "CRP 06/12345", "logradouro": "Rua Augusta", "numero": "1500",
    "bairro": "Consolação", "cidade": "São Paulo", "uf": "SP", "cep": "01310100",
    "email": "ana@exemplo.org"
  }'
# 201 {"id": "<uuid>", "nome_social": "Ana Souza", ..., "complemento": "", "telefone": ""}

# Listar com filtro e ordem
curl -s "http://localhost:8000/api/v1/profissionais/?profissao=psicologia&uf=sp&ordering=-criado_em" -H "$AUTH"

# Atualizar só o telefone
curl -s -X PATCH http://localhost:8000/api/v1/profissionais/<id>/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"telefone": "11999990000"}'

# Excluir (204 sem corpo)
curl -i -X DELETE http://localhost:8000/api/v1/profissionais/<id>/ -H "$AUTH"
```

Roteiro completo de validação em
[specs/003-profissionais/quickstart.md](specs/003-profissionais/quickstart.md).

## Consultas

Horários marcados com uma pessoa profissional do cadastro acima (spec `004-consultas`). Todas as
rotas exigem `Authorization: Bearer <access>`; sem ele, 401.

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/consultas/` | 200 lista paginada | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/consultas/` | 201 consulta | 400, 401, 409, 429 |
| `GET` | `/api/v1/consultas/<id>/` | 200 consulta | 401, 404, 429 |
| `PUT` | `/api/v1/consultas/<id>/` | 200 consulta | 400, 401, 404, 409, 429 |
| `PATCH` | `/api/v1/consultas/<id>/` | 200 consulta | 400, 401, 404, 409, 429 |
| `DELETE` | `/api/v1/consultas/<id>/` | 204 sem corpo (cancela) | 401, 404, 409, 429 |

Outros métodos respondem 405. Um `<id>` que não é UUID ou que não existe responde 404; consulta
cancelada **não** é 404: a busca responde 200 com `situacao: "cancelada"`.

**Campos** (contrato completo em
[specs/004-consultas/contracts/consultas.md](specs/004-consultas/contracts/consultas.md)):

| Campo | Obrigatório | Regra |
| --- | --- | --- |
| `profissional` | sim | UUID de um cadastro de profissional **ativo**; inexistente, fora do formato ou inativo dão o mesmo 400 |
| `inicio` | sim | data e hora ISO 8601 (`2027-01-10T10:00`); sem fuso = horário de Brasília; de 1 minuto a 365 dias à frente |
| `duracao_minutos` | não | inteiro de 15 a 240; padrão 50 ao agendar; num `PUT` sem ele, a duração atual é mantida |
| `nome_social_pessoa_atendida` | sim | até 120 caracteres, regra de texto da spec 002 |

- A resposta traz também `id`, `profissional_nome_social` (nome social atual do cadastro, mesmo
  inativo), `fim` (início + duração), `situacao` (`agendada` ou `cancelada`), `criado_em` e
  `atualizado_em`, todos só de leitura. Datas saem com o fuso explícito (`-03:00`).
- **Dados mínimos**: da pessoa atendida, só o nome social. Não há nome civil, documento, contato
  nem observações; enviados, são ignorados e não gravados.
- **Sobreposição (409)**: duas consultas `agendada` da mesma pessoa profissional não podem ter
  intervalos `[inicio, fim)` que se cruzem. Encostadas (uma termina às 10h50, a outra começa às
  10h50) são aceitas; canceladas não contam; na remarcação, a própria consulta não conta. Dois
  pedidos simultâneos resultam em 1 consulta e 1 resposta 409 (trava na linha da pessoa
  profissional, ADR 0021).
- **Alterável só antes do início**: `PUT`, `PATCH` e `DELETE` em consulta que já começou ou que
  está cancelada respondem 409. Na atualização, a janela de 1 minuto a 365 dias só é conferida
  quando o início ou a pessoa profissional muda (um `PUT` que reenvia os dois sem mudança não a
  confere).
- **Cancelamento lógico**: `DELETE` responde 204 e muda a situação para `cancelada`; a consulta
  continua na busca e na lista, deixa de ocupar a agenda e deixa de impedir a exclusão da pessoa
  profissional. Não há como desfazer: agenda-se uma consulta nova.

**Lista e busca por profissional**: `GET /api/v1/consultas/` aceita, combináveis entre si:

| Parâmetro | Efeito | Inválido |
| --- | --- | --- |
| `page`, `page_size` | como na lista de profissionais (20 por página, máximo 100) | página inexistente: 404 |
| `profissional` | consultas desse cadastro, ativo ou inativo (histórico de quem saiu); identificador inexistente: lista vazia | 400 |
| `inicio_de`, `inicio_ate` | datas `AAAA-MM-DD` no horário de Brasília, as duas incluídas | 400; `inicio_de` depois de `inicio_ate` também |
| `situacao` | `agendada` ou `cancelada` | 400 |
| `ordering` | `inicio`, `criado_em`, `atualizado_em`, com `-` para decrescente | 400 |

A ordem padrão é por início crescente (a mais próxima primeiro), sempre terminando pelo `id`.
Parâmetro vazio ou só com espaços (`?situacao=`) e desconhecido são ignorados; filtro ou
`ordering` repetido responde 400 (ADR 0025). O nome da pessoa atendida não é
filtro, para não levar dado de saúde à URL. Os parâmetros da lista são ignorados nas rotas
`/consultas/<id>/`.

**Exemplos** (shell POSIX, como o Git Bash; `PROF` é o `id` de um cadastro de profissional e
`CONSULTA` o `id` devolvido pelo agendamento):

```bash
AUTH="Authorization: Bearer <access>"
AMANHA=$(date -d tomorrow +%F)   # no macOS: date -v+1d +%F

# Agendar (201; sem duracao_minutos, 50 minutos)
curl -s -X POST http://localhost:8000/api/v1/consultas/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{
    "profissional": "'"$PROF"'", "inicio": "'"$AMANHA"'T10:00",
    "nome_social_pessoa_atendida": "Bruno Lima"
  }'
# 201 {"id": "<uuid>", "inicio": "...T10:00:00-03:00", "duracao_minutos": 50, "fim": "...T10:50:00-03:00", "situacao": "agendada", ...}

# Buscar a agenda da pessoa profissional num período
curl -s "http://localhost:8000/api/v1/consultas/?profissional=$PROF&inicio_de=$AMANHA&inicio_ate=$AMANHA&situacao=agendada" -H "$AUTH"

# Remarcar (só os campos enviados mudam; o fim é recalculado)
curl -s -X PATCH http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"inicio": "'"$AMANHA"'T14:00", "duracao_minutos": 60}'

# Cancelar (204 sem corpo; a consulta continua visível como cancelada)
curl -i -X DELETE http://localhost:8000/api/v1/consultas/$CONSULTA/ -H "$AUTH"
```

Roteiro completo de validação em
[specs/004-consultas/quickstart.md](specs/004-consultas/quickstart.md).

## Contas de recebimento

A carteira da Asaas (`walletId`) de cada pessoa profissional, para onde vai a parte dela em cada
cobrança (spec `006-asaas-mock`). Uma conta por pessoa profissional, exigida antes da primeira
cobrança. Todas as rotas exigem `Authorization: Bearer <access>`.

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/contas-recebimento/` | 200 lista paginada (filtro `profissional`) | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/contas-recebimento/` | 201 conta | 400, 401, 409, 415, 429 |
| `GET` | `/api/v1/contas-recebimento/<id>/` | 200 conta | 401, 404, 429 |
| `PUT`, `PATCH` | `/api/v1/contas-recebimento/<id>/` | 200 conta (só a carteira muda) | 400, 401, 404, 415, 429 |

- `profissional`: UUID de um cadastro ativo; não pode ser trocado depois. `carteira`: UUID, o
  formato do `walletId` da Asaas. A API não confere na Asaas se a carteira existe: uma carteira
  errada só aparece como 502 ao pedir a cobrança.
- `DELETE` responde 405: a conta não é apagada. Trocar a carteira vale para cobranças novas.

```bash
curl -s -X POST http://localhost:8000/api/v1/contas-recebimento/ -H "$AUTH" \
  -H "Content-Type: application/json" \
  -d '{"profissional": "'"$PROF"'", "carteira": "7bafd95a-e783-4a62-9be1-23999af742c6"}'
# 201 {"id": "<uuid>", "profissional": "<uuid>", "carteira": "7bafd95a-...", "criado_em": "...", "atualizado_em": "..."}
```

## Cobranças

A cobrança de uma consulta agendada, criada na Asaas com a divisão do valor (spec
`006-asaas-mock`). Todas as rotas exigem `Authorization: Bearer <access>`. Como funciona a
divisão, o mock e o sandbox: [docs/ASAAS.md](docs/ASAAS.md).

| Método | Rota | Sucesso | Erros possíveis |
| --- | --- | --- | --- |
| `GET` | `/api/v1/cobrancas/` | 200 lista paginada (filtros `consulta` e `situacao`) | 400, 401, 404 (página), 429 |
| `POST` | `/api/v1/cobrancas/` | 201 cobrança | 400, 401, 409, 415, 429, 502 |
| `GET` | `/api/v1/cobrancas/<id>/` | 200 cobrança | 401, 404, 429 |
| `DELETE` | `/api/v1/cobrancas/<id>/` | 204 sem corpo (cancela) | 401, 404, 409, 429, 502 |

`PUT` e `PATCH` respondem 405: para mudar valor ou forma, cancele e peça outra. Contrato completo
em [specs/006-asaas-mock/contracts/cobrancas.md](specs/006-asaas-mock/contracts/cobrancas.md).

| Campo do pedido | Obrigatório | Regra |
| --- | --- | --- |
| `consulta` | sim | UUID de uma consulta agendada que ainda não começou |
| `valor` | sim | de `10.00` a `5000.00`, até 2 casas |
| `forma_pagamento` | não | `pix` (padrão) ou `boleto`; cartão não é aceito |
| `cpf_cnpj_pagador` | sim | CPF ou CNPJ válido, com ou sem pontuação; vai para a Asaas e **nunca** é guardado nem devolvido |

- A resposta traz `situacao` (`pendente`, `paga`, `vencida`, `cancelada` ou `estornada`),
  `vencimento` (3 dias depois, ou o dia da consulta, se for antes), `link_pagamento`, `asaas_id`
  e a divisão: `percentual_profissional`, `valor_profissional` e `valor_lacrei` (que somam o
  `valor`; a taxa da Asaas sai de `valor_lacrei`).
- Uma cobrança `pendente` ou `paga` por consulta: um segundo pedido responde 409, e dois pedidos
  simultâneos resultam em uma cobrança e um 409.
- **Cancelamento**: `DELETE` de cobrança `pendente` ou `vencida` cancela na Asaas e responde 204;
  paga, cancelada ou estornada responde 409 (estorno só no painel da Asaas).
- Cobrança e consulta são canceladas por **rotas separadas**: o `DELETE` da consulta não cancela
  a cobrança, nem o contrário (ADR 0039).

```bash
# Pedir (201; PIX por padrão)
curl -s -X POST http://localhost:8000/api/v1/cobrancas/ -H "$AUTH" \
  -H "Content-Type: application/json" \
  -d '{"consulta": "'"$CONSULTA"'", "valor": "99.99", "cpf_cnpj_pagador": "529.982.247-25"}'
# 201 {"id": "<uuid>", "situacao": "pendente", "valor_profissional": "79.99", "valor_lacrei": "20.00", "link_pagamento": "https://pagamento.mock.invalid/...", ...}

# Listar as pagas
curl -s "http://localhost:8000/api/v1/cobrancas/?situacao=paga" -H "$AUTH"

# Cancelar (204 sem corpo)
curl -i -X DELETE http://localhost:8000/api/v1/cobrancas/$COB_ID/ -H "$AUTH"
```

O CPF do exemplo é um número de teste com dígitos válidos.

## Webhook da Asaas

`POST /api/v1/webhooks/asaas/` recebe os avisos da Asaas sobre as cobranças. É a única rota de
domínio sem o token de acesso: a Asaas se identifica pelo cabeçalho `asaas-access-token`, que
precisa ser igual a `ASAAS_WEBHOOK_TOKEN` (sem a variável, tudo é recusado com 401). Não conta
nos limites de requisição.

| Evento | Efeito |
| --- | --- |
| `PAYMENT_RECEIVED`, `PAYMENT_CONFIRMED` | `pendente` ou `vencida` → `paga`, com `data_pagamento` |
| `PAYMENT_OVERDUE` | `pendente` → `vencida` |
| `PAYMENT_DELETED` | `pendente` ou `vencida` → `cancelada` |
| `PAYMENT_REFUNDED` | `paga` → `estornada` |

Responde 200 `{"recebido": true}` também para evento repetido, fora de ordem, de outro tipo ou de
cobrança desconhecida, sem mudar nada (a Asaas só considera entregue o que recebe 200); também
para o pagamento de uma cobrança vencida que já foi substituída, com aviso `resultado=conflito`
no log (E-030, ver `docs/ASAAS.md`). Corpo sem
`event`, ou sem `payment.id` e `payment.externalReference`, responde 400; token ausente ou
diferente, 401.

O `.env.example` não define `ASAAS_WEBHOOK_TOKEN`, então, logo depois do `cp .env.example .env`,
o webhook responde 401 a tudo. Para testá-lo localmente, gere o token, grave no `.env` sem
exibi-lo e recrie o contêiner da API para ele ler a variável nova (mesmo passo do
[docs/ASAAS.md](docs/ASAAS.md#1-serviço-no-ar-token-do-webhook-e-conta-da-api)):

```bash
echo "ASAAS_WEBHOOK_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
docker compose up -d web
```

```bash
WEBHOOK_TOKEN=$(grep '^ASAAS_WEBHOOK_TOKEN=' .env | cut -d= -f2-)   # lê sem exibir
curl -s -X POST http://localhost:8000/api/v1/webhooks/asaas/ \
  -H "Content-Type: application/json" -H "asaas-access-token: $WEBHOOK_TOKEN" \
  -d '{"id": "evt_1", "event": "PAYMENT_RECEIVED", "payment": {"id": "<asaas_id da cobrança>"}}'
# 200 {"recebido": true}
```

Ciclo completo com o mock, sandbox, fila interrompida e configuração do painel em
[docs/ASAAS.md](docs/ASAAS.md).

## Limites de requisição

| Onde | Contado por | Padrão | Variável |
| --- | --- | --- | --- |
| `POST /api/v1/auth/token/` | IP | 5 por minuto | `THROTTLE_RATE_TOKEN` |
| Requisições anônimas (na prática, a renovação de token) | IP | 60 por hora | `THROTTLE_RATE_ANON` |
| Requisições autenticadas | conta | 1000 por hora | `THROTTLE_RATE_USER` |
| `GET /api/v1/health/` | — | sem limite | — |
| `POST /api/v1/webhooks/asaas/` | — | sem limite (protegido pelo token próprio) | — |

Ao exceder, a resposta é `429` com `code` `throttled` e o cabeçalho `Retry-After` em segundos.
Pedidos de token com senha errada também contam, para frear tentativas de adivinhar senhas.

Onde a contagem fica:

- **Produção**: numa tabela do PostgreSQL (`cache_limites`, criada pelo job `deploy`), igual para
  todos os workers e preservada entre deploys. Pedidos em sequência são contados exatamente;
  pedidos simultâneos do mesmo cliente podem passar alguns a mais, limitação dos limites nativos
  do DRF.
- **Desenvolvimento**: na memória de cada worker do gunicorn. Com `WEB_CONCURRENCY=2`, o limite
  efetivo pode chegar ao dobro, e reiniciar o serviço zera a contagem (ADR 0013).

## CORS

Só as origens listadas em `CORS_ALLOWED_ORIGINS` recebem autorização do navegador (o padrão do
`.env.example` é `http://localhost:3000`). Cada origem é `esquema://host[:porta]`, sem barra
final. `*` ou uma origem em formato inválido impedem o serviço de iniciar; lista vazia significa
nenhuma origem. O navegador pode enviar `Authorization` e `X-Request-ID` e ler o `X-Request-ID`
da resposta; cookies entre origens não são aceitos.

Em produção, `CORS_ALLOWED_ORIGINS` fica **vazia** até a spec 007 (nenhum site chama a API pelo
navegador ainda). A página de documentação não precisa de CORS, porque é servida pela própria API.

```bash
curl -i -X OPTIONS http://localhost:8000/api/v1/auth/token/refresh/ \
  -H "Origin: http://localhost:3000" -H "Access-Control-Request-Method: POST"
# 200, sem corpo, com access-control-allow-origin: http://localhost:3000
```

## Logs

Toda saída de log vai para o `stdout`, **um objeto JSON por linha** (`docker compose logs -f web`).
Cada requisição gera exatamente um registro de acesso no logger `api.access`:

```json
{"timestamp": "2026-12-09T14:03:12.481Z", "level": "INFO", "logger": "api.access", "message": "Requisição atendida.", "request_id": "3f0c9a2e-1b7d-4c55-9e1a-6d2f8b0c4a17", "method": "GET", "path": "/api/v1/health/", "status": 200, "duration_ms": 12}
```

- Nível pelo status: `INFO` abaixo de 400, `WARNING` de 400 a 499, `ERROR` a partir de 500.
- Toda resposta 401 gera também um aviso em `api.auth` com o código do erro.
- Erros inesperados trazem a chave `exception` com o tipo, a sequência de chamadas
  (`arquivo:linha em função`) e os tipos das causas, **sem a mensagem da exceção**, que pode
  conter dados enviados pela pessoa.
- **Nunca aparecem**: corpo da requisição ou da resposta, cabeçalho `Authorization` ou `Cookie`,
  senha, token, query string, nome de usuário, id da conta, e-mail ou outro dado pessoal.
- Exceção conhecida: as linhas de início e parada dos workers do gunicorn continuam em texto
  (não trazem dados de requisição).

## Checagem de produção

Em produção (`config.settings.production`, com `APP_ENV` `staging` ou `production`), o serviço
redireciona HTTP para HTTPS com 301 (exceto o health, que responde pelos dois), envia HSTS de 1
ano e marca os cookies como seguros. A checagem de segurança do Django confere isso:

```bash
DJANGO_SETTINGS_MODULE=config.settings.production APP_ENV=production \
DJANGO_ALLOWED_HOSTS=api.exemplo.org DJANGO_SECRET_KEY="<50+ caracteres aleatórios>" \
DATABASE_URL="postgres://checagem:checagem@checagem/checagem?sslmode=require" \
poetry run python manage.py check --deploy --fail-level WARNING
# System check identified no issues (0 silenced).
```

O `--fail-level WARNING` é obrigatório: sem ele, o comando termina com código 0 mesmo com
alertas. A checagem não conecta ao banco, por isso a `DATABASE_URL` pode ser fictícia (mas
precisa ter `sslmode`). A checagem também gera o schema OpenAPI e reprova os avisos do gerador.

## Testes, cobertura e lint

```bash
docker compose up -d db
poetry install
poetry run coverage run manage.py test && poetry run coverage report
poetry run ruff check .
poetry run ruff format --check .
```

Os testes rodam sempre contra PostgreSQL (nunca SQLite). O `manage.py` usa as settings de teste
automaticamente no subcomando `test`. A cobertura mínima é 70% (o relatório reprova abaixo
disso); ao fim da spec 006, são 722 testes e a cobertura total está em 99%. Nenhum teste chama
a rede: as settings de teste fixam o mock da Asaas.

Os testes ficam em `apps/<app>/tests/test_*.py`, um teste por comportamento, com o nome dizendo
o que se espera (por exemplo, `test_cria_consulta_no_passado_retorna_400`). Os testes de
endpoint usam `rest_framework.test.APITestCase`, cujo cliente simula a requisição HTTP sem
servidor nem rede e passa por URLs, middlewares e views até o PostgreSQL; regras isoladas
(serviços, sanitização, gateway) usam o `TestCase` ou o `SimpleTestCase` do Django. Todo endpoint
é testado no caminho feliz e nos erros 400 (entrada inválida), 401 (sem token, nas rotas que o
exigem) e 404 (recurso inexistente) e, quando há regra de negócio, no 409
(conflito, como horário sobreposto), como exige o princípio II da
[constituição](.specify/memory/constitution.md).

Rodar só os testes de uma app (o banco precisa estar no ar):

```bash
poetry run python manage.py test apps.consultas
```

## O que a CI verifica

O workflow [.github/workflows/ci.yml](.github/workflows/ci.yml) roda em todo push e pull request.
Os três primeiros jobs são independentes e precisam passar; o quarto só existe na `main`:

| Job | Quando | O que faz | Reprova quando |
| --- | --- | --- | --- |
| `lint` | sempre | `ruff check`, `ruff format --check`, schema OpenAPI com `spectacular --validate --fail-on-warn` e a [checagem de produção](#checagem-de-produção) | erro de lint, arquivo fora do formato, aviso do gerador do schema ou qualquer alerta de segurança de produção |
| `test` | sempre | testes com cobertura contra PostgreSQL 17 | teste falhando ou cobertura abaixo de 70% |
| `build` | sempre | `docker build` da imagem, sem publicar | Dockerfile quebrado |
| `deploy` | só em push na `main`, com os três acima verdes | publica em produção ([Deploy e produção](#deploy-e-produção)) | migration com erro, collation ausente, gancho recusado ou health sem o commit novo em 12 min |

Fora da `main`, um push novo cancela a execução anterior da mesma branch. Na `main`, nada é
cancelado, para não interromper um deploy no meio das migrations.

## Documentação da API

- `GET /api/v1/docs/`: página Swagger UI para ler e experimentar a API no navegador.
- `GET /api/v1/schema/`: schema OpenAPI 3 em JSON, gerado do código a cada chamada.

As duas são públicas (não pedem token) e só aceitam `GET`; outro método responde 405 no envelope
de erro. O schema descreve todas as rotas, os filtros das listas, a paginação e as respostas de
erro de cada operação, com exemplos.

Para experimentar uma rota protegida pela página:

1. Abra `http://localhost:8000/api/v1/docs/` (ou o endereço de produção).
2. Em `POST /api/v1/auth/token/`, clique em **Try it out**, preencha usuário e senha e execute.
3. Copie o valor de `access` da resposta, clique em **Authorize** e cole o token.
4. Execute qualquer rota, por exemplo `GET /api/v1/consultas/`.

O token colado na página não fica guardado no navegador: ao recarregar, é preciso autorizar de
novo. Os arquivos da página (Swagger UI 5.33.1) vêm do CDN jsDelivr, com a versão fixa.

Gerar o schema em arquivo, como a CI faz (o arquivo não é versionado):

```bash
poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json
```

## Deploy e produção

Produção roda no **Render** (plano gratuito, 1 instância, imagem do `Dockerfile`) com banco
**PostgreSQL 17 no Neon** (plano gratuito), sempre por HTTPS. O deploy automático do Render fica
desligado: quem publica é a CI.

### Fluxo de um merge na `main`

1. A CI roda `lint`, `test` e `build`. Qualquer um vermelho: nada é publicado.
2. O job `deploy`, com a conexão do Neon, roda `migrate`, `createcachetable` (tabela dos limites
   de requisição) e `conferir_banco` (confere a collation `pt-BR-x-icu` da lista por nome). Erro
   em qualquer passo: o job para e a produção continua na versão anterior.
3. O job chama o gancho de deploy do Render com o commit exato que passou na CI (`ref=<sha>`).
4. O Render constrói a imagem e só põe a versão nova no ar quando o health dela responde. Se não
   responder, a versão anterior continua.
5. O job consulta `GET /api/v1/health/` a cada 15 s, por até 12 min, até o `version` ser o commit
   do merge. Passou disso: job vermelho.

Tempo do merge até a produção, medido em 2026-12-11: **2 min 24 s** (merge às 12:13:59 UTC;
lint, test, build, migrations e gancho aceito 1 min 7 s depois; health com o commit novo às
12:16:23). Meta: até 15 min.

O job `deploy` usa só duas credenciais, guardadas no ambiente `producao` do GitHub (restrito à
`main`): `RENDER_DEPLOY_HOOK_URL` (gancho do Render) e `DATABASE_URL` (conexão direta do Neon). A
variável `PRODUCAO_URL` (não secreta) guarda o endereço público.

### Regra para migrations

Entre o `migrate` e o fim do deploy (alguns minutos), a versão **anterior** do código atende com o
banco **novo**. Por isso, toda migration precisa funcionar com o código anterior:

- coluna nova entra com valor padrão ou como opcional;
- remover coluna ou tabela só num deploy seguinte, quando nenhuma versão no ar a usa mais.

A mesma regra torna o [rollback](docs/ROLLBACK.md) de código seguro.

### Variáveis do serviço no Render

Definidas no painel do Render; nenhum valor secreto vai para o Git, a imagem ou o log.

| Variável | Valor |
| --- | --- |
| `APP_ENV` | `production` |
| `DJANGO_SECRET_KEY` | 50+ caracteres aleatórios (**segredo**) |
| `DJANGO_ALLOWED_HOSTS` | `lacrei-consultas-api.onrender.com` |
| `DATABASE_URL` | conexão direta do Neon (sem `-pooler`), com `sslmode=require` ou mais forte (**segredo**); em uso: `sslmode=require&channel_binding=require`, como o Neon entrega (`verify-full` não testado) |
| `CORS_ALLOWED_ORIGINS` | vazia |
| `THROTTLE_NUM_PROXIES` | `1` (ressalva abaixo) |
| `THROTTLE_RATE_TOKEN`, `THROTTLE_RATE_ANON`, `THROTTLE_RATE_USER` | `5/min`, `60/hour`, `1000/hour` |
| `PORT` | `8000` (porta do gunicorn na imagem) |
| `WEB_CONCURRENCY` | `2` (o Render injeta um valor próprio se não for definida) |

Não definidas no Render: `DJANGO_SETTINGS_MODULE` (a imagem já usa produção), `APP_VERSION` (vale
o `RENDER_GIT_COMMIT`), `RUN_MIGRATIONS_ON_START` e `DJANGO_DEBUG`. O Render confere a saúde em
`/api/v1/health/` (com barra final).

**Ressalva do `THROTTLE_NUM_PROXIES`** (medido em 2026-12-11, [E-027](docs/DECISOES_E_ERROS.md)):
no Render, o `X-Forwarded-For` que chega à API só traz endereços internos do próprio Render, não o
de quem chama. Com `1`, os limites contam por intermediário do Render: quem erra a senha 5 vezes
pode bloquear por 1 min o login de outras pessoas que passam pelo mesmo intermediário. Com `2` ou
`3`, todos caem num balde só (`127.0.0.1`), o que é pior. Contar por pessoa exige ler outro
cabeçalho, mudança de código registrada como melhoria M-030.

### Primeira conta da API em produção

O plano gratuito não tem shell no servidor. A conta é criada do computador da pessoa responsável,
com o repositório clonado e as dependências instaladas, apontando para o Neon só naquele terminal:

```bash
read -rs DATABASE_URL && export DATABASE_URL   # cole a conexão direta do Neon; não ecoa, não vai para o histórico
poetry run python manage.py createsuperuser    # a senha é digitada sem eco
unset DATABASE_URL
```

Funciona porque a `DATABASE_URL` prevalece sobre as `POSTGRES_*` do `.env`. No Windows, rode no
**Git Bash**: no PowerShell, `read -rs` não existe e `&&` dá erro de sintaxe (PowerShell 5.1), e
nada é definido.

### O que esperar do plano gratuito

- O serviço do Render **suspende depois de 15 min sem tráfego**; a primeira chamada depois disso
  leva cerca de 1 min para responder. Medido em 2026-12-11: **cerca de 49 s** até o primeiro 200.
- O banco do Neon **suspende depois de 5 min sem uso** e volta sozinho na conexão seguinte.
  Primeira chamada ao health depois de 6 min parado: **200 em 0,50 s** (enquanto o serviço está
  ativo, o próprio Render chama o health a cada 5 s, então o banco não chega a suspender).
- Com o banco fora do ar, o health responde 503. Se isso durar mais de 15 s, o Render tira a
  instância do tráfego, e quem chama recebe a página de erro do Render, não o 503 da API. Medido
  em 2026-12-11 com a senha do banco trocada: 503 em 0,27 a 0,60 s e, 13 s depois, 502 do Render.
- Rollback pelo painel só alcança os **2 deploys anteriores**; restauração do banco só até **6 h**
  para trás. Resumo em [Rollback](#rollback).

### Rollback

Como voltar a produção para uma versão boa. O procedimento completo, passo a passo, está em
[docs/ROLLBACK.md](docs/ROLLBACK.md); antes de escolher o caminho, ele manda conferir o SHA no
ar (campo `version` do health) e se o merge com problema trouxe migration.

| Caminho | Quando usar | Como |
| --- | --- | --- |
| 1. Só código | o caso comum: a versão nova tem defeito e não trouxe migration | no painel do Render, **Rollback** no deploy com o SHA bom (só os **2 deploys anteriores**); mais antigo que isso, o gancho de deploy com o commit exato |
| 2. Com migration | o merge com problema trouxe migration | se ela só acrescenta, caminho 1 e correção num PR novo; desfazer a migration só se a regra abaixo foi quebrada |
| 3. Dados | dados errados ou apagados; vem **antes** dos outros | restauração do Neon para um momento anterior ao deploy, até **6 h** para trás; o que foi gravado depois se perde |
| 4. Impedir que volte | sempre, no fim | `git revert` do merge num PR novo, senão o próximo merge publica o defeito de novo |

A regra de migrations ([acima](#regra-para-migrations)) é o que torna o revert seguro: coluna
nova entra com valor padrão ou como opcional, e remover coluna ou tabela só num deploy seguinte.
Assim a versão anterior do código funciona com o banco novo.

Ensaio do caminho 1 em produção, em 2026-12-11: **44 s** do clique em Rollback até o health
mostrar o SHA anterior. Um monitor chamou o health durante todo o ensaio, inclusive na troca
(104 chamadas, uma a cada 2 s), e todas responderam 200.

Segredo exposto por engano (em commit, log, PR ou chat): trocar o segredo em todo lugar onde ele
é usado e, no caso da chave do Django e da senha do banco, publicar de novo o mesmo commit;
apagar a mensagem não basta. Detalhes por segredo em
[docs/ROLLBACK.md](docs/ROLLBACK.md#segredo-exposto-por-engano).

## Ambientes

Hoje existem dois ambientes, e **não há staging no ar** (staging, ou homologação, é um ambiente
separado da produção onde uma versão é conferida antes de ir ao ar):

| Ambiente | Onde | `APP_ENV` |
| --- | --- | --- |
| Local | Docker Compose ou `runserver`, com o PostgreSQL do compose | `development` |
| Produção | Render (plano gratuito) com PostgreSQL 17 no Neon (plano gratuito) | `production` |

O que já está pronto para um staging: as settings de produção (`config/settings/production.py`)
aceitam `APP_ENV=staging`, com as mesmas exigências de produção. O que faltaria:

1. uma branch `staging` do banco no Neon;
2. um segundo serviço no Render, com a mesma imagem, `APP_ENV=staging`, a conexão da branch nova
   e segredos próprios;
3. um job na CI que publica no staging com o mesmo roteiro do job `deploy`;
4. um ambiente `staging` no GitHub com os segredos dele;
5. a regra de promoção: só vai à `main` o que passou no staging.

Por que não agora e do que abrimos mão: [ADR 0040](docs/adr/0040-producao-unica-sem-staging-com-staging-documentado.md).
Os passos, com o custo estimado (1 a 2 dias), estão na melhoria M-045 de
[docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md#melhorias-propostas).

## Decisões técnicas

As escolhas principais, com o motivo em uma linha. Cada uma tem um ADR (registro de decisão de
arquitetura: contexto, opções, decisão e do que abrimos mão).

| Área | Decisão | Motivo | ADR |
| --- | --- | --- | --- |
| Stack e banco | PostgreSQL 17 em todos os ambientes, inclusive testes e CI | SQLite é proibido: diferenças de tipo, fuso e restrições entre bancos escondem erros que só apareceriam em produção | [0009](docs/adr/0009-postgresql-17-em-todos-os-ambientes.md) |
| Stack e banco | Settings divididas por ambiente e `DEBUG` desligado por padrão | com `DEBUG` ligado, o Django devolve páginas HTML com stack trace, o que quebra a regra "toda resposta é JSON" | [0001](docs/adr/0001-settings-por-ambiente-e-debug-desligado.md) |
| Autenticação e proteção | JWT com simplejwt (acesso de 15 min, renovação de 24 h), sem rotação nem revogação | token assinado que carrega a própria validade, sem consulta a tabela; rota sem credencial responde 401 | [0010](docs/adr/0010-autenticacao-jwt-sem-rotacao-nem-revogacao.md) |
| Autenticação e proteção | CORS só para as origens de `CORS_ALLOWED_ORIGINS`, validadas na inicialização | `*`, caminho ou barra final derrubam a subida em vez de liberar origens por engano | [0012](docs/adr/0012-cors-com-origens-validadas-na-inicializacao.md) |
| Autenticação e proteção | Limites de requisição com contagem no próprio PostgreSQL | em memória, 2 workers dobravam o limite e cada deploy zerava a contagem | [0028](docs/adr/0028-limites-com-cache-em-banco-e-num-proxies-medido.md) |
| Formato de erro | Envelope de erro único para DRF e Django | todo erro sai em `{"error": {...}}`, com a mensagem da tabela do projeto, nunca o texto da exceção | [0004](docs/adr/0004-envelope-de-erro-unico.md) |
| Formato de erro | Identificador da requisição em `X-Request-ID` (UUID4) | acha o registro exato no log sem pedir dado pessoal; valor recebido só é aceito se for seguro | [0005](docs/adr/0005-identificador-da-requisicao-uuid4.md) |
| Exclusão e cancelamento | Exclusão lógica de profissional, recusada com 409 se houver consulta agendada que ainda não terminou | quem sai não recebe consultas, mas as passadas continuam dizendo quem atendeu | [0018](docs/adr/0018-exclusao-logica-e-recusa-por-consultas-futuras.md) |
| Exclusão e cancelamento | Cancelamento lógico e consulta imutável depois do início | a consulta cancelada é histórico da agenda e base da cobrança | [0022](docs/adr/0022-cancelamento-logico-e-consulta-imutavel-depois-do-inicio.md) |
| Sobreposição de consultas | Trava (`select_for_update`) na linha da pessoa profissional | conferir antes de gravar não basta: dois pedidos simultâneos passariam juntos; sem dependência nova | [0021](docs/adr/0021-sobreposicao-e-exclusao-serializadas-por-trava-na-pessoa-profissional.md) |
| Deploy, CI e ambientes | Deploy pela CI, com migrations e conferência do banco antes do gancho do Render no commit exato | só publica o commit que passou na CI; erro de migration para tudo antes de a versão nova ir ao ar | [0026](docs/adr/0026-deploy-pela-ci-com-gancho-do-render-no-commit-exato.md) |
| Deploy, CI e ambientes | Produção única, sem staging, com o staging documentado em [Ambientes](#ambientes) | criar um segundo ambiente custaria 1 a 2 dias que o prazo não tem; os passos ficam registrados para quem continuar | [0040](docs/adr/0040-producao-unica-sem-staging-com-staging-documentado.md) |
| Documentação da API | Schema OpenAPI com drf-spectacular e uma AutoSchema própria | o gerador não conhece o envelope de erro; a classe o acrescenta, e testes reprovam rota sem documentação | [0031](docs/adr/0031-schema-openapi-com-drf-spectacular-e-autoschema-propria.md) |
| Asaas | Porta de pagamentos com mock padrão, sandbox fixo, `urllib` e prazo de 10 s | rodar e testar sem conta na Asaas e sem rede; nunca a produção da Asaas; nenhuma dependência nova | [0033](docs/adr/0033-porta-de-pagamentos-com-mock-padrao-sandbox-fixo-urllib-e-prazo-de-10-s.md) |
| Asaas | CPF/CNPJ da pessoa pagadora só em trânsito | o documento vai só para a Asaas e é descartado: nunca é guardado, devolvido nem registrado em log | [0037](docs/adr/0037-cpf-cnpj-da-pessoa-pagadora-so-em-transito.md) |

A lista completa (40 ADRs), com os erros encontrados e as melhorias registradas, está no índice
de [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md).

## LGPD e dados pessoais

O que a API faz para proteger dados pessoais e o que ainda não faz. Esta seção não afirma
conformidade com a LGPD (Lei Geral de Proteção de Dados): descreve o que existe.

### O que a API faz

- Identifica a pessoa profissional pelo nome social e não coleta nome civil
  ([constituição, princípio V](.specify/memory/constitution.md), [ADR 0016](docs/adr/0016-cadastro-de-profissionais-com-nome-social-e-listas-fechadas.md)).
- Da pessoa atendida, a consulta guarda só o nome social ([ADR 0020](docs/adr/0020-consulta-com-nome-social-da-pessoa-atendida-duracao-e-fim-guardado.md)).
- O CPF/CNPJ de quem paga só passa pela API a caminho da Asaas: nunca é guardado, devolvido nem
  registrado em log ([ADR 0037](docs/adr/0037-cpf-cnpj-da-pessoa-pagadora-so-em-transito.md)).
- Os logs, em JSON, têm uma lista fechada de campos, sem senha, token, corpo da requisição nem
  dado pessoal, e as exceções saem sem a mensagem ([ADR 0014](docs/adr/0014-logs-json-com-excecao-sem-mensagem.md)).
- Exclusão de profissional e cancelamento de consulta são lógicos, para manter o histórico
  ([ADR 0018](docs/adr/0018-exclusao-logica-e-recusa-por-consultas-futuras.md), [ADR 0022](docs/adr/0022-cancelamento-logico-e-consulta-imutavel-depois-do-inicio.md)).
- Segredos ficam só em variáveis de ambiente, e um teste varre todo arquivo versionado atrás de
  chave e token reais ([ADR 0037](docs/adr/0037-cpf-cnpj-da-pessoa-pagadora-so-em-transito.md)).
  Testes e exemplos usam só dados fictícios.

### O que ainda não faz

- Não há papéis nem dono por registro: toda conta autenticada lê e altera todos os cadastros,
  consultas, contas de recebimento e cobranças. Só a equipe de operação cria contas (não há
  cadastro público), o que limita quem entra, mas não o que cada conta vê (melhoria M-046 em
  [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md#melhorias-propostas)).
- Não há política de retenção: cadastros inativos e consultas antigas ficam guardados sem prazo
  (melhorias M-012 e M-015 em [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md#melhorias-propostas)).
- A exclusão lógica mantém os dados de quem saiu; não existe exclusão definitiva pela API.
- Não há rota para a pessoa titular pedir acesso aos próprios dados ou a exclusão deles, nem
  registro de consentimento.
- Dados apagados ou alterados continuam no histórico de restauração do Neon por até 6 h
  ([docs/ROLLBACK.md](docs/ROLLBACK.md)).
- Uma restauração no Neon deixa uma branch `<nome>_old_<momento>` com dados pessoais, que só sai
  quando alguém a apaga à mão ([docs/ROLLBACK.md](docs/ROLLBACK.md#caminho-3-dados-corrompidos-ou-apagados)).
- Cada cobrança cria na Asaas um cliente com o nome social da pessoa atendida e o CPF/CNPJ de
  quem paga; a API não guarda o documento, mas também não apaga nem reaproveita esses clientes
  (melhoria M-036 em
  [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md#melhorias-propostas), [ADR 0037](docs/adr/0037-cpf-cnpj-da-pessoa-pagadora-so-em-transito.md)).

## Uso de IA e Refatoração

**Onde a IA foi usada.** Cada spec passou pelo Spec Kit 1.0.6 (especificação, clarificação,
plano, tarefas e análise de consistência com `/speckit-analyze`). O Claude Code implementou as
tarefas, revisou os PRs com `/code-review` e escreveu os `handoff.md` das specs 002 a 006; até
a spec 006, 337 dos 338 commits da `main` (fora os de merge; o que falta é o commit inicial) têm
coautoria dele. O Codex está configurado como segundo agente do revezamento definido no
[AGENTS.md](AGENTS.md), mas não foi usado nesta versão. O merge de cada PR é da
pessoa responsável.

**Falhas que a IA gerou** (registros com o Claude Code como origem; nenhum cita o Codex):

| Categoria | Registro | O que a IA gerou |
| --- | --- | --- |
| Segurança | [E-018](docs/DECISOES_E_ERROS.md#e-018--consulta-podia-ser-cancelada-ou-remarcada-depois-de-começar-se-o-pedido-esperasse-uma-trava) | o relógio era lido antes de esperar a trava; um pedido que esperava podia cancelar ou remarcar uma consulta que já tinha começado |
| Modelagem | [E-014](docs/DECISOES_E_ERROS.md#e-014--atualização-podia-reativar-um-cadastro-excluído) | a atualização gravava todas as colunas com os valores lidos antes e podia reativar um cadastro excluído |
| Testes | [E-032](docs/DECISOES_E_ERROS.md#e-032--teste-do-502-falhava-quando-o-request_id-continha-400) | um teste procurava "400" na resposta inteira e falhava em cerca de 0,7% das execuções, quando o `request_id` aleatório continha esse trecho |
| Tipagem | [E-029](docs/DECISOES_E_ERROS.md#e-029--carteira-e-consulta-aceitavam-um-número-no-lugar-do-uuid) | o campo de UUID aceitava o número `123` como carteira de recebimento e gravava um UUID que ninguém informou |

**Como foi refatorado.**

- E-018: o relógio passou a ser lido depois de todas as travas do pedido, com um teste que
  simula a espera.
- E-014: o serviço relê a linha com trava, só se o cadastro estiver ativo, e grava só os campos
  enviados.
- E-032: o teste procura os termos no envelope com o `request_id` zerado, sem afrouxar nenhuma
  verificação.
- E-029: um campo próprio só aceita texto no formato UUID, com o número `123` entre os casos
  recusados.

As falhas foram achadas pelo `/code-review` nos PRs (E-014, E-018), pela suíte de testes (E-029,
E-032), pelo `/speckit-analyze` e pelas conferências do quickstart de cada spec; o índice
completo está em [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md). A pessoa responsável
decidiu diferente da IA em pontos registrados: na revisão do PR #9, mandou corrigir só os achados
1 e 3 e transformar os achados 2, 4, 5 e 6 em melhorias; e o achado do prazo da Asaas medido por
relógio (M-039) ficou documentado, sem mudar código.

**Dados nos prompts (LGPD).** Os testes e os exemplos usam só dados fictícios. Nenhum dado
pessoal real foi exposto, e nenhuma chave, token ou senha exposta continua valendo. A regra é
ler segredos sem eco (`read -rs`), sem colá-los no chat com os agentes.

## Documentação

- [docs/ROADMAP.md](docs/ROADMAP.md): ordem das specs e status.
- [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md): índice das decisões, erros encontrados,
  melhorias e dependências.
- [docs/adr/](docs/adr/): uma decisão técnica por arquivo, com o que abrimos mão.
- [docs/ROLLBACK.md](docs/ROLLBACK.md): como voltar a produção para uma versão boa.
- [docs/ASAAS.md](docs/ASAAS.md): cobranças com a Asaas, mock e sandbox, passo a passo.
- [docs/ARQUITETURA.md](docs/ARQUITETURA.md): apps, caminho de uma requisição e fluxo da
  cobrança, sem precisar ler o código.
- [specs/001-fundacao/](specs/001-fundacao/),
  [specs/002-seguranca-auth-logs/](specs/002-seguranca-auth-logs/),
  [specs/003-profissionais/](specs/003-profissionais/),
  [specs/004-consultas/](specs/004-consultas/),
  [specs/005-cicd-docs/](specs/005-cicd-docs/),
  [specs/006-asaas-mock/](specs/006-asaas-mock/) e
  [specs/007-entrega/](specs/007-entrega/): especificação, plano e contratos desta versão.
