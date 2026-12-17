# AGENTS.md — API de Consultas · Lacrei Saúde

API RESTful (Django 5.2 + DRF) para gerenciar profissionais de saúde e consultas, com JWT, PostgreSQL, Docker e CI no GitHub Actions. Desafio técnico da Lacrei Saúde: código é cuidado.

## Stack e versões
Definidas no `plan.md` da spec 001: Python 3.13 · Django 5.2 LTS · DRF 3.18 · psycopg 3 · gunicorn · PostgreSQL 17 (`postgres:17-alpine`) · imagem `python:3.13-slim` · Poetry 2.0 · Ruff (versão fixa) · coverage 7. A spec 002 (`plan.md`) acrescenta djangorestframework-simplejwt 5.5 (JWT) e django-cors-headers 4.9 (CORS). A spec 003 não acrescenta dependência (filtros e paginação nativos do DRF, sem django-filter) e ordena nomes com a collation ICU `pt-BR-x-icu` do PostgreSQL. A spec 004 também não acrescenta
dependência nem extensão do PostgreSQL: a sobreposição de consultas é garantida por trava
(`select_for_update`) na linha da pessoa profissional. A spec 005 (`plan.md`) acrescenta
drf-spectacular 0.30 (schema OpenAPI e Swagger UI de CDN com versão fixa), deploy no Render Free
(imagem do `Dockerfile`, gancho chamado pela CI) com PostgreSQL 17 no Neon Free, `DATABASE_URL`
lida por `config/env.py` e cache em banco (`createcachetable`) para os limites em produção. A spec
006 (`plan.md`) não acrescenta dependência: fala com a Asaas por `urllib` da biblioteca padrão,
só com o endereço do sandbox (fixo no código), com prazo de 10 s por pedido; o mock é o padrão em
todos os ambientes e fixo nos testes (`ASAAS_AMBIENTE`), e as variáveis novas (`ASAAS_AMBIENTE`,
`ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN`, `PAGAMENTOS_PERCENTUAL_PROFISSIONAL`) são opcionais; o
percentual é lido por `env_int_faixa` de `config/env.py`. A spec 007 não acrescenta dependência
nem muda código: só documentação (`README.md`, `docs/ARQUITETURA.md`, ADR 0040). A 008 (versão curta) também só muda documentação. No `.env`, um valor entre aspas simples
perde as aspas e fica literal, como no `docker compose` (chaves da Asaas começam com `$`:
`ASAAS_API_KEY='...'`). O `manage.py` lê o `.env` local e usa `config.settings.test` automaticamente no subcomando `test`.

## Fontes de verdade (nesta ordem)
1. `.specify/memory/constitution.md` — princípios inegociáveis.
2. `specs/NNN-*/spec.md`, `plan.md`, `tasks.md` da spec em andamento.
3. Este arquivo.
Se algo conflitar, pare e pergunte. Não resolva conflito por conta própria.

## Comandos
- Instalar dependências: `poetry install`
- Subir tudo com Docker: `cp .env.example .env && docker compose up --build`
- Só o banco (para rodar local): `docker compose up -d db`
- Migrations: `poetry run python manage.py makemigrations <app>` e `poetry run python manage.py migrate`. O `docker/entrypoint.sh` só migra na subida com `RUN_MIGRATIONS_ON_START=true` (o `docker-compose.yml` define; o Render não). Em produção, quem migra é o job `deploy` da CI, uma vez por deploy, antes do gancho do Render (ADR 0026).
- Conferir o banco (collation `pt-BR-x-icu` da lista por nome; o job `deploy` roda antes do gancho): `poetry run python manage.py conferir_banco`
- Servidor local: `poetry run python manage.py runserver`
- Testes + cobertura: `poetry run coverage run manage.py test && poetry run coverage report`
- Testes de uma app: `poetry run python manage.py test apps.consultas`
- Lint: `poetry run ruff check .` · Formatação: `poetry run ruff format .`
- Schema OpenAPI: `poetry run python manage.py spectacular --validate --fail-on-warn --file schema.yml`
- Checagem de produção: `poetry run python manage.py check --deploy --fail-level WARNING` com as variáveis de produção definidas no ambiente (comando completo no README, seção "Checagem de produção", e no job `lint` do `ci.yml`: desde a spec 005, produção exige `DATABASE_URL` com `sslmode` no lugar das `POSTGRES_*`, e uma URL fictícia basta, porque a checagem não conecta ao banco; o `.env` local tem `APP_ENV=development`, que as settings de produção recusam). Sem `--fail-level WARNING`, alertas não mudam o código de saída.
- Criar usuário da API: `docker compose exec web python manage.py createsuperuser` (local). Em produção, do computador da pessoa responsável, com a `DATABASE_URL` lida sem eco: README, seção "Primeira conta da API em produção".
- Logs: `docker compose logs -f web`

