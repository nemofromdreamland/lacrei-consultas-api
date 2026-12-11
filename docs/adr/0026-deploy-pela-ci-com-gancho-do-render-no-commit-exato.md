# ADR 0026 — Deploy pela CI com gancho do Render no commit exato, migrations e conferência do banco antes do gancho

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs (fecha M-005 e M-010)

## Contexto
A API passa a rodar no Render Free (imagem do `Dockerfile`) com PostgreSQL 17 no Neon Free. O
plano gratuito do Render não tem *pre-deploy command*, shell nem tarefa avulsa, e suspende o
serviço depois de 15 min sem tráfego. Até a 004, a imagem rodava `migrate` a cada subida (ADR
0007): várias instâncias migrariam ao mesmo tempo, e uma migration com falha derrubaria a subida
(M-005). A lista de profissionais ordena com a collation `pt-BR-x-icu` (ADR 0019), que nenhuma
página do Neon garante pelo nome (M-010). O clarify pediu deploy só depois da CI verde na `main`,
sem passo manual e com no máximo duas credenciais fora do código (FR-016 a FR-019).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Auto-Deploy do Render ("After CI Checks Pass") | Nada a escrever na CI | Migrations sem lugar para rodar antes do tráfego |
| Imagem publicada num registro e deploy por imagem | Rollback sem reconstruir | Mais um segredo e um registro a manter |
| Chave de API do Render para acompanhar o deploy | Erro de build visto na hora | Terceira credencial, com acesso à conta inteira |
| **Job `deploy` na CI: migrations, cache, collation, gancho com `ref=<sha>` e espera pelo health** | Uma ordem fixa; duas credenciais; versão publicada = commit testado | Falha de build só aparece como tempo esgotado |

## Decisão
O job `deploy` de `.github/workflows/ci.yml` roda só em `push` na `main`, depois de `lint`,
`test` e `build`, no ambiente `producao` do GitHub (segredos `DATABASE_URL` e
`RENDER_DEPLOY_HOOK_URL`, variável `PRODUCAO_URL`). Em ordem: `migrate --noinput`,
`createcachetable` (ADR 0028) e `conferir_banco` (consulta com `Collate(..., "pt-BR-x-icu")` pelo
ORM; collation ausente sai com código 1). Qualquer erro para o job **antes** do gancho. O gancho
recebe `ref=<github.sha>` (200 ou 202 seguem; outro código, job vermelho, sem imprimir a URL).
Depois, a cada 15 s por até 12 min, o health público precisa responder 200 com `version` igual
ao commit e `environment` igual a `production`. O Auto-Deploy do Render fica **Off**; o
`docker/entrypoint.sh` só migra com `RUN_MIGRATIONS_ON_START=true` (o compose liga, o Render não).
Concorrência: grupo `deploy-producao` sem cancelamento; o grupo da CI só cancela fora da `main`.
A primeira conta da API é criada do computador da pessoa responsável, com a `DATABASE_URL` lida
sem eco (`read -rs`) e `createsuperuser` (README). Collation conferida no Neon na criação
(PostgreSQL 17.12, `pt-BR-x-icu` presente) e a cada deploy.

## Do que abrimos mão
- **Falha de build no Render só aparece como tempo esgotado (12 min):** o job não lê o estado do
  deploy. Mitigação: o painel do Render mostra a causa; o limite de 12 min cabe no SC-002 (15 min
  do merge ao health, com a CI de cerca de 3 min).
- **A conexão do banco vive num segundo lugar (GitHub), além do Render:** quem tiver acesso de
  administração ao repositório pode trocá-la. Mitigação: segredo de ambiente com regra "só
  `main`", só três passos o recebem, e o README diz como trocá-la se vazar.
- **Migration roda antes da versão nova e a anterior atende com o schema novo por alguns minutos:**
  toda migration precisa ser compatível com o código anterior (FR-006, `docs/ROLLBACK.md`).
- **Três merges seguidos podem gerar dois deploys:** o GitHub guarda só uma execução pendente por
  grupo e substitui a do meio. A produção termina no commit mais novo.
- **O Render faz um deploy sozinho ao criar o serviço**, mesmo com Auto-Deploy Off. Na criação, ele
  usou o código da 004 e falhou antes de tocar no banco. O serviço fica "Deploy failed" até o
  primeiro deploy pela `main`. Tempo do merge até a produção, medido em 2026-12-11 (PR #7): 2 min
  24 s, contra a meta de 15 min.

## Quando revisitar
Se o build no Render passar de 12 min, se o serviço sair do plano gratuito (aí o *pre-deploy
command* do Render pode substituir os três passos do job) ou se a falha silenciosa de build
custar tempo demais: aí entra a chave de API do Render só para ler o estado do deploy.
