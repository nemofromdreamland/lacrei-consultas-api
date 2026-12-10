# Contrato: CI, deploy e ambiente de produção

Fonte das decisões: [research.md](../research.md) R1 a R3, R6 a R9 e R12. Substitui, para a parte
de deploy, o contrato de CI das specs 001 e 002 ([001](../../001-fundacao/contracts/ci.md),
[002](../../002-seguranca-auth-logs/contracts/ci.md)), que continua valendo para os jobs
existentes.

## Jobs do `.github/workflows/ci.yml`

| Job | Quando roda | Depende de | O que faz | Novo nesta spec |
| --- | --- | --- | --- | --- |
| `lint` | todo push e pull request | — | Ruff (lint e formatação), `check --deploy --fail-level WARNING` com settings de produção | passo `spectacular --validate --fail-on-warn`; a checagem de produção usa `DATABASE_URL` fictícia em vez das `POSTGRES_*` |
| `test` | todo push e pull request | — | testes com PostgreSQL 17 e cobertura mínima de 70% | nada (os testes novos entram sozinhos) |
| `build` | todo push e pull request | — | `docker build --build-arg APP_VERSION=<sha>` sem publicar | nada |
| `deploy` | **só** `push` em `refs/heads/main` | `lint`, `test`, `build` | migrations, tabela de cache, conferência do banco, gancho do Render, conferência de fumaça | job novo |

Regras:

- **Concorrência**: o grupo do workflow cancela execuções antigas **só fora da `main`**
  (`cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}`). O job `deploy` tem grupo próprio
  `deploy-producao` com `cancel-in-progress: false`: dois merges seguidos publicam um depois do
  outro, sem interromper migrations.
- **Condição**: `if: github.event_name == 'push' && github.ref == 'refs/heads/main'`. Pull
  request, push em outra branch ou qualquer job dependente vermelho: o `deploy` não roda (FR-016).
- **Permissões**: `contents: read` (herdada do workflow); nenhuma outra.
- **Ambiente do GitHub `producao`**: o job declara `environment: producao`. Os segredos ficam
  nesse ambiente, com a regra de branch de deploy "só `main`"; nenhum outro job os enxerga
  (FR-019).

### Segredos do ambiente `producao`

| Segredo | Conteúdo | Quem cria |
| --- | --- | --- |
| `RENDER_DEPLOY_HOOK_URL` | URL do gancho de deploy do serviço (Settings → Deploy Hook no Render), com o parâmetro `key` | pessoa responsável |
| `DATABASE_URL` | conexão **direta** do Neon (sem `-pooler`), com `sslmode=require` (ou mais forte) | pessoa responsável |

Uma variável (não secreta) do ambiente: `PRODUCAO_URL` = `https://<serviço>.onrender.com`.

### Passos do job `deploy`, em ordem

1. Checkout do commit, Python 3.13, Poetry, `poetry install --only main --no-interaction`.
2. Chave descartável `DJANGO_SECRET_KEY` mascarada (como no `lint`). As settings de produção
   exigem a chave para carregar, mas migrate e conferência não assinam nada.
3. Com `DJANGO_SETTINGS_MODULE=config.settings.production`, `APP_ENV=production`,
   `DJANGO_ALLOWED_HOSTS=<host de PRODUCAO_URL>` e `DATABASE_URL` do segredo:
   1. `poetry run python manage.py migrate --noinput`
   2. `poetry run python manage.py createcachetable`
   3. `poetry run python manage.py conferir_banco` (collation `pt-BR-x-icu`, R3)

   Sempre com `poetry run`: o Poetry instala as dependências num ambiente virtual próprio, e o
   `python` do executor não tem Django.
   Qualquer erro encerra o job **sem chamar o gancho**.
4. Gancho: `curl -fsS -X POST "${RENDER_DEPLOY_HOOK_URL}&ref=${GITHUB_SHA}"`.
   - 200: deploy criado; 202: outro deploy em andamento, que este vai suceder (segue para o
     passo 5);
   - qualquer outro código: job vermelho. A URL nunca é impressa (segredo mascarado pelo GitHub e
     `curl` sem `-v`).
5. Conferência de fumaça: a cada 15 s, `GET ${PRODUCAO_URL}/api/v1/health/`; passa quando a
   resposta é 200 com `version == GITHUB_SHA` e `environment == production`. Limite de **12 min**
   (720 s); estourou, job vermelho com a última resposta do health (que não tem segredo).

## Serviço no Render (configurado pela pessoa responsável, no painel)

| Campo | Valor |
| --- | --- |
| Tipo | Web Service, linguagem **Docker**, plano **Free**, 1 instância |
| Repositório e branch | este repositório, `main` |
| Dockerfile | `./Dockerfile` (raiz); sem "Docker Command" (usa o `CMD` da imagem) |
| Auto-Deploy | **Off** |
| Health Check Path | `/api/v1/health/` |
| Região | a mesma região do Neon (ver quickstart) |

Variáveis de ambiente do serviço: ver [configuracao.md](configuracao.md#produção-render).

## Banco no Neon (criado pela pessoa responsável)

| Item | Valor |
| --- | --- |
| Plano | Free (1 projeto) |
| Versão | **PostgreSQL 17** (escolher na criação: o padrão do Neon é 18) |
| Conexão | direta (sem `-pooler`), para a API e para o job de deploy |
| TLS | obrigatório (o Neon recusa sem TLS; as settings de produção exigem `sslmode`) |
| Conferências na criação | `SHOW server_version;` começa com 17; `SELECT collname FROM pg_collation WHERE collname = 'pt-BR-x-icu';` devolve 1 linha |

## Comportamentos garantidos

| Situação | Resultado |
| --- | --- |
| Merge na `main` com CI verde | migrations aplicadas uma vez, depois o deploy do mesmo commit; health mostra o `sha` em até 12 min depois do gancho |
| Migration falha ou collation ausente | gancho não é chamado; produção continua na versão anterior; job vermelho |
| Build no Render falha, ou a versão nova não responde 2xx/3xx no health em 15 min | o Render mantém a anterior; a conferência de fumaça estoura o limite; job vermelho |
| Pull request ou push em outra branch | só `lint`, `test` e `build`; nada é publicado |
| Imagem em produção sobe | `wait_for_db` e gunicorn; **nenhum** `migrate` |
| `docker compose up` local | `wait_for_db`, `migrate` (porque o compose define `RUN_MIGRATIONS_ON_START=true`) e gunicorn, como hoje |

## Primeira conta da API (FR-012)

Do computador da pessoa responsável, nunca pela CI nem pela plataforma (R9):

```bash
read -rs DATABASE_URL && export DATABASE_URL   # cola a conexão direta do Neon; não ecoa, não vai para o histórico
poetry run python manage.py createsuperuser    # senha digitada sem eco
unset DATABASE_URL
```
