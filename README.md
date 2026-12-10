# API de Consultas · Lacrei Saúde

API REST (Django 5.2 + Django REST Framework) para gerenciar profissionais de saúde e consultas.
Desafio técnico da Lacrei Saúde.

## O que esta versão entrega

Esta versão reúne a **fundação** (spec `001-fundacao`), a camada de **segurança, autenticação e
logs** (spec `002-seguranca-auth-logs`), o **cadastro de profissionais** (spec
`003-profissionais`) e o **agendamento de consultas** (spec `004-consultas`). Próximos passos em
[docs/ROADMAP.md](docs/ROADMAP.md). Hoje o serviço já tem:

- subida completa (banco PostgreSQL 17 + API) com **um comando**;
- `GET /api/v1/health/`, público, que informa se a API e o banco estão respondendo;
- **toda** resposta em JSON, inclusive erros fora do DRF (rota inexistente, método não permitido,
  host inválido, falha interna), sempre no mesmo formato de erro;
- identificador de requisição `X-Request-ID` em toda resposta, no corpo dos erros e nos logs;
- **autenticação JWT**: obter e renovar token; toda rota, exceto token e health, exige
  `Authorization: Bearer <token>` e responde 401 sem ele;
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
- **produção endurecida**: HTTPS obrigatório, HSTS e cookies seguros, conferidos pela checagem de
  segurança do Django na CI;
- verificação automática (GitHub Actions) de lint, formatação, checagem de produção, testes com
  cobertura e build da imagem em todo push e pull request.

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

Os valores do `.env.example` funcionam localmente sem edição. O `.env` nunca vai para o Git nem
para a imagem Docker.

## Variáveis de ambiente

Cada variável está descrita no [.env.example](.env.example).

| Variável | Para quê | Padrão | Obrigatória em produção |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | Chave de assinatura do Django | — | sim |
| `DJANGO_DEBUG` | Páginas de depuração em HTML (deixe `False`) | `False` | ignorada (`False` fixo) |
| `DJANGO_ALLOWED_HOSTS` | Hosts aceitos, separados por vírgula | `localhost,127.0.0.1` | sim |
| `APP_ENV` | Código do ambiente: `development`, `staging` ou `production` | `development` | sim (`staging` ou `production`) |
| `APP_VERSION` | Versão exibida no health; definida no build da imagem | `dev` | não |
| `POSTGRES_DB` | Nome do banco | — | sim |
| `POSTGRES_USER` | Usuário do banco | — | sim |
| `POSTGRES_PASSWORD` | Senha do banco | — | sim |
| `POSTGRES_HOST` | Host do banco (o compose usa `db`) | — | sim |
| `POSTGRES_PORT` | Porta do banco | `5432` | não |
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
| `THROTTLE_NUM_PROXIES` | Proxies confiáveis na frente do serviço, para achar o IP real | `0` | não (a spec 005 define o valor da plataforma) |
| `DJANGO_SECURE_HSTS_SECONDS` | Duração do HSTS em segundos (só produção) | `31536000` (1 ano) | não |

Com as settings de produção (`config.settings.production`), faltar qualquer variável obrigatória
(ou deixá-la vazia) impede a inicialização, com uma mensagem que lista só os nomes, por exemplo:
`Variáveis de ambiente obrigatórias ausentes: DJANGO_ALLOWED_HOSTS, DJANGO_SECRET_KEY`. A imagem
Docker usa as settings de produção por padrão; o `docker-compose.yml` troca para development.

Em qualquer ambiente, um valor inválido nas variáveis novas da spec 002 (por exemplo
`CORS_ALLOWED_ORIGINS=*`, `THROTTLE_RATE_TOKEN=muitos` ou `JWT_ACCESS_TOKEN_MINUTES=0`) também
impede a inicialização, com uma mensagem que diz o nome da variável e a regra.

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

As rotas de profissionais e de consultas (seções abaixo) são as rotas protegidas de domínio. Sem o
cabeçalho, qualquer rota protegida responde 401 `not_authenticated`. O health ignora o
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

## Limites de requisição

| Onde | Contado por | Padrão | Variável |
| --- | --- | --- | --- |
| `POST /api/v1/auth/token/` | IP | 5 por minuto | `THROTTLE_RATE_TOKEN` |
| Requisições anônimas (na prática, a renovação de token) | IP | 60 por hora | `THROTTLE_RATE_ANON` |
| Requisições autenticadas | conta | 1000 por hora | `THROTTLE_RATE_USER` |
| `GET /api/v1/health/` | — | sem limite | — |

Ao exceder, a resposta é `429` com `code` `throttled` e o cabeçalho `Retry-After` em segundos.
Pedidos de token com senha errada também contam, para frear tentativas de adivinhar senhas. A
contagem fica na memória de cada worker do gunicorn: com `WEB_CONCURRENCY=2`, o limite efetivo
pode chegar ao dobro, e reiniciar o serviço zera a contagem (ADR 0013).

## CORS

Só as origens listadas em `CORS_ALLOWED_ORIGINS` recebem autorização do navegador (o padrão do
`.env.example` é `http://localhost:3000`). Cada origem é `esquema://host[:porta]`, sem barra
final. `*` ou uma origem em formato inválido impedem o serviço de iniciar; lista vazia significa
nenhuma origem. O navegador pode enviar `Authorization` e `X-Request-ID` e ler o `X-Request-ID`
da resposta; cookies entre origens não são aceitos.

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
POSTGRES_DB=x POSTGRES_USER=x POSTGRES_PASSWORD=x POSTGRES_HOST=x \
poetry run python manage.py check --deploy --fail-level WARNING
# System check identified no issues (0 silenced).
```

O `--fail-level WARNING` é obrigatório: sem ele, o comando termina com código 0 mesmo com
alertas. A checagem não conecta ao banco, por isso os valores `POSTGRES_*` podem ser fictícios.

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
disso); ao fim da spec 004, são 425 testes e a cobertura total está em 99%.

## O que a CI verifica

O workflow [.github/workflows/ci.yml](.github/workflows/ci.yml) roda em todo push e pull request,
com três jobs independentes que precisam passar:

| Job | O que faz | Reprova quando |
| --- | --- | --- |
| `lint` | `ruff check`, `ruff format --check` e a [checagem de produção](#checagem-de-produção) (`check --deploy --fail-level WARNING` com as settings de produção) | erro de lint, arquivo fora do formato ou qualquer alerta de segurança de produção |
| `test` | testes com cobertura contra PostgreSQL 17 | teste falhando ou cobertura abaixo de 70% |
| `build` | `docker build` da imagem, sem publicar | Dockerfile quebrado |

## Documentação

- [docs/ROADMAP.md](docs/ROADMAP.md): ordem das specs e status.
- [docs/DECISOES_E_ERROS.md](docs/DECISOES_E_ERROS.md): índice das decisões, erros encontrados,
  melhorias e dependências.
- [docs/adr/](docs/adr/): uma decisão técnica por arquivo, com o que abrimos mão.
- [specs/001-fundacao/](specs/001-fundacao/),
  [specs/002-seguranca-auth-logs/](specs/002-seguranca-auth-logs/),
  [specs/003-profissionais/](specs/003-profissionais/) e
  [specs/004-consultas/](specs/004-consultas/): especificação, plano e contratos desta versão.
