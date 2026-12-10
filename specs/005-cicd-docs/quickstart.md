# Quickstart: validação da spec 005

Roteiro para provar, de ponta a ponta, que a API está documentada, publicada e com rollback
ensaiado. A parte A roda só no computador; as partes B e C mexem em contas externas (Render, Neon,
GitHub) e **cada passo externo é feito ou autorizado pela pessoa responsável**. Os agentes nunca
criam serviço, banco ou segredo sem confirmação.

Pré-requisitos: os do [quickstart da 004](../004-consultas/quickstart.md) (Docker, Poetry,
`.env` copiado do `.env.example`); no Windows, corpo JSON com acento vai por arquivo UTF-8 com
`--data-binary @arquivo.json` (E-013). Contratos: [deploy](contracts/deploy.md),
[configuração](contracts/configuracao.md), [OpenAPI](contracts/openapi.md).

## A. Local

1. **Testes e lint**: `docker compose up -d db`,
   `poetry run coverage run manage.py test && poetry run coverage report`, `poetry run ruff check .`,
   `poetry run ruff format --check .`. Esperado: todos verdes; os 437 testes anteriores entre eles;
   cobertura ≥ 70%.
2. **Schema sem aviso**:
   `poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json`.
   Esperado: código de saída 0. Apague o `schema.json` depois (não é versionado).
3. **Checagem de produção** (comando completo em [configuracao.md](contracts/configuracao.md) e no
   da 002, agora com `DATABASE_URL=postgres://checagem:checagem@checagem/checagem?sslmode=require`
   no lugar das `POSTGRES_*`). Esperado: sem alertas.
4. **Documentação local**: `docker compose up --build`, depois:
   - `curl -i http://localhost:8000/api/v1/schema/` → 200, `Content-Type` OpenAPI JSON;
   - abrir `http://localhost:8000/api/v1/docs/` no navegador → página carrega sem token e lista
     health, token, profissionais e consultas;
   - na página: `POST /api/v1/auth/token/` com uma conta local, copiar o `access`, "Authorize",
     executar `GET /api/v1/consultas/` → 200 (US2, cenário 7);
   - `curl -i -X POST http://localhost:8000/api/v1/docs/` → 405 no envelope.
5. **Compose ainda migra; imagem sozinha não**:
   - `docker compose logs web` mostra o `migrate` na subida;
   - `docker build -t lacrei:local . && docker run --rm --env-file .env -e POSTGRES_HOST=host.docker.internal -e DJANGO_SETTINGS_MODULE=config.settings.development lacrei:local`
     → o log mostra `wait_for_db` e o gunicorn, **sem** `migrate`.
6. **`DATABASE_URL` prevalece**: com o compose no ar,
   `DATABASE_URL=postgres://lacrei:senha-local-de-exemplo@localhost:5432/lacrei_consultas poetry run python manage.py check`
   → sem erro; com `DATABASE_URL=mysql://x@y/z` → `DATABASE_URL inválida...` sem repetir o valor.

## B. Preparação da produção (pessoa responsável)

7. **Neon**: criar o projeto no plano Free com **PostgreSQL 17** (o padrão é 18). No editor SQL:
   - `SHOW server_version;` → começa com `17`;
   - `SELECT collname FROM pg_collation WHERE collname = 'pt-BR-x-icu';` → **1 linha**. Se vier
     vazio, **pare**: o plano B da [research.md](research.md) R4 precisa de decisão antes de seguir.
   - Copiar a conexão **direta** (sem `-pooler`). Anotar a região.