Antes de dizer que uma tarefa terminou, rode SEMPRE: ruff check, ruff format --check e os testes da app alterada.

## Estrutura
Estrutura-alvo: as pastas abaixo são criadas ao longo das specs (ver `docs/ROADMAP.md`); a ausência de uma delas antes da spec correspondente não é erro.

- `config/` — settings (`base`, `development`, `test`, `production`), urls, wsgi/asgi
- `apps/core/` — health, exceptions (envelope de erro, `ConflictError` para 409), paginação (`paginacao.py`), parâmetros das listas (`parametros.py`: repetido → 400, vazio ignorado), middleware (request id, access log), autenticação JWT (`autenticacao.py`: views e serializers de token), sanitizers, fields, logging (formatter JSON), constants, schema OpenAPI (`schema.py`: `AutoSchemaLacrei`, envelope de erro, corpo de saúde e serializers só de documentação), views (`views.py`: health e as views de documentação `SchemaView` e `DocumentacaoView`, com erros no envelope JSON), comandos `wait_for_db` e `conferir_banco` (`management/commands/`)
- `apps/profissionais/` — modelo, serializers, regras (`services.py`: unicidade e exclusão lógica, recusada com 409 se houver consulta agendada), viewset, filtros (`filtros.py`), testes
- `apps/consultas/` — modelo (`Consulta`, situação `agendada`/`cancelada`), regras (`services.py`: janela de horário, sobreposição, remarcação, cancelamento lógico e a consulta que impede a exclusão de profissional, chamada por `apps/profissionais/services.py`), serializer, viewset, filtros e busca por profissional (`filtros.py`), testes
- `apps/pagamentos/` — constantes (`constants.py`: faixa de valor, prazo de 10 s, endereço do sandbox, percentual e tamanho do token; sem import de Django, lido por `config/settings/base.py`), modelos (`ContaRecebimento`, `Cobranca`), gateway Asaas (`gateway/`: porta, mock sem estado e sandbox com `urllib`), regras (`services.py`: divisão, vencimento, uma cobrança ativa por consulta com trava na consulta, cancelamento, eventos do webhook), campo de CPF/CNPJ que nunca é guardado (`fields.py`), autenticação do webhook por token próprio (`autenticacao.py`), serializers (`serializers.py`: campo desconhecido → 400, UUID só como texto, corpo do webhook), viewsets e rotas (`views.py`, `urls.py`), filtros, testes; guia em `docs/ASAAS.md`; o 502 da Asaas é `GatewayError` em `apps/core/exceptions.py`
- `docker/`, `Dockerfile`, `docker-compose*.yml`, `.env.example`
- `.github/workflows/` — `ci.yml`: jobs `lint`, `test` e `build` em todo push e PR, e o job `deploy` só em push na `main` (spec 005, ADR 0026; não há `deploy.yml`)
- `docs/` — `adr/` (uma decisão por arquivo), `DECISOES_E_ERROS.md` (índice dos ADRs, erros e melhorias), `ROADMAP.md`, `ROLLBACK.md` (rollback de código, migration e banco; spec 005), `ASAAS.md`, `ARQUITETURA.md`
- `specs/` e `.specify/` — artefatos do Spec Kit

## Convenções
- Domínio em português (modelos, campos, rotas); código de infraestrutura pode ser em inglês. Mensagens para a pessoa usuária em português do Brasil, com linguagem neutra.
- Rotas sob `/api/v1/`, plural, com barra final. PK sempre UUID.
- Toda entrada passa por serializer; todo texto usa `SanitizedCharField`.
- Regras de negócio em `services.py` (funções puras quando possível), não nas views.
- Erros sempre no envelope `{"error": {"code", "message", "details", "request_id"}}`, via exceções de `apps/core/exceptions.py`.
- Testes em `apps/<app>/tests/test_*.py` com `APITestCase`; um teste por comportamento; nome descreve o comportamento (`test_cria_consulta_no_passado_retorna_400`). Datas relativas a `timezone.now()`.
- Logs via `logging.getLogger("api.<area>")`, sem dados pessoais.
- Commits: Conventional Commits com escopo (`feat(consultas): ...`). Um assunto por commit, lint e testes passando.
- Branch por spec: `NNN-nome`. PR para `main` com CI verde. Exceção única: os commits de configuração inicial do repositório (antes da spec 001) foram direto na `main`; a partir da spec 001, tudo entra por branch e PR.
- Toda decisão técnica vira um ADR em `docs/adr/NNNN-titulo.md` (modelo em `docs/adr/0000-modelo.md`), no mesmo PR, com a linha correspondente no índice de `docs/DECISOES_E_ERROS.md`. Erros, melhorias e dependências novas também vão para esse arquivo.
- Documentação em português do Brasil, para quem não acompanhou o projeto: números concretos, nada de "robusto" ou "escalável" sem explicação, e todo ADR com "Do que abrimos mão" preenchido.

