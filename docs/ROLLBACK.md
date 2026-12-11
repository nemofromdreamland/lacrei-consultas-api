# Rollback: voltar a produção para uma versão boa

Procedimento para quando uma versão publicada causa problema. Vale para a produção da spec 005:
API no Render (plano gratuito, imagem do `Dockerfile`) e banco PostgreSQL 17 no Neon (plano
gratuito). Fontes e decisões: [research.md R12 da spec 005](../specs/005-cicd-docs/research.md).

Termos usados aqui:

- **Deploy**: publicação de uma versão no Render. Cada merge na `main` com a CI verde gera um,
  pelo job `deploy` do `.github/workflows/ci.yml`.
- **SHA**: identificador de 40 caracteres de um commit do Git. O health mostra o SHA publicado.
- **Gancho de deploy**: URL secreta do Render que inicia um deploy. Fica só no painel do Render e
  no segredo `RENDER_DEPLOY_HOOK_URL` do ambiente `producao` do GitHub. Nunca cole essa URL em
  arquivo, issue, PR, chat ou log.
- **Migration**: arquivo do Django que muda a estrutura do banco. Em produção, só o job `deploy`
  aplica migrations, antes de chamar o gancho.

`API=https://lacrei-consultas-api.onrender.com` nos comandos abaixo.

## Antes de tudo: qual é a última versão boa

1. Veja o que está no ar: `curl -s $API/api/v1/health/`. O campo `version` é o SHA publicado.
2. No painel do Render, abra o serviço e a lista de deploys (aba **Events**). Cada deploy mostra
   o commit e se terminou bem (`Deploy live`) ou falhou.
3. No Git: `git fetch origin && git log --oneline origin/main -10`. A versão boa é o commit
   anterior ao merge que trouxe o problema.
4. Confira se o merge com problema trouxe migration:
   `git diff --stat <sha bom> <sha com problema> -- 'apps/*/migrations/'`. Sem arquivo listado:
   caminho 1. Com arquivo listado: caminho 2.
5. Confira se há dados errados ou perdidos (respostas da API, relato de quem usa). Se houver:
   caminho 3, **antes** dos outros.

Em todos os casos, termine pelo caminho 4, senão o próximo merge na `main` publica o defeito de
novo.

## Caminho 1: só código (o caso comum)

O Render guarda o resultado do build dos deploys anteriores; voltar para um deles não reconstrói a
imagem.

1. No painel do Render, página **Events**, encontre o deploy com o SHA bom.
2. Clique em **Rollback** nesse deploy. Abre a página do deploy com o quadro **Confirm Rollback**,
   que lista as variáveis que o rollback desfaria ("No configuration changes since this deploy."
   quando não há nenhuma). Clique em **Rollback to this deploy**. No plano gratuito, só os **2
   deploys anteriores** têm o botão. O deploy novo aparece em **Events** com "Rolled back by you
   via Dashboard" e o commit escolhido.
   Se o quadro listar variáveis, o rollback volta também esses valores: confira antes de
   confirmar (por exemplo, uma senha do banco já trocada pode voltar para a antiga).
3. Espere o health mostrar o SHA bom:
   `curl -s $API/api/v1/health/` até `version` ser o SHA bom e `database` ser `ok`.
4. Se o SHA bom for mais antigo que os 2 deploys anteriores, use o gancho com o commit exato (o
   Render constrói a imagem de novo; leva o tempo de um build):
   1. Copie a URL do gancho no painel do Render (**Settings**, **Deploy Hook**).
   2. No seu terminal, cole sem eco e sem ir para o histórico:
      `read -rs GANCHO && export GANCHO`
   3. `curl -sS -o /dev/null -w '%{http_code}\n' -X POST "${GANCHO}&ref=<sha bom>"`
      → `200` (deploy criado) ou `202` (outro deploy em andamento; este vem depois).
   4. `unset GANCHO`
   5. Volte ao passo 3.

O banco não muda neste caminho.

## Caminho 2: o merge com problema trouxe migration

Regra que todo PR segue (FR-006 da spec 005), para este caminho ser seguro: a migration aplicada
precisa funcionar com a versão anterior do código. Coluna nova entra com valor padrão ou opcional;
remover coluna ou tabela só no deploy seguinte, quando nenhuma versão no ar a usa mais.

1. **Migration só acrescenta** (coluna opcional ou com padrão, tabela nova, índice): siga o
   caminho 1. A versão anterior funciona com o banco novo. Corrija o defeito num PR novo e deixe a
   migration onde está ("corrigir para a frente").
2. **Migration apagou ou estragou dados**: siga o caminho 3 primeiro. Desfazer a migration sem
   restaurar não traz os dados de volta.