8. **Render**: criar o Web Service conforme [deploy.md](contracts/deploy.md) (Docker, Free,
   Auto-Deploy Off, Health Check Path `/api/v1/health/`, região próxima à do Neon) e as variáveis
   de [configuracao.md](contracts/configuracao.md#produção-render), com `THROTTLE_NUM_PROXIES=1`.
   Copiar a URL do gancho de deploy.
9. **GitHub**: criar o ambiente `producao` com regra de branch "só `main`", os segredos
   `RENDER_DEPLOY_HOOK_URL` e `DATABASE_URL` e a variável `PRODUCAO_URL`.
10. **Primeiro deploy**: merge do PR da spec na `main` (ou, antes disso, o primeiro deploy pelo
    painel do Render, se a pessoa responsável preferir validar antes do merge; nesse caso, rodar
    `migrate`, `createcachetable` e `conferir_banco` do próprio computador, como na R9).
    Esperado: job `deploy` verde.
11. **Primeira conta**: o procedimento de [deploy.md](contracts/deploy.md#primeira-conta-da-api-fr-012).

## C. Validação em produção

`API=https://<serviço>.onrender.com`

12. **Health e versão** (US1-1, FR-010): `curl -s $API/api/v1/health/` → 200,
    `database: "ok"`, `environment: "production"`, `version` = SHA do merge.
13. **HTTPS** (US1-2): `curl -sI http://<serviço>.onrender.com/api/v1/consultas/` → redirecionado
    para `https://` (pela borda do Render). `curl -sI $API/api/v1/consultas/` → 401 (e não 301:
    prova que o Render manda `X-Forwarded-Proto: https`; se vier 301 em laço, **pare**:
    `SECURE_PROXY_SSL_HEADER` não serve nesta plataforma).
14. **Tempo de deploy** (SC-002): do horário do merge ao passo 12 com o novo SHA ≤ 15 min.
    Registrar no README.
15. **Quickstart da 004 contra produção** (SC-006): passos 1 a 13 com `API` apontando para
    produção → mesmos status e envelopes. Inclui `GET $API/api/v1/profissionais/?ordering=nome_social`
    → 200 (M-010, US1-4).
16. **`THROTTLE_NUM_PROXIES`** (M-007, R6), sem log de IP:
    - 6 pedidos `POST $API/api/v1/auth/token/` com senha errada, cada um com
      `-H "X-Forwarded-For: 203.0.113.<n>"` diferente → 5 respostas 401 e a 6ª **429**;
    - em menos de 1 min, de outra rede (ex.: celular roteando), 1 pedido igual → **401**, não 429.
    Passou nos dois: o valor fica. Falhou o primeiro: diminuir; falhou o segundo: aumentar (com
    redeploy pelo gancho a cada troca). Registrar o valor no README e no ADR.
17. **Contagem compartilhada** (M-007): fazer um deploy novo (gancho) entre o 3º e o 4º pedido de
    token errado → o 6º ainda dá 429 (a contagem sobreviveu ao deploy).
18. **Documentação em produção** (US2, FR-029): abrir `$API/api/v1/docs/`, obter token, autorizar
    e criar uma consulta pela página → 201. Nenhuma origem nova no CORS.
19. **Primeira chamada depois de parado** (edge case): sem tráfego por 6 min (banco suspenso) →
    `curl -w '%{time_total}'` no health → 200 (não 503); sem tráfego por 16 min (serviço e banco
    suspensos) → medir o tempo da primeira chamada. Registrar os dois no README.
20. **Health em 1 s** (SC-004): 10 chamadas seguidas com o serviço ativo → pelo menos 9 em até 1 s.
21. **503 com o banco recusando** (FR-009, R7): `nslookup <host do Neon>` (anotar quantos
    endereços); trocar a senha do papel no Neon; **nos 15 s seguintes**, 5 chamadas ao health com
    `-w '%{time_total}'` → 503 com corpo de saúde em até 4 s. Atualizar `DATABASE_URL` no Render e
    no GitHub e redeployar → 200. Registrar tempos e o número de endereços no ADR 0006 (nota) e no
    ADR da spec.
22. **Logs** (US1-5, FR-013): no painel do Render, as linhas da API em JSON, sem corpo, token,
    e-mail ou nome; um `request_id` de uma resposta de erro aparece na linha de log
    correspondente.
23. **Variável ausente** (edge case): remover `DJANGO_SECRET_KEY` no Render e redeployar → o deploy
    falha com a lista de variáveis ausentes no log; a versão anterior continua (health 200 com o SHA
    anterior). Restaurar a variável.
24. **Ensaio de rollback** (FR-031, SC-003): publicar um commit de ensaio (só documentação), depois
    seguir o `docs/ROLLBACK.md` → o health volta a mostrar o SHA anterior em ≤ 10 min. Registrar o
    tempo no documento.
25. **Segredos** (SC-007): buscar no repositório e no histórico da branch
    (`git log -p main..HEAD`) por `onrender.com/deploy`, `neon.tech`, `postgres://` com senha e
    `key=`; conferir os logs dos jobs `deploy` → nenhum valor secreto.

## Resultado esperado

Todos os passos com o resultado descrito; os tempos medidos (14, 19, 20, 21, 24) e o
`THROTTLE_NUM_PROXIES` (16) registrados no README, nos ADRs e no `docs/ROLLBACK.md`.
