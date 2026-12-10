# Research: Entrega contínua, deploy e documentação da API

Fase 0 do plano. Cada item traz a decisão, o porquê, as alternativas e **a fonte oficial
consultada em 2026-12-10**. Itens marcados com **(ADR)** viram ADR no fim da spec. Onde a
documentação oficial não responde, o item diz isso e define como medir no primeiro deploy, em vez
de supor.

Legenda das fontes:

- Render: [free](https://render.com/docs/free), [deploys](https://render.com/docs/deploys),
  [deploy-hooks](https://render.com/docs/deploy-hooks),
  [health-checks](https://render.com/docs/health-checks),
  [environment-variables](https://render.com/docs/environment-variables),
  [docker](https://render.com/docs/docker), [web-services](https://render.com/docs/web-services),
  [tls](https://render.com/docs/tls), [ssh](https://render.com/docs/ssh),
  [rollbacks](https://render.com/docs/rollbacks),
  [API: retrieve deploy](https://api-docs.render.com/reference/retrieve-deploy).
- Neon: [plans](https://neon.com/docs/introduction/plans),
  [scale-to-zero](https://neon.com/docs/introduction/scale-to-zero),
  [connection-pooling](https://neon.com/docs/connect/connection-pooling),
  [django](https://neon.com/docs/guides/django),
  [connect-securely](https://neon.com/docs/connect/connect-securely),
  [branch-restore](https://neon.com/docs/guides/branch-restore),
  [postgres-version-policy](https://neon.com/docs/postgresql/postgres-version-policy),
  [compatibility](https://neon.com/docs/reference/compatibility).
- Django 5.2: [cache em banco](https://docs.djangoproject.com/en/5.2/topics/cache/#database-caching),
  [createcachetable](https://docs.djangoproject.com/en/5.2/ref/django-admin/#createcachetable),
  [notas do PostgreSQL](https://docs.djangoproject.com/en/5.2/ref/databases/#postgresql-notes).
  DRF: [throttling](https://www.django-rest-framework.org/api-guide/throttling/).
  PostgreSQL 17: [collation](https://www.postgresql.org/docs/17/collation.html).
- drf-spectacular: [PyPI 0.30.0](https://pypi.org/project/drf-spectacular/),
  [settings](https://drf-spectacular.readthedocs.io/en/latest/settings.html),
  [faq](https://drf-spectacular.readthedocs.io/en/latest/faq.html),
  [changelog](https://drf-spectacular.readthedocs.io/en/latest/changelog.html), código-fonte
  ([views.py](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/views.py),
  [openapi.py](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/openapi.py),
  [spectacular.py](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/management/commands/spectacular.py),
  [contrib simplejwt](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/contrib/rest_framework_simplejwt.py)),
  [drf-spectacular-sidecar](https://pypi.org/project/drf-spectacular-sidecar/).

## R1. O que o plano gratuito do Render permite (confere o clarify)

Fatos da documentação, que sustentam as decisões dos itens seguintes:

| Pergunta | Resposta oficial | Fonte |
| --- | --- | --- |
| Pre-deploy command no plano gratuito? | **Não.** "The pre-deploy command is available for paid web services, private services, and background workers." A página do plano gratuito nem o cita. | [deploys](https://render.com/docs/deploys) |
| Shell para criar a primeira conta? | **Não.** Serviço gratuito não tem "Shell access via SSH or the Render Dashboard" nem "Running one-off jobs"; a tabela de compatibilidade marca Dashboard shell ❌ e SSH ❌. | [free](https://render.com/docs/free), [ssh](https://render.com/docs/ssh) |
| Suspensão por inatividade | Depois de **15 min** sem tráfego de entrada; acordar "takes about one minute". | [free](https://render.com/docs/free) |
| Instâncias | Só uma ("Scaling beyond a single instance" não é suportado); o Render "might restart a Free web service at any time". | [free](https://render.com/docs/free) |
| Horas por mês | 750 horas de instância gratuita por workspace; esgotadas, os serviços gratuitos ficam suspensos até o mês seguinte. | [free](https://render.com/docs/free) |
| Deploy sem indisponibilidade | "All service types redeploy with zero downtime, unless they attach a persistent disk"; se a instância nova não fica saudável em 15 min, o deploy é cancelado e a anterior continua. | [deploys](https://render.com/docs/deploys), [health-checks](https://render.com/docs/health-checks) |
| Rollback no gratuito | Sim, "only to the two most recent previous deploys"; reaproveita o artefato do build anterior (não reconstrói); pelo painel, desliga o deploy automático. | [free](https://render.com/docs/free), [rollbacks](https://render.com/docs/rollbacks) |
| Porta | O serviço escuta em `$PORT`, padrão **10000**; a variável `PORT` diz ao Render a porta do servidor. | [web-services](https://render.com/docs/web-services), [environment-variables](https://render.com/docs/environment-variables) |
| `WEB_CONCURRENCY` | Serviços criados depois de 08/12/2025 recebem `WEB_CONCURRENCY` (e `RENDER_WEB_CONCURRENCY`) do Render, "only available at runtime". O gunicorn lê essa variável. | [environment-variables](https://render.com/docs/environment-variables) |

- **Conclusão**: o clarify está certo ao rodar as migrations no job de deploy da CI (não há
  pre-deploy) e o FR-012 precisa de um caminho sem shell da plataforma (R9).
- **Consequências para a configuração do serviço** (README e [contracts/deploy.md](contracts/deploy.md)):
  - `PORT=8000` definido no Render, para não mudar o `CMD` da imagem (gunicorn em `0.0.0.0:8000`);
  - `WEB_CONCURRENCY=2` definido no Render de forma explícita: o valor que o Render injeta não
    está documentado para a instância gratuita e mudaria o número de processos da ADR 0008. O valor
    efetivo é conferido no log de subida do gunicorn no primeiro deploy.

## R2. Gatilho do deploy, commit exato e espera do fim (ADR)

- **Decisão** (confirma o clarify, FR-016 a FR-019):
  1. Deploy automático do Render em **Off** ("Choose this option if you only want to trigger
     deploys manually", [deploys](https://render.com/docs/deploys)).
  2. Job `deploy` na CI, só em `push` na `main`, com `needs: [lint, test, build]`.
  3. O job chama o gancho com `ref=<github.sha>`: o gancho aceita "appending the `ref` query
     parameter to your deploy hook URL" com o SHA do commit, então o Render constrói exatamente o
     commit que passou na CI (FR-017). Resposta 200 traz `{"deploy": {"id": "dep-..."}}`; 202
     significa que outro deploy está em andamento (sem `id`); 401/404/409 indicam gancho inválido
     ou serviço suspenso e deixam o job vermelho ([deploy-hooks](https://render.com/docs/deploy-hooks)).
     "Your deploy hook URL is a secret!": fica nos segredos do GitHub e pode ser regenerado.
  4. **Espera do fim pelo health público, não pela API do Render**: o job consulta
     `https://<serviço>/api/v1/health/` a cada 15 s até `version` ser igual a `github.sha`, com
     limite de 12 min; passou do limite, o job fica vermelho (FR-018).
- **Por que o health e não a API**: a API do Render informa o estado do deploy
  (`live`, `build_failed`, `update_failed`, `canceled`...,
  [retrieve deploy](https://api-docs.render.com/reference/retrieve-deploy)), mas exige uma chave
  de API (`Authorization: Bearer`), que seria uma **terceira** credencial com acesso à conta toda,
  contra o FR-019 (duas credenciais). O health com o commit esperado prova o que interessa: a
  versão nova está atendendo pelo endereço público. Desvantagem: falha de build só aparece como
  tempo esgotado (12 min), não como erro imediato; o painel do Render mostra a causa.
- **Por que 12 min**: o Render espera até 15 min pela saúde da instância nova
  ([health-checks](https://render.com/docs/health-checks)), mas o SC-002 dá 15 min do merge ao
  health com a CI incluída (lint, testes e build levam cerca de 3 min hoje). Um build da imagem no
  Render que passe de 12 min já viola o SC-002.
- **Concorrência**: hoje o `ci.yml` usa `cancel-in-progress: true` por branch. Na `main`, um
  segundo merge cancelaria o job de deploy do primeiro no meio das migrations. Decisão: cancelar só
  fora da `main` (`cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}`) e o job de deploy
  com grupo próprio `deploy-producao` sem cancelamento; dois merges seguidos publicam em ordem.
- **Alternativas**: "After CI Checks Pass" do Render (descartada no clarify: as migrations não
  teriam onde rodar antes do tráfego); registro de imagens com deploy por imagem (descartada no
  clarify: mais um segredo e um registro a manter); chave de API do Render para acompanhar o
  deploy (descartada acima).

## R3. Migrations, tabela de cache e collation antes do tráfego (M-005, M-010) (ADR)

- **Decisão**: o job `deploy`, antes de chamar o gancho, roda com as settings de produção e a
  conexão do Neon:
  1. `manage.py migrate --noinput`;
  2. `manage.py createcachetable` (R6);
  3. `manage.py conferir_banco` — comando novo que confere, só pelo ORM, que a collation
     `pt-BR-x-icu` existe: avalia uma consulta ordenada com
     `Collate("nome_social", "pt-BR-x-icu")` limitada a 1 linha (mesma expressão de
     `apps/profissionais/filtros.py`). Collation ausente faz o PostgreSQL recusar a consulta e o
     comando sai com código 1, sem chamar o gancho (FR-005, edge case "Collation ICU ausente").
  Qualquer passo com erro deixa o job vermelho **antes** do gancho: nenhuma versão nova recebe
  tráfego (FR-006).
- **Entrypoint**: deixa de rodar `migrate` por padrão. Só roda quando
  `RUN_MIGRATIONS_ON_START=true`, que o `docker-compose.yml` define; a imagem em produção (Render)
  nunca migra ao subir (M-005, ADR 0007). `wait_for_db` continua.
- **Uma vez por deploy**: só o job de deploy migra, e o grupo de concorrência (R2) impede dois
  jobs ao mesmo tempo. O Render gratuito tem uma instância só (R1), mas mesmo com várias nenhuma
  migraria.
- **Compatibilidade com a versão anterior**: entre o `migrate` e o fim do deploy (minutos), a
  versão anterior atende com o schema novo. A regra do FR-006 (coluna nova com padrão ou
  opcional; remoção só no deploy seguinte) entra no README e no `docs/ROLLBACK.md`. Esta spec não
  cria migration.
- **Conexão para o migrate**: direta, sem o pooler. O Neon diz "Use a direct connection for:
  Schema migrations" ([connection-pooling](https://neon.com/docs/connect/connection-pooling)); o
  pooler usa PgBouncer em modo de transação, sem `SET` de sessão nem travas consultivas de
  sessão.
- **Alternativas**: `migrate` no `CMD` antes do gunicorn, como no exemplo da página de deploys do
  Render (descartada: é o que o ADR 0007 e a M-005 querem tirar; com falha, o serviço nem sobe e
  ainda gasta o tempo de start); conferir a collation com SQL próprio
  (`SELECT ... FROM pg_collation`), descartada pela constituição P3 (só ORM).

## R4. Collation `pt-BR-x-icu` no Neon (M-010)

- **O que a documentação confirma**:
  - o Neon suporta o provedor `icu` e "provides a full series of predefined icu locales"
    ([compatibility](https://neon.com/docs/reference/compatibility)); a collation padrão do banco
    é `C.UTF-8`, o que não importa aqui, porque a lista usa `Collate` explícito;
  - o PostgreSQL do Neon é compilado com `--with-icu` (configure do estágio `pg-build` em
    [compute-node.Dockerfile](https://github.com/neondatabase/neon/blob/main/compute/compute-node.Dockerfile));
  - com ICU, o `initdb` cria as collations `-x-icu` de todos os locais que a ICU informa
    ([PostgreSQL 17, 23.2.2.2](https://www.postgresql.org/docs/17/collation.html)).
- **O que não confirma**: nenhuma página oficial cita `pt-BR-x-icu` pelo nome. O PostgreSQL diz
  que a lista depende do que a ICU devolve no `initdb`.
- **Decisão**: conferir em dois momentos, sem supor:
  1. ao criar o banco (passo do [quickstart.md](quickstart.md), feito pela pessoa responsável no
     editor SQL do Neon): `SELECT collname FROM pg_collation WHERE collname = 'pt-BR-x-icu';`
     precisa devolver 1 linha. Esse SQL roda fora da aplicação, no console do Neon; a regra de
     "só ORM" vale para o código;
  2. a cada deploy, pelo `conferir_banco` (R3).
- **Se não existir**: plano B, a decidir com a pessoa responsável antes de implementar, é uma
  migration com `CreateCollation("pt-BR-x-icu", provider="icu", locale="pt-BR")` de
  `django.contrib.postgres.operations` ([PostgreSQL 17, 23.2.2.3](https://www.postgresql.org/docs/17/collation.html)).
  Não entra no plano porque, se a collation existe (o esperado), seria código sem uso (P8).
- **Versão do PostgreSQL**: o Neon oferece 14 a 19, com **18 como padrão** para projetos novos
  ([postgres-version-policy](https://neon.com/docs/postgresql/postgres-version-policy)). O projeto
  do Neon precisa ser criado escolhendo **17** (ADR 0009, FR-001); o quickstart confere com o
  `SHOW server_version;` no editor SQL.

## R5. Conexão com o banco: `DATABASE_URL` com leitor próprio e TLS obrigatório (ADR)

- **Decisão**: as settings passam a aceitar `DATABASE_URL`. Se definida, ela prevalece; se não,
  valem as `POSTGRES_*` de hoje. Produção (`production.py`) **exige** `DATABASE_URL` com `sslmode`
  igual a `require`, `verify-ca` ou `verify-full`; sem `sslmode` ou com valor mais fraco, a
  inicialização falha com o nome da variável, sem repetir o valor.
- **Leitor próprio** em `config/env.py` (`env_database_url`), como o resto da configuração
  (ADR 0002), com `urllib.parse`: esquema `postgres` ou `postgresql`; usuário e senha decodificados
  (`unquote`); host, porta (padrão 5432) e nome do banco; dos parâmetros da URL só `sslmode` e
  `channel_binding` vão para `OPTIONS`. `connect_timeout` continua fixo em 3 s (ADR 0006) e não pode
  ser trocado pela URL. Mensagens de erro nunca repetem a URL (ela tem a senha).
- **Por que URL**: o Neon entrega a conexão pronta como URL, com
  `sslmode=require&channel_binding=require`; a mesma string vai para o Render e para o segredo do
  GitHub (FR-019: uma credencial do banco, não cinco). As `POSTGRES_*` continuam para o compose,
  para a CI de testes e para quem roda local: nada muda nesses ambientes.
- **TLS**: o Neon "rejects connections that do not use SSL/TLS" e recomenda `verify-full`
  ([connect-securely](https://neon.com/docs/connect/connect-securely)). `channel_binding=require`
  exige libpq 13 ou mais nova; o `psycopg[binary]` 3.3 traz a própria libpq, mais nova. A exigência
  de `sslmode` nas settings cobre o FR-004 do nosso lado, além da recusa do próprio Neon.
  `verify-full` com `sslrootcert=system` exige libpq 16 e o repositório de certificados da imagem;
  o quickstart testa `verify-full` no primeiro deploy e o README registra o valor usado.
- **Conexão direta, sem pooler, também para a aplicação**: com 1 instância, 2 workers e
  `CONN_MAX_AGE = 0`, a API abre no máximo 2 conexões ao mesmo tempo, contra 112 conexões da menor
  compute do Neon (0,25 CU, [connection-pooling](https://neon.com/docs/connect/connection-pooling)).
  O pooler (PgBouncer em modo de transação) exigiria `DISABLE_SERVER_SIDE_CURSORS`
  ([Django](https://docs.djangoproject.com/en/5.2/ref/databases/#postgresql-notes),
  [Neon django](https://neon.com/docs/guides/django)) e uma segunda string para o migrate. A
  recomendação do Neon de `CONN_MAX_AGE=300` com `CONN_HEALTH_CHECKS` não é adotada: o ADR 0006
  usa `CONN_MAX_AGE = 0` para o health medir uma conexão nova a cada chamada.
- **Alternativas**: `dj-database-url` (descartada: dependência nova para ~25 linhas, P8); manter
  só `POSTGRES_*` e copiar as partes da URL do Neon em 5 variáveis no Render e 5 segredos no GitHub
  (descartada: mais chance de erro de cópia, e o `sslmode` ainda precisaria de uma sexta); pooler do
  Neon (descartada acima, vira melhoria se houver mais instâncias).

## R6. Limites de requisição com cache em banco e `THROTTLE_NUM_PROXIES` medido (M-007) (ADR)

- **Decisão**: `production.py` troca o `LocMemCache` por
  `django.core.cache.backends.db.DatabaseCache` com `LOCATION = "cache_limites"`,
  `MAX_ENTRIES = 10000` e `CULL_FREQUENCY = 3`. A tabela é criada pelo `createcachetable` do job de
  deploy (R3). Desenvolvimento e testes não mudam (`LocMemCache` e `DummyCache`, E-008).
- **O que a documentação diz**:
  - "Before using the database cache, you must create the cache table with this command: python
    manage.py createcachetable"; "Like migrate, createcachetable won't touch an existing table. It
    will only create missing tables" ([cache em banco](https://docs.djangoproject.com/en/5.2/topics/cache/#database-caching)).
    O `migrate` não cria essa tabela; por isso o passo explícito, que pode rodar em todo deploy;
  - o cache em banco não apaga entradas vencidas sozinho: apaga ao gravar, e quando passa de
    `MAX_ENTRIES` (padrão **300**) descarta 1/`CULL_FREQUENCY` das entradas. Com 300, mais de 300
    IPs e contas numa janela já apagariam contagens em andamento; 10 000 dá folga para um desafio
    técnico, com custo de uma contagem (`COUNT`) da tabela a cada gravação;
  - **"The built-in throttle implementations are open to race conditions, so under high
    concurrency they may allow a few extra requests through"** e usam "non-atomic operations"
    ([DRF throttling](https://www.django-rest-framework.org/api-guide/throttling/)). O DRF lê a
    lista de horários, acrescenta e grava; dois pedidos simultâneos do mesmo IP podem ler a mesma
    lista.
- **Impacto no FR-007** (texto ajustado na spec com a aprovação da pessoa responsável; ver
  "Decisões do clarify" no [plan.md](plan.md)): o cache em banco
  resolve o que a M-007 aponta (limite multiplicado por processos e instâncias e zerado a cada
  deploy), mas **não** torna a contagem exata sob pedidos simultâneos do mesmo cliente. Pedidos
  em sequência são contados exatamente. Contagem atômica exigiria um limitador próprio com
  `UPDATE ... SET n = n + 1` pelo ORM (`F()`) numa tabela própria, código e testes a mais; fica
  como melhoria.
- **`THROTTLE_NUM_PROXIES`**: o DRF pega "the last IP address in the X-Forwarded-For header, once
  any application proxy IP addresses have first been excluded" (contando da direita). A
  documentação do Render diz só que o balanceador "terminates SSL ... then forwards those requests
  to your web service over HTTP" ([web-services](https://render.com/docs/web-services)) e que usa a
  proteção contra DDoS da Cloudflare ([ddos-protection](https://render.com/docs/ddos-protection));
  **não diz quantos saltos acrescentam endereço ao `X-Forwarded-For`**. Relatos da comunidade
  ([feedback do Render](https://feedback.render.com/features/p/send-the-correct-xforwardedfor),
  [fórum](https://community.render.com/t/accessing-client-ips-in-a-node-express-app/36282)) dizem
  que o Render acrescenta sem apagar o valor enviado pelo cliente, o que torna essencial contar da
  direita, mas não são documentação oficial.
- **Medição** (quickstart, sem registrar IP em log): começar com `THROTTLE_NUM_PROXIES=1` e
  1. mandar 6 pedidos de token seguidos, cada um com um `X-Forwarded-For` forjado diferente: o 6º
     precisa responder 429 (o valor forjado não troca o IP contado);
  2. logo depois, de outra rede (ex.: celular), 1 pedido de token: precisa responder 401, não 429
     (clientes diferentes não são contados como o mesmo proxy).
  Se (1) falhar, o número está alto demais; se (2) falhar, baixo demais. O valor que passa nos dois
  vai para o README e para o ADR. A taxa de token de produção é `5/min`, então o teste leva menos de
  1 min.
- **Alternativas**: Redis gerenciado (descartada no clarify: serviço novo); ler
  `CF-Connecting-IP`/`True-Client-IP` com um `get_ident` próprio (descartada: nenhum dos dois é
  citado pela documentação do Render, e trocar a identificação do DRF é código próprio de
  segurança); `NUM_PROXIES` sem medir (descartada: 0 contaria todos como o IP do balanceador, e um
  valor alto deixaria o cliente forjar o IP).

## R7. Health no Render: exceção do HTTPS mantida e 503 medido (M-008, ADR 0006) (ADR)

- **Como o Render confere a saúde**: com o caminho configurado, faz `GET` no caminho; conta como
  saudável **qualquer 2xx ou 3xx** respondido em até 5 s; põe a versão nova no ar só quando a
  instância nova passa; com o serviço no ar, tira a instância do tráfego depois de 15 s seguidos de
  falha e a reinicia depois de 60 s ([health-checks](https://render.com/docs/health-checks)). O
  cabeçalho `Host` é o domínio `onrender.com` (ou o domínio próprio). A documentação **não** diz
  se a verificação passa pelo balanceador nem se manda `X-Forwarded-Proto`. O balanceador entrega
  as requisições ao contêiner "over HTTP" ([web-services](https://render.com/docs/web-services)) e
  redireciona HTTP público para HTTPS na borda ([tls](https://render.com/docs/tls)).
- **Decisão (M-008)**: **manter** `SECURE_REDIRECT_EXEMPT` do health. Motivo, que a pesquisa
  revelou: se a verificação chegar sem `X-Forwarded-Proto: https`, o health sem a exceção
  responderia **301**, que o Render conta como saudável. Uma versão nova com o banco fora do ar
  entraria no tráfego, contra o FR-011. Com a exceção, a verificação sempre recebe o 200 ou o 503
  verdadeiros. A exceção não expõe HTTP puro ao público, porque a borda do Render já redireciona
  HTTP para HTTPS antes de chegar ao contêiner. A M-008 fecha como "decidido manter", com ADR.
- **Caminho do health no Render**: `/api/v1/health/`, com barra final (`APPEND_SLASH = False`, sem
  barra daria 404).
- **`ALLOWED_HOSTS`**: precisa conter o domínio `onrender.com` do serviço, que é também o `Host`
  da verificação; senão a verificação receberia 400.
- **503 com o banco indisponível (FR-009, SC-004)**: o caminho que a spec 001 limitou a 4 s é
  `connect_timeout` de 3 s mais a resolução de nomes (E-003). Medição em produção sem derrubar o
  serviço (uma versão sem banco nunca passaria na verificação, R2): trocar a senha do papel no
  Neon. As conexões novas falham na autenticação (`CONN_MAX_AGE = 0`, cada chamada abre uma) e o
  health responde 503. Medir 5 chamadas com `curl -w '%{time_total}'` **nos primeiros 15 s**,
  antes de o Render tirar a instância do tráfego. Depois, atualizar `DATABASE_URL` no Render e no
  GitHub, o que ensaia também a troca de segredo vazado (edge case da spec).
  - **Limite da medição**: ela mede o 503 com o Neon recusando a conexão, não o banco que não
    responde. Nesse outro caso, o tempo é limitado pelo `connect_timeout` de 3 s **por endereço**
    (risco já aceito no ADR 0006): se o nome do Neon resolver para mais de um IP, o pior caso
    multiplica. O quickstart registra quantos endereços o nome resolve (`nslookup`) e, se for mais
    de um, o ADR 0006 ganha a nota com o pior caso calculado.
  - **Efeito da verificação do Render**: com o banco fora do ar por mais de 15 s, o Render tira a
    instância do tráfego e quem chama recebe a página de erro do Render, não o 503 da API. É
    comportamento da plataforma; vai para o README.
- **Banco suspenso (Neon)**: a compute gratuita suspende depois de **5 min** sem uso, sem como
  desligar no plano gratuito, e "reactivates automatically within a few hundred milliseconds"
  ([scale-to-zero](https://neon.com/docs/introduction/scale-to-zero),
  [plans](https://neon.com/docs/introduction/plans)). Cabe nos 3 s do `connect_timeout`: o health
  não deve dar 503 só porque o banco acordava. O quickstart mede a primeira chamada depois de 6 min
  parado (banco suspenso) e depois de 16 min parado (serviço e banco suspensos, cerca de 1 min pelo
  Render).

## R8. `version` do health com o commit publicado (FR-010) (ADR, altera o ADR 0003)

- **Fatos**: o Render define `RENDER_GIT_COMMIT` ("The commit SHA for a service or deploy"),
  disponível no build e na execução ([environment-variables](https://render.com/docs/environment-variables)).
  O Render converte as **variáveis do serviço** em argumentos de build do Docker ("Render
  automatically translates those values to Docker build arguments",
  [docker](https://render.com/docs/docker)), mas não diz se as variáveis `RENDER_*` entram como
  argumento de build. Não se pode passar `--build-arg` ao Render ("you can't customize the
  command that Render uses to build your image").
- **Decisão**: a versão é lida na **execução**:
  `APP_VERSION` (definida no build da CI, como hoje) → senão `RENDER_GIT_COMMIT` → senão `dev`.
  O `Dockerfile` passa a ter `ARG APP_VERSION=` vazio por padrão (hoje `dev`), para a imagem do
  Render não fixar `dev` e deixar a variável do Render valer. O job de deploy confere o resultado
  (R2): o health precisa mostrar exatamente `github.sha`.
- **Alternativas**: `ARG RENDER_GIT_COMMIT` no `Dockerfile` (descartada: comportamento não
  documentado); `APP_VERSION` fixa nas variáveis do Render (descartada: teria de mudar a cada
  deploy, à mão).

## R9. Primeira conta da API sem shell da plataforma (FR-012)

- **Fato**: sem shell nem tarefa avulsa no plano gratuito (R1).
- **Decisão**: a pessoa responsável cria a conta **do próprio computador**, com o repositório
  clonado, apontando para o Neon só naquele terminal:
  1. `read -rs DATABASE_URL && export DATABASE_URL` (a URL é colada sem eco e não vai para o
     histórico do shell);
  2. `poetry run python manage.py createsuperuser` (interativo: a senha é digitada sem eco, via
     `getpass`, e não fica em arquivo, log nem histórico);
  3. `unset DATABASE_URL`.
  Funciona porque `DATABASE_URL` prevalece sobre as `POSTGRES_*` do `.env` (R5). O `manage.py`
  usa development, que não exige variáveis de produção; o que importa é a conexão.
- **Alternativas**: job manual na CI com a senha num segredo (descartada: a senha passaria a
  existir num segundo lugar, e o FR-012 pede que não fique em histórico de CI);
  `DJANGO_SUPERUSER_PASSWORD` no Render com um comando na subida (descartada: senha guardada na
  plataforma e código de subida a mais); plano pago com shell (fora do escopo).

## R10. Schema OpenAPI com drf-spectacular (P7, M-004, M-009, M-011, M-016) (ADR)

- **Decisão**: `drf-spectacular ~0.30.0` (lançada em 06/07/2026).
  - Depende de `uritemplate`, `PyYAML`, `jsonschema` e `inflection` (`requires_dist` da
    [0.30.0](https://pypi.org/pypi/drf-spectacular/0.30.0/json)); o `jsonschema`, por sua vez, traz
    outras (a lista exata sai do `poetry.lock` na instalação e vai para o PR). Todas transitivas.
  - Suporta Django 5.2 e Python 3.13. **A lista oficial de DRF vai até 3.17** (o projeto usa 3.18.3)
    e o changelog não cita 3.18 ([PyPI](https://pypi.org/project/drf-spectacular/),
    [changelog](https://drf-spectacular.readthedocs.io/en/latest/changelog.html)). Não é bloqueio
    (dependência `djangorestframework>=3.10.3`), mas é risco: a primeira tarefa de implementação
    gera o schema e roda `--validate --fail-on-warn` antes de qualquer outra coisa; se a 3.18 quebrar
    algo, para e pergunta.
  - Tem suporte próprio ao simplejwt: `JWTAuthentication` vira o esquema de segurança `jwtAuth`,
    tipo Bearer com formato JWT, e os serializers de obter e renovar token têm extensão
    ([contrib simplejwt](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/contrib/rest_framework_simplejwt.py)).
    Os nossos serializers herdam deles (`ObterTokenSerializer`, `RenovarTokenSerializer`); se a
    herança não for reconhecida, `@extend_schema` nas duas views resolve.
- **Rotas** (FR-020): `GET /api/v1/schema/` (`SpectacularJSONAPIView`, só JSON: a resposta é JSON,
  como pede a P4) e `GET /api/v1/docs/` (`SpectacularSwaggerView`, HTML). Sem Redoc.
- **Públicas sem mudar a regra global**: `SERVE_PERMISSIONS` padrão é `AllowAny`; definir
  `SERVE_AUTHENTICATION = []`, para um token inválido no cabeçalho não dar 401 na documentação,
  como no health. O limite anônimo (60/hora por IP) continua valendo nas duas rotas: cada abertura
  da página faz 2 pedidos (página e schema).
- **Envelope de erro em todas as operações** (FR-022): classe própria `AutoSchemaLacrei` em
  `apps/core/schema.py`, ligada por `DEFAULT_SCHEMA_CLASS`. Ela estende `get_operation` (chama a
  original e acrescenta as respostas que faltam) com regras tiradas da própria view:
  - `401` se a view tem autenticação e permissão que não é `AllowAny`;
  - `429` se a view tem classe de limite;
  - `400` (`validation_error`/`parse_error`) se o método tem corpo ou a view tem filtros;
  - `404` se o caminho tem parâmetro (`{id}`) ou a resposta é paginada (página inexistente);
  - `415` se o método tem corpo; `500` sempre.
  Todas apontam para um componente `ErroEnvelope` (serializer só de documentação, com `code` em
  enum e `details` livre). `@extend_schema` nas views acrescenta o que é de cada rota: o `409` com
  exemplos dos motivos (FR-025), o `400` de parâmetro repetido (FR-026), o `401` das rotas de token
  (FR-024). O `405` é documentado uma vez, na descrição geral do schema, porque o OpenAPI descreve
  métodos que existem; um 405 por operação descreveria métodos que a operação não tem. Isso cumpre
  o "405 quando aplicável" do FR-022 sem listar métodos inexistentes.
  - **Por que uma `AutoSchema` própria**: a documentação não oferece configuração para respostas
    comuns a todas as operações (só `@extend_schema` por view e ganchos de pós-processamento). O
    gancho de pós-processamento (`POSTPROCESSING_HOOKS`) recebe o schema pronto, sem a view, e não
    saberia quais rotas exigem token. `get_operation` é público
    ([openapi.py](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/openapi.py)).
- **Health (FR-023)**: `@extend_schema` com `200` e `503` apontando para o mesmo `SaudeSerializer`
  (só documentação), sem envelope, e sem segurança.
- **Filtros e paginação (FR-026)**: `@extend_schema(parameters=[FiltrosProfissionaisSerializer])`
  e o mesmo para consultas: o drf-spectacular aceita serializer como lista de parâmetros de consulta
  (`get_override_parameters` devolve `OpenApiParameter` ou serializer). A paginação de
  `PageNumberPagination` já é descrita pelo próprio DRF (`page`, `page_size`, `count`, `next`,
  `previous`, `results`).
- **Português e nomes (FR-027)**: `TITLE`, `DESCRIPTION` e descrições das operações em pt-BR;
  `COMPONENT_SPLIT_REQUEST = True` (recomendado pela documentação para pedido e resposta exatos);
  `ENUM_NAME_OVERRIDES` para profissão, UF e situação, se o gerador avisar colisão de nomes.
  Exemplos com dados fictícios (nomes inventados, `exemplo.org`), nunca token válido.
- **CI (FR-015)**: passo novo no job `lint`:
  `manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json`.
  `--fail-on-warn` "Exit with a non-zero status if any warnings or errors are emitted during schema
  generation. Intended for CI/CD"; `--validate` valida com `jsonschema` contra o schema oficial do
  OpenAPI 3.0 ([spectacular.py](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/management/commands/spectacular.py)).
  O arquivo é gerado e descartado (não é versionado: o código é a fonte). Além disso,
  `ENABLE_DJANGO_DEPLOY_CHECK` (padrão `True`) gera o schema dentro do `check --deploy`: um aviso
  já reprova a checagem de produção existente.
- **Teste de cobertura do schema (FR-028)**: `apps/core/tests/test_schema.py` gera o schema em
  memória (`SchemaGenerator`) e confere:
  1. cada rota de `config/urls.py` sob `api/v1/` (lida do resolvedor de URLs, exceto `schema/` e
     `docs/`) aparece no schema com os mesmos métodos que a view aceita;
  2. toda operação com segurança declara `401`; toda operação declara `500`; nenhuma resposta de
     erro, exceto o 503 do health, foge do `ErroEnvelope`;
  3. as rotas de token não têm segurança e declaram `401` e `429`;
  4. o health tem `200` e `503` com o corpo de saúde;
  5. os códigos `code` do enum de `ErroEnvelope` são exatamente as chaves de `MENSAGENS` de
     `apps/core/exceptions.py` (um código novo sem documentação reprova).
  Uma rota nova sem documentação reprova o item 1 e a CI falha (SC-001).
- **Alternativas**: schema nativo do DRF (`rest_framework.schemas`), descartada: a
  [documentação do DRF](https://www.django-rest-framework.org/api-guide/schemas/) diz que ele "is
  **deprecated** in favor of 3rd party packages" e recomenda o drf-spectacular como substituto;
  `drf-yasg` (descartada pelo mesmo motivo: não é o substituto recomendado pelo DRF, e o
  drf-spectacular já tem o simplejwt e a validação na CI); schema escrito à mão
  (descartada: a P7 exige schema gerado do código).

## R11. Arquivos da Swagger UI: CDN com versão fixa (ADR)

- **Fatos**: por padrão, o drf-spectacular carrega a Swagger UI do jsDelivr **sem versão fixa**
  (`swagger-ui-dist@latest`). A alternativa oficial é o pacote `drf-spectacular-sidecar`
  (2026.10.1, Swagger UI 5.33.1), que serve os arquivos como estáticos do Django
  ([settings](https://drf-spectacular.readthedocs.io/en/latest/settings.html),
  [sidecar](https://pypi.org/project/drf-spectacular-sidecar/)). A página padrão usa script em
  linha; o FAQ diz que, com política de conteúdo (CSP), a página fica em branco sem liberar o CDN e
  o script em linha ([faq](https://drf-spectacular.readthedocs.io/en/latest/faq.html)).
- **Página HTML e a P4**: a resposta 200 da página é HTML, e os erros saem no envelope JSON. A
  pessoa responsável confirmou em 2026-12-10 que a P4 vale para as respostas de recurso e de erro
  da API, não para a página que a documenta (sem emenda; vai para o ADR).
- **Decisão**: CDN com **versão fixa**:
  `SWAGGER_UI_DIST = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.33.1"` (e o favicon da mesma
  versão). Sem `persistAuthorization`: o token colado na página não fica no `localStorage` do
  navegador.
- **Por que não o sidecar**: o projeto não serve arquivos estáticos (não há `staticfiles` nem
  `collectstatic`; o gunicorn não serve estáticos). O sidecar exigiria
  `django.contrib.staticfiles`, `collectstatic` no `Dockerfile` e um servidor de estáticos
  (`whitenoise`), ou seja, **duas dependências novas e mudança na imagem**, só para a página de
  documentação.
- **Efeito no HSTS, no HTTPS e no CORS (FR-029)**: nenhum. O jsDelivr é HTTPS, então não há
  conteúdo misto; o HSTS vale para o nosso domínio, não para o CDN; a página chama a API na mesma
  origem, então o CORS não entra (a lista vazia de produção continua vazia). A API não envia CSP
  hoje; nada a liberar. `X-Frame-Options: DENY` não atrapalha (a página não usa moldura).
- **Do que se abre mão**: a página executa um script de terceiro na nossa origem. Se o jsDelivr ou
  o pacote fossem comprometidos, o script poderia ler o token colado na página. A versão fixa evita
  receber uma versão nova sem revisão, mas não protege contra a troca do mesmo arquivo. Vira
  melhoria (sidecar com estáticos servidos pela própria API).
- **Configuração necessária** (descoberta lendo o código): a `SpectacularSwaggerView` renderiza o
  template `drf_spectacular/swagger_ui.html` com `TemplateHTMLRenderer`
  ([views.py](https://github.com/tfranzel/drf-spectacular/blob/master/drf_spectacular/views.py)).
  As settings atuais **não têm `TEMPLATES`**; é preciso acrescentar o motor de templates do Django
  com `APP_DIRS = True` e `"drf_spectacular"` em `INSTALLED_APPS`.
- **Alternativas**: sidecar + whitenoise (descartada acima); Redoc (descartada: só leitura, não
  executa chamadas, contra a US2 cenário 7).

## R12. Rollback (FR-030, FR-031)

- **Fatos**: rollback pelo painel do Render, na página Deploys, com "Rollback" num deploy anterior
  bem-sucedido; no plano gratuito, só para **os 2 deploys anteriores**; reaproveita o artefato do
  build (sem reconstruir); pelo painel, desliga o deploy automático, que aqui já está desligado
  ([rollbacks](https://render.com/docs/rollbacks), [free](https://render.com/docs/free)).
- **Banco**: restauração instantânea do Neon para um momento anterior, pela página Restore do
  console, pela CLI (`neon branches restore`) ou pela API; janela de **até 6 h** no plano gratuito,
  limitada a 1 GB de histórico de mudanças; a restauração **sobrescreve** os dados atuais da branch
  e cria uma branch de cópia `<nome>_old_<momento>`
  ([branch-restore](https://neon.com/docs/guides/branch-restore),
  [plans](https://neon.com/docs/introduction/plans)).
- **Decisão**: `docs/ROLLBACK.md` com quatro caminhos, em passos numerados:
  1. **só código** (caso comum): rollback pelo painel para o deploy anterior, conferido pelo
     `version` do health; se a versão boa for mais antiga que os 2 deploys anteriores, chamar o
     gancho com `ref=<sha bom>` (reconstrói, mais lento);
  2. **código com migration já aplicada**: pela regra do FR-006, a versão anterior funciona com o
     schema novo; voltar só o código e corrigir para a frente. Reverter a migration
     (`migrate <app> <anterior>`, do computador da pessoa responsável, como na R9) só se a migration
     destruir ou corromper dados, depois da restauração;
  3. **dados corrompidos**: restauração do Neon para antes do deploy, dentro das 6 h, sabendo que o
     que entrou depois se perde (a branch `_old_` guarda a cópia);
  4. **impedir a volta do defeito**: `git revert` do merge com defeito num PR novo; o próximo merge
     só publica o que passou na CI. Registrar como E-NNN.
  O ensaio (FR-031) é feito com um commit de ensaio sem migration (ex.: só documentação), e o tempo
  medido vai para o documento.
- **Alternativas**: imagens versionadas num registro para voltar sem build (descartada no
  clarify); backup diário próprio com `pg_dump` (descartada: a restauração do Neon cobre 6 h, e um
  backup próprio guardaria dados pessoais em mais um lugar).

## R13. O que não muda (FR-034) e o que fica fora

- Nenhuma rota, regra, mensagem ou formato muda: o drf-spectacular só lê as views e os
  `@extend_schema` não alteram o comportamento. Os 437 testes existentes rodam sem mudança.
- `config/settings/test.py` continua com `DummyCache`; o teste do cache em banco usa
  `override_settings` e cria a tabela no próprio teste.
- Fora: domínio próprio, homologação, monitoramento além do health e dos logs do painel, M-001,
  M-003 (salvo se a medição da R7 mostrar necessidade), M-012, M-014, M-015.