3. **Desfazer a migration** só é necessário se o código anterior não funcionar com o banco novo
   (a regra acima foi quebrada). Do seu computador, com o repositório clonado:
   1. `git switch --detach <sha com problema>`. O comando de desfazer precisa dos arquivos da
      migration nova, que o commit bom não tem.
   2. `read -rs DATABASE_URL && export DATABASE_URL` (cole a conexão direta do Neon; ela
      prevalece sobre as `POSTGRES_*` do `.env`).
   3. `poetry run python manage.py showmigrations <app>` e anote a migration anterior à nova.
   4. `poetry run python manage.py migrate <app> <migration anterior>`. Atenção: desfazer uma
      migration que criou coluna **apaga** a coluna e o que estava nela.
   5. `unset DATABASE_URL` e `git switch -`.
   6. Siga o caminho 1 para voltar o código.

## Caminho 3: dados corrompidos ou apagados

O Neon restaura o banco para um momento anterior (restauração instantânea).

1. Descubra o momento seguro: no GitHub, página **Actions**, abra a execução do job `deploy` do
   merge com problema e anote o horário do passo "Migrations no banco de produção". Escolha um
   momento um pouco antes dele.
2. Limites do plano gratuito: a restauração alcança no máximo **6 h** para trás (e até 1 GB de
   histórico de mudanças). Passou disso, não há restauração; registre o incidente.
3. No console do Neon, abra o projeto, a página **Restore** (ou **Branches**, branch de produção,
   **Restore**), escolha o momento do passo 1 e confirme.
4. O que acontece: os dados da branch voltam ao momento escolhido; **tudo o que foi gravado
   depois se perde** na branch de produção. O Neon guarda uma cópia do estado anterior numa
   branch chamada `<nome>_old_<momento>`, de onde dá para recuperar registros à mão.
5. Confira a integridade:
   1. `curl -s $API/api/v1/health/` → `database: "ok"`.
   2. Com um token, `GET $API/api/v1/profissionais/` e `GET $API/api/v1/consultas/`: o `count`
      de cada lista bate com o esperado para aquele momento.
6. A branch `_old_` tem dados pessoais. Depois de recuperar o que precisar, decida com a pessoa
   responsável quando apagá-la.
7. Siga o caminho 1 (e o 2, se for o caso) para voltar o código.

## Caminho 4: impedir que o defeito volte

O rollback do painel não muda a `main`. O próximo merge publica o código da `main`, com o defeito.

1. `git fetch origin && git switch -c reverte-<sha curto> origin/main`
2. `git revert -m 1 <sha do merge com problema>` (`-m 1` porque é commit de merge; para commit
   comum, sem `-m`).
3. Abra um PR com o revert. A CI roda; o merge publica pela regra normal.
4. Registre o incidente como erro (`E-NNN`) em `docs/DECISOES_E_ERROS.md`: o que quebrou, como foi
   percebido, qual caminho foi usado e quanto tempo levou.

## Segredo exposto por engano

Se um segredo apareceu em commit, log, PR, issue ou chat, troque-o. Apagar a mensagem ou o commit
não basta: a cópia pode já ter sido lida.

- **`DJANGO_SECRET_KEY`**: gere uma nova com
  `python -c "import secrets; print(secrets.token_urlsafe(50))"`, troque no Render
  (**Environment**) e publique de novo o mesmo commit (gancho com `ref=<sha publicado>`, como no
  caminho 1). Todos os tokens emitidos deixam de valer: cada pessoa usuária pede um token novo.
- **Senha do banco (Neon)**: no console do Neon, gere uma senha nova para o papel da aplicação e
  copie a conexão nova. Atualize `DATABASE_URL` **nos dois lugares**: no Render (**Environment**)
  e no segredo do ambiente `producao` do GitHub. Publique de novo o mesmo commit. Entre a troca
  e o deploy novo, o health responde 503, e depois de 15 s o Render tira a instância do tráfego.
- **URL do gancho do Render**: no painel do Render, **Settings**, **Deploy Hook**, gere uma URL
  nova e atualize o segredo `RENDER_DEPLOY_HOOK_URL` do ambiente `producao` do GitHub.

Registre o incidente em `docs/DECISOES_E_ERROS.md`, sem o valor do segredo.

## Ensaio

O procedimento é ensaiado uma vez em produção (FR-031 da spec 005), depois do primeiro deploy pela
`main`, com um commit de ensaio sem migration (só documentação), pelo caminho 1.

| Item | Resultado |
| --- | --- |
| Data | 2026-12-11 |
| Commit de ensaio | merge `f75633a` do PR #7 (só documentação, sem migration) |
| Versão de volta | `db53beb` (merge do PR #6) |
| Caminho usado | 1 (rollback pelo painel) |
| Tempo do clique em Rollback até o health mostrar o SHA anterior | **44 s** (início às 12:20:26 UTC; health com `db53beb` às 12:21:10) |
| Disponibilidade durante a troca | 104 chamadas ao health, uma a cada 2 s: todas 200 |
| Meta (SC-003) | até 10 min |