## Coordenação entre agentes (revezamento)
- Um agente ativo por vez, na mesma pasta e na mesma branch. Quem estiver disponível começa a spec (Claude Code ou Codex); quando a sessão dele acaba, o outro continua do ponto exato em que parou. Nunca os dois escrevendo ao mesmo tempo.
- Informações de stack e contexto que o Spec Kit gera no plan ficam sempre neste `AGENTS.md`, que os dois agentes leem. Se o plan escrever no `CLAUDE.md`, mova o conteúdo para cá no mesmo commit.
- O estado do trabalho vive em arquivos, não na memória do agente: `tasks.md` (tarefas marcadas), commits e `specs/<spec>/handoff.md`.
- Commit pequeno ao fim de cada tarefa concluída, com lint e testes da app passando e a tarefa marcada em `tasks.md`. Uma sessão interrompida perde no máximo uma tarefa.
- Ao encerrar a sessão (limite chegando, fim do dia ou troca de agente): termine a tarefa atual ou desfaça o que está pela metade, atualize `specs/<spec>/handoff.md` com o modelo abaixo e faça o commit `chore(handoff): <spec> após tarefa <ID>`.
- Ao assumir, antes de escrever código: leia este arquivo, `docs/ROADMAP.md`, `spec.md`, `plan.md`, `tasks.md` e `handoff.md` da spec; rode `git status`, `git log --oneline -10` e os testes. Se houver mudanças não commitadas sem handoff: se os testes passam, termine a tarefa; se não, guarde com `git stash` e registre no handoff.
- Mudança em arquivo compartilhado (`pyproject.toml`, `poetry.lock`, `config/**`, `docker*`, `Dockerfile`, `.github/workflows/**`) sempre em commit separado e citada no handoff. Os arquivos compartilhados que o `plan.md` da spec atual prevê podem ser criados e editados sem pedir confirmação; dependência fora do `plan.md` e qualquer exclusão continuam exigindo confirmação.
- Trabalho em paralelo só fora do código: enquanto um agente implementa, o outro pode preparar a próxima spec, escrevendo apenas em `specs/<próxima spec>/`, num worktree separado (outra janela do VS Code).
- Ordem de merge = número da spec. Rebase na `main` antes de abrir PR.

### Modelo de `specs/<spec>/handoff.md`
- **Agente e data/hora:**
- **Branch e último commit:**
- **Concluído nesta sessão (IDs de tasks.md):**
- **Em andamento (o que ficou pela metade e onde):**
- **Próxima tarefa:**
- **Estado de testes e lint:**
- **Decisões tomadas que ainda não viraram ADR:**
- **Problemas abertos e armadilhas:**
- **Comandos para retomar:**

## Nunca faça
- SQL cru (`raw()`, `extra()`, `cursor()`, f-string em query).
- Desligar a autenticação global ou adicionar `AllowAny` fora de token, health, docs e webhook.
- `CORS_ALLOW_ALL_ORIGINS = True` ou `*` em origens.
- Versionar `.env`, chaves, tokens ou dumps de banco.
- Registrar em log senha, token, header Authorization, corpo de requisição ou dados pessoais.
- Editar migration que já está na `main` (crie uma nova).
- Editar `poetry.lock` à mão (use `poetry add` / `poetry remove`).
- Baixar `fail_under`, apagar ou pular testes, ou usar `# noqa` sem justificativa no comentário.
- Usar SQLite, inclusive em testes.
- Push direto ou force push na `main`.
- Rodar `docker compose down -v` sem pedir (apaga o banco).
- Alterar a constituição sem pedido explícito.
- Implementar algo fora da spec em andamento.
