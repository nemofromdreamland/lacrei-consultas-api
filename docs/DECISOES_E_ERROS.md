# Decisões, erros e melhorias

Registro vivo do desafio. Uma entrada por decisão, erro relevante ou melhoria. IDs sequenciais por tipo: ADR-NNNN para decisões (arquivos em docs/adr/), E- para erros, M- para melhorias. Entradas novas no fim de cada seção; nunca apagar, só marcar como "Substituída por ADR-NNNN".

## Decisões (ADRs)

Cada decisão tem um arquivo próprio em `docs/adr/`. Esta tabela é o índice.

| ADR | Decisão | Do que abrimos mão (resumo) | Spec | Status |
| --- | --- | --- | --- | --- |
| [0001](adr/0001-settings-por-ambiente-e-debug-desligado.md) | Settings divididas por ambiente e `DEBUG` desligado por padrão | Exceção F403/F405 do Ruff em `config/settings/*.py`; sem página de depuração por padrão | 001 | aceita |
| [0002](adr/0002-variaveis-de-ambiente-com-leitor-proprio.md) | Configuração por variáveis de ambiente com leitor próprio de `.env` | Formato de `.env` simplificado (sem aspas, `export` ou interpolação); código próprio a manter | 001 | aceita |
| [0003](adr/0003-codigos-de-ambiente-e-versao-no-build.md) | Códigos de ambiente (`APP_ENV`) e versão definida no build | Sem valor `test`; versão sempre `dev` fora da imagem | 001 | aceita |
| [0004](adr/0004-envelope-de-erro-unico.md) | Envelope de erro único para DRF e Django | Mensagens genéricas; URL sem barra final não é redirecionada | 001 | aceita |
| [0005](adr/0005-identificador-da-requisicao-uuid4.md) | Identificador da requisição com `X-Request-ID` e UUID4 | Valor do cliente pode se repetir; inválido descartado em silêncio | 001 | aceita |
| [0006](adr/0006-health-sem-sql-proprio-e-503-com-corpo-de-saude.md) | Health check sem SQL próprio e 503 com corpo de saúde | Banco que aceita conexão e não responde não é limitado a 3 s; `connect_timeout` por endereço | 001 | aceita |
| [0007](adr/0007-espera-pelo-banco-e-migrations-no-entrypoint.md) | Espera pelo banco com comando próprio e migrations no entrypoint | Migrations a cada subida; risco com mais de uma instância (revisitar na 005) | 001 | aceita |
| [0008](adr/0008-gunicorn-e-imagem-em-dois-estagios.md) | Gunicorn e imagem em dois estágios no contêiner | Workers síncronos; sem log de acesso até a 002 | 001 | aceita |
| [0009](adr/0009-postgresql-17-em-todos-os-ambientes.md) | PostgreSQL 17 em todos os ambientes, inclusive testes e CI | Testes dependem do Docker e são mais lentos que em SQLite | 001 | aceita |
| [0010](adr/0010-autenticacao-jwt-sem-rotacao-nem-revogacao.md) | Autenticação JWT com simplejwt (15 min / 24 h), sem rotação nem revogação | Sem logout nem revogação (M-001); 403 vira 401 em rota protegida sem credencial | 002 | aceita |
| [0011](adr/0011-regra-de-texto-com-senha-isenta.md) | Regra única de texto que recusa HTML e caracteres de controle, com senha isenta (P3 1.2.0) | Recusa em vez de limpeza; falsos positivos como `<a`; caracteres `Cf` passam | 002 | aceita |
| [0012](adr/0012-cors-com-origens-validadas-na-inicializacao.md) | CORS com django-cors-headers e origens validadas na inicialização | Dependência nova; sem curingas de subdomínio; preflight sem corpo | 002 | aceita |
| [0013](adr/0013-limites-nativos-com-contagem-em-memoria.md) | Limites nativos do DRF com contagem em memória e proxies declarados | Limite multiplicado pelo número de workers e zerado ao reiniciar | 002 | aceita |
| [0014](adr/0014-logs-json-com-excecao-sem-mensagem.md) | Logs em JSON com formatter próprio, lista fechada de chaves e exceções sem mensagem | Mensagem da exceção não ajuda a depurar; linhas do gunicorn em texto | 002 | aceita |
| [0015](adr/0015-endurecimento-de-producao-e-check-deploy-na-ci.md) | Endurecimento de produção (HTTPS, HSTS de 1 ano, cookies seguros) e `check --deploy --fail-level WARNING` na CI | HSTS longo difícil de desfazer; health isento do redirecionamento | 002 | aceita |
| [0016](adr/0016-cadastro-de-profissionais-com-nome-social-e-listas-fechadas.md) | Cadastro de profissionais com nome social, campos planos e listas fechadas de profissão e UF | Profissão nova exige nova versão; CEP e telefone sem máscara; endereço só brasileiro | 003 | aceita |
| [0017](adr/0017-unicidade-de-registro-e-email-com-restricao-parcial-e-409.md) | Unicidade de registro e e-mail com restrição parcial no banco e 409 `conflict` | Só o espaço U+0020 é ignorado; registro não validado no conselho; o 409 revela que o dado existe | 003 | aceita |
| [0018](adr/0018-exclusao-logica-e-recusa-por-consultas-futuras.md) | Exclusão lógica de profissionais e recusa por consultas futuras (regra para a 004) | Dados de quem saiu guardados sem prazo (M-012); recadastro gera outro `id` | 003 | aceita |
| [0019](adr/0019-lista-paginada-ordenada-com-icu-e-filtrada-sem-dependencias.md) | Lista paginada, ordenada com collation ICU `pt-BR-x-icu` e filtrada sem dependências | `COUNT(*)` por página; acentos contam em `cidade` e `q`; depende de ICU em produção (M-010) | 003 | aceita |
| [0020](adr/0020-consulta-com-nome-social-da-pessoa-atendida-duracao-e-fim-guardado.md) | Consulta com só o nome social da pessoa atendida, duração de 15 a 240 min (padrão 50) e `fim` gravado pelo serviço | Sem contato da pessoa atendida; `fim` pode divergir se gravado fora do serviço; sem duração por tipo de atendimento | 004 | aceita |
| [0021](adr/0021-sobreposicao-e-exclusao-serializadas-por-trava-na-pessoa-profissional.md) | Sobreposição de consultas e exclusão de profissional serializadas por `select_for_update` na linha da pessoa profissional | O banco não garante a sobreposição sozinho (M-014); agendamentos da mesma pessoa profissional esperam um pelo outro; `profissionais` depende de `consultas.services` | 004 | aceita |
| [0022](adr/0022-cancelamento-logico-e-consulta-imutavel-depois-do-inicio.md) | Cancelamento lógico pelo `DELETE` (204) e consulta alterável só antes do início (409), com início de 1 min a 365 dias à frente | Consulta passada sem correção pela API; `DELETE` que não apaga; sem desfazer cancelamento | 004 | aceita |
| [0023](adr/0023-busca-por-profissional-como-filtro-da-lista.md) | Busca por profissional como filtro `?profissional=<id>` da lista, com período, situação e histórico de cadastros inativos | Sem rota aninhada; identificador inexistente dá lista vazia, não 404; `COUNT(*)` por página | 004 | aceita |
| [0024](adr/0024-janela-do-inicio-conferida-so-quando-o-inicio-muda.md) | Janela do início conferida na atualização só quando o início ou a pessoa profissional muda (`PUT` e `PATCH` iguais) | Consulta a menos de 1 min do início pode mudar de nome ou de duração sem conferir a janela | 004 | aceita |
| [0025](adr/0025-parametro-de-lista-repetido-recusado-e-so-com-espacos-ignorado.md) | Parâmetro de lista repetido recusado (400) e só com espaços ignorado, nas listas de profissionais e de consultas | Sem busca "A ou B" pela repetição; `page` e `page_size` repetidos usam o último valor | 004 | aceita |
| [0026](adr/0026-deploy-pela-ci-com-gancho-do-render-no-commit-exato.md) | Deploy pela CI só na `main`: migrations, tabela de cache e conferência da collation antes do gancho do Render com `ref=<sha>`, e espera pelo health por até 12 min | Falha de build só aparece como tempo esgotado; conexão do banco também no GitHub; migrations compatíveis com a versão anterior | 005 | aceita |
| [0027](adr/0027-conexao-por-database-url-com-leitor-proprio-e-tls-obrigatorio.md) | Conexão por `DATABASE_URL` com leitor próprio, `sslmode` mínimo `require` em produção e conexão direta, sem pooler | Cerca de 25 linhas próprias em vez do `dj-database-url`; `require` não confere o certificado; sem pooler (M-024) | 005 | aceita |
| [0028](adr/0028-limites-com-cache-em-banco-e-num-proxies-medido.md) | Limites de requisição contados em cache no banco (`DatabaseCache`, 10 000 entradas) e `THROTTLE_NUM_PROXIES` medido | Pedidos simultâneos do mesmo cliente podem passar alguns a mais (M-023); um `COUNT` por gravação; IP guardado na tabela | 005 | aceita |
| [0029](adr/0029-health-isento-do-https-no-render-e-503-medido.md) | Exceção do health no redirecionamento HTTPS mantida (o Render conta 3xx como saudável) e 503 medido com o Neon | Health por HTTP interno; com o banco fora por mais de 15 s o cliente vê a página do Render (M-025) | 005 | aceita |
| [0030](adr/0030-versao-do-health-pelo-render-git-commit.md) | `version` do health lida na execução: `APP_VERSION`, senão `RENDER_GIT_COMMIT`, senão `dev` | Imagem construída fora da CI e do Render mostra `dev`; depende de variável da plataforma | 005 | aceita |
| [0031](adr/0031-schema-openapi-com-drf-spectacular-e-autoschema-propria.md) | Schema OpenAPI com drf-spectacular, envelope de erro por `AutoSchemaLacrei` e teste de cobertura de rotas | Dependência nova com DRF 3.18 fora da lista oficial; exemplos à mão podem envelhecer; 405 só na descrição geral | 005 | aceita |
| [0032](adr/0032-swagger-ui-publica-de-cdn-com-versao-fixa.md) | Swagger UI pública, do jsDelivr com versão fixa (5.33.1), e só o 200 da página em HTML (interpretação da P4) | Script de terceiro na nossa origem (M-022); token colado de novo a cada recarga | 005 | aceita |
| [0033](adr/0033-porta-de-pagamentos-com-mock-padrao-sandbox-fixo-urllib-e-prazo-de-10-s.md) | Porta de pagamentos com mock padrão e sandbox fixo, cliente `urllib` e prazo de 10 s | Conveniências de `requests`/`httpx`; produção da Asaas só com mudança de código; o mock não reproduz regras internas da Asaas; redirecionamento repete a chave (M-037) | 006 | aceita |
| [0034](adr/0034-divisao-por-valor-fixo-e-percentual-unico.md) | Divisão por valor fixo calculado pela API, percentual único por configuração (padrão 80%) | Percentual por pessoa profissional; taxa da Asaas só da parte da Lacrei Saúde (`valor_lacrei` bruto); percentual alto com valor baixo pode dar 502 | 006 | aceita |
| [0035](adr/0035-uma-cobranca-ativa-por-consulta-com-trava-restricao-parcial-e-referencia-deterministica.md) | Uma cobrança ativa por consulta: trava na consulta, restrição parcial única e referência determinística | Remarcar ou cancelar a consulta espera até 10 s durante a criação; órfã removida, não aproveitada; um cliente Asaas por cobrança | 006 | aceita |
| [0036](adr/0036-webhook-com-token-proprio-fora-dos-limites-e-idempotente-pela-maquina-de-estados.md) | Webhook com token próprio em tempo constante, fora dos limites, idempotente pela máquina de estados | Sem limite de requisições no webhook; auditoria só pelo log (M-031); processamento síncrono | 006 | aceita |
| [0037](adr/0037-cpf-cnpj-da-pessoa-pagadora-so-em-transito.md) | CPF/CNPJ da pessoa pagadora só em trânsito: validado, enviado à Asaas e nunca guardado nem registrado | Reaproveitar o cliente da Asaas (M-036); documento informado a cada cobrança; o teste de segredos procura padrões | 006 | aceita |
| [0038](adr/0038-conta-de-recebimento-no-app-de-pagamentos-sem-exclusao.md) | Conta de recebimento no app de pagamentos, uma por pessoa profissional, sem exclusão | Carteira não conferida na Asaas no cadastro (M-033, 502 na cobrança); conta de pessoa inativa continua no banco | 006 | aceita |
| [0039](adr/0039-cobranca-e-consulta-canceladas-por-rotas-separadas.md) | Cobrança e consulta canceladas por rotas separadas, sem estorno pela API | **Risco aceito**: pagar a cobrança de consulta cancelada; estorno manual no painel da Asaas (M-034) | 006 | aceita |
| [0040](adr/0040-producao-unica-sem-staging-com-staging-documentado.md) | Produção única, sem staging, com staging documentado no README e os passos na M-045 | Versão conferida num ambiente igual à produção antes de ir ao ar; protegem hoje a CI, o health no deploy e o rollback ensaiado em 44 s | 007 | aceita |

<!-- uma linha por ADR, na ordem de criação; ex.:
| [0001](adr/0001-autenticacao-jwt.md) | Autenticação com JWT (simplejwt) | Sem revogação de token nesta versão | 002 | aceita |
-->

## Erros encontrados

<!-- copie o bloco abaixo para cada erro relevante
### E-NNN — <título curto do problema>
- **Data / spec:** AAAA-MM-DD · NNN
- **Sintoma:** o que apareceu (mensagem, teste falhando, comportamento).
- **Causa raiz:** por que aconteceu.
- **Correção:** o que foi feito (link do commit ou PR).
- **Como evitar:** teste, regra de lint ou mudança no AGENTS.md adicionada.
- **Origem:** humano · Claude Code · Codex · ambiente
-->

### E-001 — Gunicorn 27 sem permissão para criar o socket de controle
- **Data / spec:** 2026-12-08 · 001
- **Sintoma:** na primeira subida com `docker compose up --build`, o health respondia 200, mas o
  log do `web` mostrava `[ERROR] Control server error: [Errno 13] Permission denied: '/home/app'`.
- **Causa raiz:** o gunicorn 27 abre um servidor de controle com socket em
  `~/.gunicorn/gunicorn.ctl`, e o usuário `app` da imagem tinha sido criado com
  `--no-create-home`, então `/home/app` não existia.
- **Correção:** `useradd --create-home` no `Dockerfile` (commit
  `fix(docker): cria home do usuário app para o socket de controle do gunicorn 27`).
- **Como evitar:** ao subir a imagem, conferir o log do `web` além do `curl` no health; o ADR 0008
  registra o motivo do diretório home.
- **Origem:** Claude Code

### E-002 — Verificação da imagem passava pelo entrypoint
- **Data / spec:** 2026-12-08 · 001
- **Sintoma:** o comando de verificação de T021,
  `docker run --rm lacrei-consultas-api:local python -c "import django, ..."`, falhou com
  `ImproperlyConfigured: settings.DATABASES is improperly configured`.
- **Causa raiz:** com `ENTRYPOINT ["sh", "docker/entrypoint.sh"]`, os argumentos do `docker run`
  viram o `CMD`; o entrypoint roda `wait_for_db` antes, sem banco nem variáveis.
- **Correção:** verificar com `docker run --rm --entrypoint python lacrei-consultas-api:local -c
  "..."`. A imagem estava correta.
- **Como evitar:** usar `--entrypoint` em verificações da imagem; registrado no ADR 0008.
- **Origem:** Claude Code (instrução do `tasks.md`)

### E-003 — 503 do health levava 9 s com o banco parado no compose
- **Data / spec:** 2026-12-08 · 001
- **Sintoma:** na validação do quickstart (T031), `docker compose stop db` seguido de `curl` no
  health respondeu 503 em 9,1 s; o SC-002 exige no máximo 4 s. Com `docker compose pause db`, o
  tempo ficou em 3,6 s.
- **Causa raiz:** com o contêiner parado, o nome `db` deixa de existir no DNS interno do Docker,
  que repassa a consulta ao DNS do computador; a resolução só falhava depois de cerca de 8 s
  (medido com `socket.getaddrinfo` dentro do `web`). O `connect_timeout` de 3 s só conta depois
  de o nome ser resolvido. Os testes automatizados não pegam isso porque simulam a falha.
- **Correção:** `dns_opt: [timeout:1, attempts:1]` no serviço `web` do `docker-compose.yml`
  (commit `fix(docker): limita a resolução de DNS do web para o 503 do health caber em 4 s`). 503
  medido em 1,3 a 1,6 s depois da correção.
- **Como evitar:** o passo 2 do quickstart mede os dois cenários (`stop` e `pause`); o ADR 0006
  registra que o tempo de DNS precisa ser medido de novo na plataforma de deploy (005).
- **Origem:** ambiente (Docker Desktop no Windows), encontrado pelo Claude Code

### E-004 — Requisição malformada dentro do DRF respondia 500
- **Data / spec:** 2026-12-09 · 001
- **Sintoma:** na revisão do PR #2, `GET /api/v1/health/` com mais de 1000 parâmetros na URL
  respondia 500 `internal_error` e registrava um traceback em nível ERROR; o esperado é 400.
- **Causa raiz:** o `EXCEPTION_HANDLER` próprio transformava em 500 toda exceção que não fosse
  `APIException`. O handler padrão do DRF devolve `None` nesses casos, e o Django responde 400
  para a família `SuspiciousOperation` (`TooManyFieldsSent`, `RequestDataTooBig`). Esse
  comportamento se perdeu ao substituir o handler.
- **Correção:** `SuspiciousOperation` vira `bad_request` (400) no envelope, com log de aviso só
  com o tipo (commit `fix(core): requisição malformada dentro do DRF responde 400, não 500`).
  Conferido no compose: 1001 parâmetros respondem 400.
- **Como evitar:** dois testes em `test_erros.py` (handler isolado e ponta a ponta com
  `DATA_UPLOAD_MAX_NUMBER_FIELDS=2`); ADR 0004 atualizado.
- **Origem:** Claude Code, encontrado na revisão com `/code-review`

### E-005 — Entrypoint da imagem rodava com settings diferentes das do gunicorn
- **Data / spec:** 2026-12-09 · 001
- **Sintoma:** na revisão do PR #2, `docker run` da imagem sem variáveis falhava com
  `settings.DATABASES is improperly configured`, em vez de listar as variáveis obrigatórias
  ausentes (FR-005).
- **Causa raiz:** sem `DJANGO_SETTINGS_MODULE`, o `manage.py` (usado pelo entrypoint em
  `wait_for_db` e `migrate`) cai em development, e o `config/wsgi.py` (gunicorn) cai em
  production. O compose esconde a diferença porque define a variável.
- **Correção:** `ENV DJANGO_SETTINGS_MODULE=config.settings.production` no `Dockerfile` (commit
  `fix(docker): entrypoint da imagem usa as mesmas settings do gunicorn`). Agora a mesma execução
  termina com `Variáveis de ambiente obrigatórias ausentes: APP_ENV, DJANGO_ALLOWED_HOSTS, ...`.
- **Como evitar:** ADR 0001 e README registram que a imagem usa produção por padrão; o teste de
  fumaça da imagem na spec 005 deve rodar sem `DJANGO_SETTINGS_MODULE`.
- **Origem:** Claude Code, encontrado na revisão com `/code-review`

Na mesma revisão, dois ajustes menores sem erro observado: `.dockerignore` passou a excluir
qualquer `.env*` (antes só `.env`) e a chave do cache do Poetry na CI passou a incluir a versão
exata do Python.

### E-006 — simplejwt respondia 500 ao renovar o token de uma conta apagada
- **Data / spec:** 2026-12-09 · 002
- **Sintoma:** lendo o código do `TokenRefreshSerializer` da versão 5.5.1 durante a pesquisa (R3),
  a renovação faz `User.objects.get(...)` sem tratar `DoesNotExist`; com a conta apagada depois
  da emissão do token, a exceção não tratada viraria 500 `internal_error`.
- **Causa raiz:** defeito da biblioteca: a conta inativa é tratada (`USER_AUTHENTICATION_RULE`),
  a apagada não.
- **Correção:** `RenovarTokenSerializer` em `apps/core/autenticacao.py` converte o
  `DoesNotExist` em `AuthenticationFailed` (401, como a conta inativa), sem mexer no handler de
  exceções, que esconderia outros `DoesNotExist` reais (commit
  `feat(core): obter e renovar token JWT com envelope de erro`, `886f383`).
- **Como evitar:** teste `test_renovar_de_conta_apagada_retorna_401_e_nao_500`; ADR 0010.
- **Origem:** Claude Code (pesquisa antes de implementar)

### E-007 — `check --deploy` terminava com código 0 mesmo com alertas
- **Data / spec:** 2026-12-09 · 002
- **Sintoma:** com as settings de produção, `manage.py check --deploy` listava 4 alertas
  (`security.W002`, `W003`, `W004`, `W008`) e saía com código 0; um passo de CI com esse comando
  ficaria verde com alertas.
- **Causa raiz:** o Django só falha a partir de `ERROR` por padrão; os alertas de segurança são
  `WARNING`.
- **Correção:** toda checagem usa `--fail-level WARNING` (CI, README, AGENTS.md e contrato
  `configuracao.md`; commit `ci: checagem de segurança de produção sem alertas no job lint`,
  `91681e3`). Prova de reprovação: sem `SECURE_SSL_REDIRECT`, código 1 com `security.W008`.
- **Como evitar:** comentário no YAML da CI; ADR 0015.
- **Origem:** Claude Code (medido na pesquisa)

### E-008 — Taxas de limite fixadas na importação do DRF
- **Data / spec:** 2026-12-09 · 002
- **Sintoma:** nos testes de limite, `override_settings(REST_FRAMEWORK=...)` com taxas baixas não
  mudava nada: o limite continuava em 60/hora e os testes não chegavam ao 429.
- **Causa raiz:** `SimpleRateThrottle.THROTTLE_RATES` é lido de `api_settings` quando a classe é
  importada; mudar as settings depois não altera o atributo. Além disso, com `LocMemCache` a
  contagem anônima se acumularia entre todos os testes da suíte.
- **Correção:** `mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", {...})` e
  `cache.clear()` no `setUp`; `DummyCache` em `config/settings/test.py` e `LocMemCache` só em
  `test_limites.py` (commits `87fd3fe` e `ee1f5ae`).
- **Como evitar:** armadilhas 2 e 3 do `tasks.md` da 002; comentário em `config/settings/test.py`;
  ADR 0013.
- **Origem:** Claude Code (pesquisa e `/speckit-analyze`, achado I3)

### E-009 — Expressão de HTML da pesquisa recusaria `a < b`
- **Data / spec:** 2026-12-09 · 002
- **Sintoma:** a primeira versão de R6 usava `<\s*[A-Za-z!/?]`; o `\s*` faz `a < b` casar como
  início de tag, e um texto legítimo de observação seria recusado com 400.
- **Causa raiz:** o navegador só reconhece uma tag quando a letra vem logo depois do `<`; o `\s*`
  ia além do que é marcação.
- **Correção:** expressão `<[A-Za-z!/?]`, corrigida em R6 antes de implementar (achado I1 do
  `/speckit-analyze`) e implementada em `apps/core/sanitizers.py` (commit
  `feat(core): SanitizedCharField que recusa HTML e caracteres de controle`, `46ae442`).
- **Como evitar:** testes com `a < b`, `<3` e `5 > 3` aceitos em `test_sanitizacao.py`; ADR 0011.
- **Origem:** Claude Code (plano), encontrado pelo `/speckit-analyze`

### E-010 — Rota protegida sem credencial respondia 403 em vez de 401
- **Data / spec:** 2026-12-09 · 002
- **Sintoma:** na 001, uma rota protegida chamada sem credencial respondia 403
  `not_authenticated`; a spec 002 (FR-005) e a constituição (P2) pedem 401.
- **Causa raiz:** com `DEFAULT_AUTHENTICATION_CLASSES = []`, o DRF não tem esquema para o
  cabeçalho `WWW-Authenticate` e, por regra, troca 401 por 403.
- **Correção:** com `JWTAuthentication` como padrão, a resposta passou a ser 401 com
  `WWW-Authenticate: Bearer realm="api"` (commit `70979cc`). **Mudança de comportamento visível**,
  a citar no PR; não há cliente afetado, porque ainda não existe rota de domínio.
- **Como evitar:** testes de 401 em `test_autenticacao.py`; contrato `erros.md`; ADR 0010.
- **Origem:** Claude Code (medido na pesquisa)

### E-011 — Regras do bandit no Ruff com falso positivo de senha
- **Data / spec:** 2026-12-09 · 002
- **Sintoma:** `ruff check` apontava `S105`/`S106` (senha escrita no código) em constantes como
  `URL_TOKEN` e em `password="..."` com texto literal nos testes (T013, T014, T018 e T024).
- **Causa raiz:** as regras S105/S106 procuram nomes que contêm `token` ou `password`, sem saber
  se o valor é segredo.
- **Correção:** renomear (`URL_OBTER`, parâmetro `senha` nos helpers de teste), sem `# noqa` e sem
  mexer no `pyproject.toml`.
- **Como evitar:** nos testes, evitar `token` e `password` em nomes de constantes e variáveis com
  valor literal.
- **Origem:** Claude Code

### E-012 — Título "Melhorias propostas" apagado deste arquivo
- **Data / spec:** 2026-12-09 · 002 (erro da 001)
- **Sintoma:** a tabela de melhorias aparecia logo depois do E-005, sem título de seção.
- **Causa raiz:** ao inserir o E-003, o commit `7a8a925` (spec 001) substituiu a linha
  `## Melhorias propostas` em vez de inserir antes dela.
- **Correção:** título restaurado na T032 da spec 002.
- **Como evitar:** conferir `git diff` de documentação antes do commit, não só testes e lint.
- **Origem:** Claude Code

### E-013 — Corpo com acento enviado pelo `curl` do Git Bash chegava como JSON inválido
- **Data / spec:** 2026-12-09 · 003
- **Sintoma:** na validação do quickstart (T023), o passo 4 (`-d` com `"Consolação"` e
  `"São Paulo"`) respondeu 400 `parse_error`; o mesmo corpo sem acento respondia 201.
- **Causa raiz:** o `curl` do Git for Windows (`/mingw64/bin/curl`, 8.7.1) recebe os argumentos
  convertidos para a página de código ANSI do Windows; o `ç` sai como um byte que não é UTF-8
  válido, e o parser JSON recusa o corpo. A API está correta: o mesmo corpo lido de um arquivo
  UTF-8 com `--data-binary @arquivo` respondeu 201.
- **Correção:** nota no quickstart da 003 (pré-requisitos) e no README (exemplos de
  profissionais) para usar `--data-binary @corpo.json` no Windows (commit
  `docs(profissionais): corpo com acento por arquivo UTF-8 no curl do Git Bash`).
- **Como evitar:** exemplos de `curl` com texto acentuado citam a alternativa por arquivo; a
  validação do quickstart no Windows usa arquivo.
- **Origem:** ambiente (Git Bash no Windows), encontrado pelo Claude Code

### E-014 — Atualização podia reativar um cadastro excluído
- **Data / spec:** 2026-12-10 · 003
- **Sintoma:** na revisão do PR #4 (`/code-review high`): se um DELETE acontecesse entre a
  leitura do cadastro pela view (`get_object`) e o `save()` de um PUT/PATCH, o cadastro voltava
  a ficar ativo e a aparecer na lista, contra o FR-012. Dois PATCHes simultâneos em campos
  diferentes também desfaziam um ao outro. Os 308 testes passavam, porque nenhum simulava a
  gravação de outro pedido nesse intervalo.
- **Causa raiz:** `atualizar_profissional` chamava `profissional.save()` sem `update_fields` e
  sem trava; o `UPDATE` gravava todas as colunas com os valores lidos antes, inclusive
  `ativo=True`.
- **Correção:** o serviço relê a linha com `select_for_update()` filtrando `ativo=True` (senão,
  404) e grava só os campos enviados mais `atualizado_em` (commit
  `fix(profissionais): atualização não reativa cadastro excluído`).
- **Como evitar:** dois testes em `apps/profissionais/tests/test_services.py` simulam a exclusão
  e a gravação de outro pedido entre a leitura e a atualização; os dois falham no código
  antigo. Na spec 004, atualização de consulta segue o mesmo padrão (trava + `update_fields`).
- **Origem:** Claude Code (código da 003), encontrado pelo Claude Code na revisão do PR

### E-015 — Nome de índice previsto no plano passava do limite do Django
- **Data / spec:** 2026-12-10 · 004
- **Sintoma:** na T004, `manage.py check` falhou com `models.E034: The index name
  'consulta_profissional_inicio_idx' cannot be longer than 30 characters.`
- **Causa raiz:** o data-model e o `tasks.md` fixaram um nome de índice com 32 caracteres; o
  Django limita nomes de índice a 30, e nenhuma etapa do Spec Kit roda o `check`.
- **Correção:** índice `(profissional_id, inicio)` com o nome `consulta_prof_inicio_idx` (24
  caracteres), no modelo, na migration e no `data-model.md` (commit
  `feat(consultas): modelo Consulta com duração, fim e situação`).
- **Como evitar:** ao escrever nomes de índice e restrição no plano, contar os caracteres (máximo
  30 para índice); o `check` da T004 pega antes de qualquer migration.
- **Origem:** Claude Code (plano da 004)

### E-016 — Migration gerada no Windows saiu com CRLF
- **Data / spec:** 2026-12-10 · 004
- **Sintoma:** depois do `makemigrations consultas`, a conferência de fim de linha encontrou 76
  `\r` em `apps/consultas/migrations/0001_initial.py`; os demais arquivos estavam em LF. O Ruff
  não reclama, então passaria despercebido.
- **Causa raiz:** o Django grava a migration em modo texto, e o Python no Windows traduz `\n` em
  `\r\n`. O repositório usa `core.autocrlf=input`, que normaliza no índice, mas o arquivo da
  pasta ficaria diferente do versionado.
- **Correção:** conversão para LF antes do commit (`sed -i 's/\r$//'`).
- **Como evitar:** depois de todo `makemigrations` no Windows, conferir com
  `grep -cU $'\r' <arquivo>` (esperado 0), como o AGENTS.md já pede para todo arquivo.
- **Origem:** ambiente (Windows)

### E-017 — `inicio_ate=9999-12-31` na lista de consultas respondia 500
- **Data / spec:** 2026-12-10 · 004
- **Sintoma:** na revisão do PR #5 (`/code-review high`): `GET /api/v1/consultas/?inicio_ate=9999-12-31`
  respondia 500 `internal_error`, contra o FR-014 ("nenhum parâmetro de lista pode resultar em
  500"). As outras pontas (`inicio_de` em `0001-01-01` ou `9999-12-31`, `inicio_ate` em
  `0001-01-01`) já respondiam 200. Os 425 testes passavam porque nenhum usava a maior data.
- **Causa raiz:** o filtro limita o início a "antes da meia-noite do dia seguinte" e somava um
  dia à data final; `date(9999, 12, 31) + timedelta(days=1)` passa da maior data do Python e
  levanta `OverflowError`. O `DateField` do DRF aceita essa data como válida.
- **Correção:** com `inicio_ate` igual a `date.max`, o filtro não aplica limite superior (ele não
  filtraria nada: toda consulta começa antes do fim de 31/12/9999); resposta 200 (commit
  `fix(consultas): inicio_ate na maior data não responde 500`).
- **Como evitar:** o teste `test_datas_nas_pontas_do_calendario_retornam_200` cobre as duas
  pontas do calendário nos dois parâmetros; o caso de `inicio_ate` falha no código antigo. Ao
  somar ou subtrair tempo de uma entrada validada, testar a menor e a maior data aceitas.
- **Origem:** Claude Code (código da 004), encontrado pelo Claude Code na revisão do PR

### E-018 — Consulta podia ser cancelada ou remarcada depois de começar, se o pedido esperasse uma trava
- **Data / spec:** 2026-12-10 · 004
- **Sintoma:** na revisão do PR #5 (`/code-review high`): um `DELETE` que chega às 09:59:59,9
  para uma consulta das 10:00, enquanto outro pedido segura a trava da consulta até 10:00:01,
  cancelava a consulta já iniciada, contra o FR-009 (esperado: 409). O mesmo valia para
  `PUT`/`PATCH` (espera na trava da consulta ou da pessoa profissional) e, no agendamento, a
  janela de 1 minuto era conferida com o relógio de antes da espera. Os testes passavam porque
  as corridas com threads não envolvem a hora de início.
- **Causa raiz:** `agendar_consulta`, `remarcar_consulta` e `cancelar_consulta` liam
  `timezone.now()` na entrada, antes de `select_for_update()` esperar a trava, e comparavam a
  linha travada com esse momento antigo.
- **Correção:** sem `agora` injetado, o relógio é lido depois de todas as travas do pedido. Para
  manter a ordem dos erros do contrato (404, 409 de estado, 400 da pessoa profissional), o helper
  `_travar_profissional_ativo` virou `_travar_profissional` (trava e devolve `None` se
  inexistente ou inativa) mais `_exigir_profissional` (400); o remarcar trava a consulta e a
  pessoa profissional de destino, lê o relógio e só então confere estado e pessoa profissional
  (commit `fix(consultas): relógio lido depois das travas`). A ordem das travas (consulta antes
  da pessoa profissional, ADR 0021) não mudou. O `tasks.md` (T007) cita o nome antigo do helper.
- **Como evitar:** `RelogioDepoisDasTravasTests` em `apps/consultas/tests/test_services.py` troca
  o relógio do serviço por um falso que avança 2 s enquanto a trava "espera"; os casos de
  cancelar e de remarcar com espera na trava da consulta falham no código antigo (os de espera na
  trava da pessoa profissional usam o helper novo). Regra: ler o relógio depois de obter as
  travas, nunca antes.
- **Origem:** Claude Code (código da 004), encontrado pelo Claude Code na revisão do PR

### E-019 — Consulta podia trocar de pessoa profissional a menos de 1 minuto do início
- **Data / spec:** 2026-12-10 · 004
- **Sintoma:** na segunda revisão do PR #5 (`/code-review high`, depois da M-018): uma consulta
  que começa em 30 s podia ser passada para outra pessoa profissional, por `PATCH` só com
  `profissional` (desde a implementação) ou por `PUT` que reenvia o mesmo `inicio` (depois da
  M-018). A pessoa profissional de destino ganhava uma consulta a 30 s, que o `POST` recusaria
  com 400 (FR-006).
- **Causa raiz:** a janela do início era conferida só quando `inicio` era enviado (e, depois da
  M-018, quando mudava); a troca de pessoa profissional não entrava na condição, embora seja um
  horário novo na agenda de destino.
- **Correção:** `remarcar_consulta` confere a janela com o início final quando o início ou a
  pessoa profissional muda; ADR 0024 ajustado antes do merge (commit
  `fix(consultas): trocar de profissional perto do início confere a janela`).
- **Como evitar:** `test_trocar_de_profissional_perto_do_inicio_confere_a_janela` (serviço)
  cobre `PATCH` e `PUT` e falha no código antigo. Ao relaxar uma regra para um caso ("só o nome
  mudou"), listar os campos que, mudando, criam o mesmo risco que a regra combate.
- **Origem:** Claude Code (código da 004 e M-018), encontrado pelo Claude Code na revisão do PR

### E-020 — Mensagem do 409 na exclusão mandava cancelar consulta já iniciada
- **Data / spec:** 2026-12-10 · 004
- **Sintoma:** na segunda revisão do PR #5: com uma consulta em andamento (10:00–10:50), o
  `DELETE /api/v1/profissionais/<id>/` às 10:20 respondia 409 "Cancele ou remarque antes de
  excluir o cadastro."; seguindo a instrução, o `DELETE` da consulta respondia 409 "Esta consulta
  já começou e não pode ser alterada nem cancelada.". As duas mensagens se contradiziam.
- **Causa raiz:** a regra da exclusão conta consultas em andamento (FR-015), mas a mensagem foi
  escrita pensando só nas futuras.
- **Correção:** "Há consulta agendada com esta pessoa profissional que ainda não terminou.
  Cancele ou remarque as futuras e aguarde o término das que estão em andamento antes de excluir
  o cadastro." O começo da mensagem não mudou (quickstart, passo 10); contrato `erros.md` e
  README atualizados (commit `fix(consultas): mensagem do 409 na exclusão cobre consulta em
  andamento`).
- **Como evitar:** `test_excluir_profissional_com_consulta_em_andamento_retorna_409` confere a
  instrução de esperar o término e falha no código antigo. Toda mensagem que manda a pessoa
  fazer algo precisa valer em cada caso que a dispara.
- **Origem:** Claude Code (código da 004), encontrado pelo Claude Code na revisão do PR

### E-021 — Teste de guarda das rotas públicas ficou vermelho ao publicar a documentação
- **Data / spec:** 2026-12-10 · 005
- **Sintoma:** depois do commit da T005 (rotas `api/v1/schema/` e `api/v1/docs/` em
  `config/urls.py`), a suíte inteira tinha 1 falha: o teste da 002 que lista as rotas públicas
  (`apps/core/tests/test_autenticacao.py`) não conhecia as duas rotas novas.
- **Causa raiz:** o `tasks.md` não previu esse teste de guarda; a conferência da tarefa rodou a
  suíte com a saída filtrada por `| grep` encadeado com `&&`, o que escondeu o código de saída.
- **Correção:** `schema` e `docs` entraram em `ROTAS_PUBLICAS`, e o teste foi renomeado para
  `test_so_as_rotas_previstas_na_p3_sao_publicas`, no mesmo commit de `config/urls.py` (amend
  autorizado antes de publicar a branch: `7f5c93b`).
- **Como evitar:** conferir a suíte pelo código de saída do próprio comando de teste, sem
  encadear com `| grep` (registrado no handoff da 005). Ao abrir uma rota pública, procurar os
  testes de guarda da P3.
- **Origem:** Claude Code (tarefa da 005), encontrado pelo Claude Code

### E-022 — `?version=` refletido no schema e 500 com quebra de linha
- **Data / spec:** 2026-12-10 · 005
- **Sintoma:** `GET /api/v1/schema/?version=<texto>` devolvia o texto no `info.version` do schema
  e no cabeçalho `Content-Disposition`; com quebra de linha no valor (`%0D%0A`), a rota respondia
  **500**. A página `/api/v1/docs/` também lia `?lang=` e `?version=`.
- **Causa raiz:** as views do drf-spectacular leem `lang` e `version` direto da query string, sem
  serializer (contra a P3), e o valor ia para um cabeçalho HTTP.
- **Correção:** `SemParametrosLangEVersionMixin` (`apps/core/views.py`) descarta os dois
  parâmetros nas duas rotas antes de o drf-spectacular lê-los (`26beb13`). Previsto como risco
  no plan (achado C1 do analyze) e confirmado na T006.
- **Como evitar:** testes em `apps/core/tests/test_documentacao.py` com `<script>` e CRLF nos dois
  parâmetros. Toda view de pacote externo exposta na API passa por teste de parâmetros forjados.
- **Origem:** dependência (drf-spectacular), encontrado pelo Claude Code

### E-023 — `conferir_banco` acusava collation ausente quando a falha era de conexão
- **Data / spec:** 2026-12-10 · 005
- **Sintoma:** no quickstart A6, com a senha errada na `DATABASE_URL`, o comando dizia "A
  collation pt-BR-x-icu não existe no banco", o que mandaria quem lê o log do job `deploy`
  investigar a collation em vez da credencial.
- **Causa raiz:** o comando capturava qualquer `DatabaseError`, como o texto da T025 descrevia;
  a falha de autenticação (`OperationalError`) também é `DatabaseError`.
- **Correção:** só `ProgrammingError` (collation inexistente) vira essa mensagem;
  `OperationalError` sai com o próprio erro e código 1, sem a senha (`f3bba02`).
- **Como evitar:** `test_falha_de_conexao_nao_e_acusada_como_collation_ausente`. Capturar a
  exceção mais estreita que corresponde à causa que a mensagem afirma.
- **Origem:** Claude Code (texto da T025 e implementação), encontrado pelo Claude Code no quickstart

### E-024 — `conferir_banco` acusava collation ausente para qualquer erro de programação
- **Data / spec:** 2026-12-10 · 005
- **Sintoma:** depois do E-023, o comando ainda transformava todo `ProgrammingError` em "A
  collation pt-BR-x-icu não existe no banco". Permissão negada na tabela de profissionais
  (SQLSTATE `42501`) ou tabela ausente (`42P01`) também chegam como `ProgrammingError`, e o log do
  job `deploy` mandaria investigar a ICU em vez da permissão ou da migration.
- **Causa raiz:** a correção do E-023 estreitou a exceção pela classe, mas a classe ainda reúne
  causas diferentes; a única que corresponde à mensagem é o objeto inexistente (`42704`).
- **Correção:** só `ProgrammingError` com `__cause__.sqlstate == "42704"` vira a mensagem da
  collation; os demais sobem como vieram. Achado na revisão do PR #6.
- **Como evitar:** `test_outro_erro_de_programacao_nao_e_acusado_como_collation_ausente`. Quando
  a mensagem afirma uma causa, conferir o código do erro, não só a classe.
- **Origem:** Claude Code (correção do E-023), encontrado pelo `/code-review` na revisão do PR #6

### E-025 — AGENTS.md apontava para um `deploy.yml` que não existe
- **Data / spec:** 2026-12-10 · 005
- **Sintoma:** a seção Estrutura do `AGENTS.md` listava `.github/workflows/` com `ci.yml` e
  `deploy.yml`; a spec 005 pôs o deploy como job `deploy` dentro do `ci.yml`, e nenhum
  `deploy.yml` foi criado. O próximo agente procuraria o deploy num arquivo inexistente.
- **Causa raiz:** a linha vinha da estrutura-alvo escrita antes da spec 005; a T043 conferiu
  apps, comandos e `docs/`, mas não a linha dos workflows.
- **Correção:** a linha passou a descrever o `ci.yml` com os quatro jobs. Achado na revisão do
  PR #6. Só documentação, sem teste.
- **Como evitar:** ao conferir o `AGENTS.md` no fim de uma spec, comparar cada arquivo citado na
  Estrutura com a árvore (`git ls-files`).
- **Origem:** Claude Code (T043), encontrado pelo `/code-review` na revisão do PR #6

### E-026 — Descrição colada no lugar do valor da `DATABASE_URL` no Render
- **Data / spec:** 2026-12-10 · 005
- **Sintoma:** no primeiro deploy pela `main` (merge `db53beb` do PR #6, execução 48671887068,
  tentativa 1), lint, test, build, `migrate`, `createcachetable` e `conferir_banco` passaram e o
  gancho foi aceito (HTTP 200) às 23:24:30 UTC, mas a fumaça ficou vermelha às 23:36:36: "Tempo
  esgotado (12 min). Última resposta do health: HTTP 000:". Nos logs do Render, o contêiner
  saía com `ImproperlyConfigured: DATABASE_URL inválida` e reiniciava, sem nunca responder.
- **Causa raiz:** na T034, a variável `DATABASE_URL` do serviço no Render recebeu como valor o
  texto "a conexão do Neon sem -pooler", a descrição que acompanhava o nome na lista de
  variáveis preparada pelo agente, em vez da conexão. O segredo `DATABASE_URL` do ambiente
  `producao` do GitHub estava certo, por isso os passos de banco do job passaram e só o Render
  falhou. A conferência da T034 confirmou que cada variável existia, não o valor de cada uma.
- **Correção:** a pessoa responsável colou a conexão direta do Neon na variável no painel do
  Render (só "Save", sem deploy pelo painel) e o job `deploy` foi executado de novo (tentativa 2,
  em 2026-12-11): "No migrations to apply.", collation conferida, gancho aceito às 00:09:53 e
  fumaça verde às 00:11:09 com o SHA `db53beb`. Nenhum código mudou. A mensagem de erro do
  `config/env.py` não repetiu o valor recebido, como o contrato pede, então nada vazou no log.
- **Como evitar:** em toda lista de variáveis para colar num painel, separar o valor da
  descrição (uma coluna "Valor a colar", só com o texto literal ou "cole aqui a conexão direta
  do Neon", e outra "O que é"), e terminar com uma conferência de cada valor no painel antes do
  primeiro deploy: para segredos, só o começo (`postgresql://`) e o fim (`?sslmode=require`),
  sem copiar o valor para nenhum outro lugar. Um passo do job `deploy` que conferisse a variável
  do Render não ajuda: o job não lê as variáveis do Render.
- **Origem:** Claude Code (formato da lista da T034) e pessoa responsável (valor colado),
  encontrado pela fumaça do job `deploy` e pelos logs do Render

### E-027 — `X-Forwarded-For` do Render não traz o endereço de quem chama
- **Data / spec:** 2026-12-11 · 005
- **Sintoma:** no quickstart C16 (T036), 6 pedidos de token com senha errada, cada um com um
  `X-Forwarded-For: 203.0.113.<n>` diferente, deram 6 respostas 401; a 6ª deveria ser 429. A
  tabela `cache_limites` no Neon (consulta só de leitura no console) mostrou chaves
  `throttle_auth_token_10.<...>`: três endereços diferentes da rede interna `10.0.0.0/8` do
  Render, nenhum o endereço público da pessoa responsável. Com `THROTTLE_NUM_PROXIES=2` e depois
  `3` (cada troca publicada pelo painel do Render, "Save and deploy", mesmo commit `db53beb`), a
  6ª resposta passou a ser 429, mas a chave das duas vezes foi `127.0.0.1`: um balde só para
  todas as pessoas.
- **Causa raiz:** o `X-Forwarded-For` que chega ao gunicorn tem só intermediários do próprio
  Render (o penúltimo `127.0.0.1`, o último um `10.x` que varia entre pedidos); o endereço de
  quem chama não aparece em nenhuma posição. O DRF identifica o cliente pelo item
  `NUM_PROXIES` contado da direita (ou pelo primeiro, se a lista for mais curta), então nenhum
  valor de `THROTTLE_NUM_PROXIES` chega ao endereço real. A R6 e o ADR 0028 supunham um proxy que
  acrescenta o endereço de quem chama ao cabeçalho, como o teste
  `test_com_um_proxy_usa_o_ultimo_endereco_do_x_forwarded_for` simula; a documentação pública do
  Render não diz o formato. Nada no projeto altera o cabeçalho.
- **Correção:** `THROTTLE_NUM_PROXIES` voltou a `1` no painel do Render, o menor dos males
  medidos: com `1`, cada intermediário `10.x` tem o seu balde (o limite de 5 tentativas por
  minuto vale por intermediário, não por pessoa, e quem passa pelo mesmo intermediário divide o
  balde); com `2` ou `3`, um balde só para todo mundo (5 senhas erradas de qualquer pessoa
  bloqueariam o login de todas por 1 min, e as rotas sem login dividiriam 60 pedidos por hora).
  Inventar `X-Forwarded-For` não fura o limite com nenhum desses valores. A identificação do
  endereço real fica para a M-030 (mudança de código, fora do plano da spec 005). Nenhum código
  mudou.
- **Como evitar:** conferir o limite pela **chave gravada** (tabela `cache_limites`, só
  leitura), e não só pelo 429: o 429 aparece também quando todos dividem um balde. A regra do
  quickstart C16 ("falhou o primeiro teste: diminuir") supõe que o endereço real esteja no
  cabeçalho; aqui ele não estava, e aumentar o valor piorou. Antes de escolher o valor numa
  plataforma nova, descobrir onde ela entrega o endereço de quem chama.
- **Origem:** ambiente (formato do cabeçalho no Render) e Claude Code (suposição da R6),
  encontrado no quickstart C16 da T036

### E-028 — Conexão de produção do Neon colada no chat com o agente
- **Data / spec:** 2026-12-11 · 005
- **Sintoma:** no quickstart C21 (T036), para o agente montar o comando do `nslookup`, a
  conexão direta do Neon (com usuário e senha do papel da aplicação) foi colada inteira no chat.
- **Causa raiz:** o passo pedia só o nome do servidor (o trecho entre `@` e `/`), mas a
  instrução exigia recortar a conexão à mão, no fim de uma sessão longa. O agente não usou o
  valor e não o repetiu em arquivo, commit ou log.
- **Correção:** a senha foi trocada logo depois, como manda a seção "Segredo exposto por engano"
  do `docs/ROLLBACK.md`: "Reset password" do papel no console do Neon, conexão nova na
  `DATABASE_URL` do Render ("Save and deploy") e no segredo do ambiente `producao` do GitHub
  (`gh secret set DATABASE_URL --env producao`, valor colado sem eco). A troca serviu também de
  medida do C21: 5 respostas 503 em 0,27 a 0,60 s, o Render tirou a instância do tráfego 13 s
  depois (502) e o deploy com a senha nova voltou a 200 cerca de 3,5 min depois da troca. A
  senha exposta não vale mais.
- **Como evitar:** nunca pedir à pessoa que recorte um segredo para extrair uma parte; quando o
  dado não for indispensável (aqui, a contagem de endereços), pular o passo. Para comandos que
  precisam de um pedaço da conexão, ler a conexão inteira sem eco (`read -rs`) e extrair o
  pedaço dentro do próprio comando.
- **Origem:** pessoa responsável (colagem) e Claude Code (instrução que pedia o recorte),
  encontrado na hora pelo agente

### E-029 — Carteira e consulta aceitavam um número no lugar do UUID
- **Data / spec:** 2026-12-12 · 006
- **Sintoma:** na T023, um teste com `"carteira": 123` no `POST /api/v1/contas-recebimento/`
  respondeu 201 e gravou a carteira `00000000-0000-0000-0000-00000000007b`, que ninguém informou.
- **Causa raiz:** o `UUIDField` do DRF aceita um inteiro e o converte em UUID
  (`uuid.UUID(int=...)`). Para a carteira, isso grava um destino de dinheiro inventado; o
  contrato pede texto no formato UUID.
- **Correção:** `UUIDEmTextoField` em `apps/pagamentos/serializers.py`, que recusa o que não é
  texto com a mesma mensagem do formato inválido, usado na `carteira` e na `consulta` do pedido de
  cobrança (commit `028d781`, junto da rota, antes de qualquer commit com o defeito).
- **Como evitar:** `test_carteira_fora_do_formato_400` (`test_contas.py`) inclui o número `123`
  entre os valores recusados. Nas specs 001 a 004 o
  mesmo campo do DRF existe, mas lá um UUID inventado só vira "não encontrado"; nada mudou nelas
  (SC-009).
- **Origem:** Claude Code, encontrado pelo próprio teste

### E-030 — Pagamento de cobrança vencida já substituída derrubava o webhook com 500
- **Data / spec:** 2026-12-14 · 006
- **Sintoma:** com uma cobrança `vencida` e outra `pendente` na mesma consulta, o
  `PAYMENT_RECEIVED` da vencida respondia 500 (`IntegrityError` da restrição
  `cobranca_uma_ativa_por_consulta`). A Asaas repete o aviso, que falha de novo, e depois de 15
  falhas seguidas interrompe a fila: nenhuma cobrança receberia mais atualização.
- **Causa raiz:** duas regras da spec se chocam. Nova cobrança é aceita quando a anterior está
  `vencida` (FR-002), e `vencida` → `paga` é transição permitida (FR-016). A segunda cobrança ativa
  na mesma consulta esbarra na restrição do banco, e `aplicar_evento` não tratava o erro.
- **Correção:** `_gravar_transicao` em `apps/pagamentos/services.py` grava a transição dentro de
  um `atomic` próprio; a violação dessa restrição (e só dela) vira o resultado `conflito`: a
  cobrança não muda, a resposta é 200 e o log sai como aviso (`WARNING`), com o id da cobrança.
  O estorno do pagamento repetido é feito no painel da Asaas (`docs/ASAAS.md`); a reconciliação
  automática fica na M-040.
- **Como evitar:** `test_vencida_paga_com_outra_cobranca_ativa_devolve_conflito_sem_mudar`
  (`test_services.py`) e `test_vencida_paga_com_outra_cobranca_ativa_200_sem_mudanca`
  (`test_webhook.py`), que falhavam antes da correção. Ao combinar uma regra de criação com uma
  transição do webhook, conferir as restrições do banco nos dois caminhos.
- **Origem:** Claude Code, `/code-review` do PR #9

### E-031 — A espera pela trava consumia o prazo de 10 s da Asaas
- **Data / spec:** 2026-12-14 · 006
- **Sintoma:** no sandbox, um pedido de criar ou cancelar cobrança que esperava a trava de outro
  pedido (até 10 s) chegava à primeira chamada à Asaas com o prazo já gasto e recebia 502 sem
  chamar a Asaas.
- **Causa raiz:** `criar_cobranca` e `cancelar_cobranca` chamavam `obter_gateway()` antes de
  `transaction.atomic()` e da trava; o `GatewayAsaasSandbox` marca o início do prazo ao ser
  criado. É o mesmo tipo de erro do E-018, que já tinha levado o relógio para depois da trava,
  mas não o gateway.
- **Correção:** as duas funções criam o gateway dentro da transação, depois da trava (e, no
  criar, depois de ler o relógio). Sem efeito no mock, que não tem prazo.
- **Como evitar:** `GatewayDepoisDaTravaTests` (`test_services.py`) confere a ordem trava →
  gateway nas duas funções; os dois testes falhavam antes da correção. Tudo que mede tempo começa
  depois da última espera.
- **Origem:** Claude Code, `/code-review` do PR #9

### E-032 — Teste do 502 falhava quando o `request_id` continha "400"
- **Data / spec:** 2026-12-14 · 006
- **Sintoma:** na suíte inteira antes do push das correções da revisão do PR #9,
  `test_falha_recusa_e_tempo_esgotado_502_sem_gravar` (`test_criar_cobranca.py`) falhou com
  `'400' unexpectedly found`; rodado de novo sozinho, passou. O `request_id` daquela execução era
  `14000cd5-...`.
- **Causa raiz:** o teste procurava os termos proibidos (`asaas`, `pay_`, `cus_`, o status `400`
  da Asaas e o nome da exceção) no corpo inteiro da resposta, que inclui o `request_id`, um UUID
  aleatório. Um UUID contém `400` em cerca de 0,7% das execuções. O defeito era do teste, não da
  API (commit `a91b058`).
- **Correção:** o teste procura os termos no envelope com o `request_id` zerado; `code`,
  `message` e `details` continuam conferidos, então nenhuma verificação foi afrouxada.
- **Como evitar:** ao procurar números ou trechos curtos numa resposta, excluir os campos
  gerados ao acaso (ids, `request_id`, datas).
- **Origem:** Claude Code, suíte inteira antes do push

### E-033 — Arquitetura contava quatro rotas sem token e listava seis
- **Data / spec:** 2026-12-14 · 007
- **Sintoma:** no `/speckit-converge` da 007, `docs/ARQUITETURA.md` ("Caminho de uma
  requisição") dizia "Quatro rotas não exigem token" e, na mesma frase, listava seis: obtenção e
  renovação do token, health, schema, Swagger UI e o webhook da Asaas.
- **Causa raiz:** o texto contou grupos (token, health, documentação, webhook) em vez de rotas;
  a conferência da T018 checou as apps e os middlewares, mas não essa contagem.
- **Correção:** "Seis rotas", conferidas em `apps/core/urls.py`, `config/urls.py` e
  `apps/pagamentos/urls.py`.
- **Como evitar:** número escrito em documentação é contado na fonte, não na lista ao lado.
- **Origem:** Claude Code (texto da 007), encontrado pelo Claude Code no `/speckit-converge`

### E-034 — Documentação da 007 afirmava fatos que o código e o ROLLBACK não sustentam
- **Data / spec:** 2026-12-17 · 007
- **Sintoma:** o `/code-review high` do PR #11 achou 10 pontos nos textos da 007. Em
  `docs/ARQUITETURA.md`: "a `core` não depende de nenhuma app" (o comando `conferir_banco` lê
  `Profissional`), dependências entre apps incompletas, toda app com `models.py` e
  `services.py` (a `core` não tem), cobrança com "no máximo 10 s no total" (a M-039 diz que não),
  remoção da órfã omitida, o resultado `conflito` do webhook (E-030) omitido e o 401 sem token
  atribuído à autenticação (vem da permissão). No `README.md`: as 104 chamadas do ensaio de
  rollback lidas como feitas nos 44 s da troca, `APITestCase` descrito como "chamadas HTTP de
  verdade", 401 em "todo endpoint", exclusão recusada só por "consulta futura" (a regra inclui a
  consulta em andamento) e duas lacunas fora da lista LGPD (a branch `_old_` do Neon e os
  clientes na Asaas, M-036). No handoff da 007, a nota da T019 dizia "sem E-033".
- **Causa raiz:** a T018 conferiu números e links na fonte, mas não as afirmações sobre
  comportamento (o que o código faz, quem importa quem, o que um teste exercita); e frases
  resumidas de fontes mais longas (ROLLBACK, M-039, ADR 0018) perderam a ressalva.
- **Correção:** um commit por assunto na branch `007-entrega`, antes do merge do PR #11, com cada
  afirmação conferida no código (`apps/*/services.py`, `apps/pagamentos/gateway/asaas.py`,
  imports entre apps) e no `docs/ROLLBACK.md`.
- **Como evitar:** frase que descreve comportamento é conferida no código, não só no texto de
  outro documento; ao resumir uma fonte, manter a ressalva dela.
- **Origem:** Claude Code (textos da 007), encontrado pelo Claude Code no `/code-review` do PR #11

### E-035 — Exemplo do webhook no README respondia 401 num clone limpo
- **Data / spec:** 2026-12-17 · 007 (passo 2 de "Depois da 007-entrega" do `docs/ROADMAP.md`)
- **Sintoma:** na verificação como quem avalia, num clone novo com `cp .env.example .env`, o
  exemplo da seção "Webhook da Asaas" do README respondeu 401 `authentication_failed`, e o
  comentário do exemplo promete `200 {"recebido": true}`. O `.env.example` traz
  `ASAAS_WEBHOOK_TOKEN` comentado, e o `grep` do exemplo lia um token vazio.
- **Causa raiz:** o passo de gerar o token e recriar o contêiner estava só no `docs/ASAAS.md`
  (ciclo completo, passo 1); o exemplo do README foi resumido a partir dele sem esse passo. As
  conferências da 006 e da 007 rodaram com um `.env` que já tinha o token.
- **Correção:** o README ganhou, antes do exemplo, o comando que gera o token e grava no `.env`
  sem exibi-lo, e o `docker compose up -d web` que recria o contêiner. Conferido no clone: com o
  token, o webhook respondeu 200, a cobrança passou a `paga` e o evento repetido respondeu 200.
- **Como evitar:** exemplo de README é conferido num clone limpo, só com o `.env.example`, não
  no `.env` de quem desenvolve.
- **Origem:** Claude Code (texto do README na 006), encontrado pelo Claude Code na verificação
  como quem avalia

### Desvios do `tasks.md` na spec 002
1. **Contrato `texto.md`:** citava "Este campo não pode ser em branco." como a mensagem do DRF
   para campo vazio, mas a tradução pt-BR do DRF 3.18 é "Este campo pode não estar em branco."
   (conferida no pacote instalado). O teste da T010 confere o código `blank`, não o texto; a
   citação foi corrigida no contrato na T032.
2. **T003:** `env_origins` também exige que a origem seja exatamente `esquema://host[:porta]`,
   recusando `https://x.org?` e `https://x.org#`, que o `urlsplit` deixaria passar.
3. **T013, T014, T018 e T024:** contornos de falso positivo do Ruff (E-011).
4. **T020:** o helper que importa settings com ambiente controlado saiu de
   `test_configuracao.py` para `apps/core/tests/utils.py` (`importar_settings`) já na T020; a
   T024, que previa essa mudança, só o reutiliza.
5. **T024:** os testes de redirecionamento ligam as opções de HTTPS lidas do próprio
   `config.settings.production` (importado com ambiente controlado), em vez de repetir os valores
   num `override_settings`; assim testam a configuração real de produção.

### Desvios do `tasks.md` na spec 003
1. **T004:** o teste existente `test_apiexception_fora_da_tabela_usa_default_code_e_mensagem_generica`
   usava `conflict` como exemplo de código fora da tabela de mensagens; com `conflict` na tabela,
   ele passou a usar `codigo_fora_da_tabela`, mantendo o que testa.
2. **T007:** dois testes extras (`test_criar_sem_conflito_grava_ativo` e
   `test_atualizar_quando_o_banco_recusa_converte_em_conflict_error`).
3. **T008:** CEP e telefone validados com `[0-9]` em vez de `\d`: em Python, `\d` aceita dígitos
   de outros alfabetos (`٠١٢٣٤٥٦٧` passaria como CEP). Testes extras: CEP com dígitos arábicos,
   e-mail acima de 254 caracteres, profissão enviada pelo rótulo (`Nutrição`) e telefone com 10 e
   11 dígitos aceito.
4. **T012:** o `FiltroProfissionais` só age na ação `list`. O `get_object` do DRF também passa
   pelos `filter_backends`, e sem isso `GET /profissionais/<id>/?uf=XX` responderia 400 em vez de
   ignorar o parâmetro (teste `test_parametros_da_lista_sao_ignorados_no_detalhe`). Testes
   extras: `page_size` inválido, `page=0`, `cidade` não casa por parte, `cidade` e `q` acima do
   tamanho e parâmetro desconhecido ignorado. No teste de ordem, `ana` vem antes de `Ana` pela
   própria collation ICU (determinística: minúscula antes de maiúscula no 3º nível), e não pelo
   desempate por `id` que a tarefa previa; a ordem esperada é a mesma do contrato.
5. **T017:** a captura de logs inclui também `django.request`, que tem `propagate: False` nas
   settings e não chegaria ao logger `django`.
6. **T019:** o `AGENTS.md` passou a citar `services.py` e `filtros.py` de `apps/profissionais/`.

### Desvios do `tasks.md` na spec 004
1. **T004:** índice `consulta_prof_inicio_idx` em vez de `consulta_profissional_inicio_idx`,
   que passa do limite de 30 caracteres do Django (E-015). O `data-model.md` foi corrigido.
2. **T004:** em `apps/consultas/tests/utils.py`, `dados_validos` recebe a pessoa profissional como
   parâmetro só posicional (`dados_validos(profissional, /, **sobrescritos)`), senão
   `dados_validos(p, profissional="abc")` colide com a chave `profissional` do corpo; e um helper
   extra, `amanha_as(hora, minuto=0, dias=1)`, monta horários no fuso de Brasília.
3. **T009:** o teste de início no passado usa o nome do AGENTS.md
   (`test_cria_consulta_no_passado_retorna_400`). O nome
   `test_agendar_para_profissional_inexistente_inativo_ou_fora_do_formato_retorna_400_com_a_mesma_mensagem`
   passa de 100 caracteres na linha; leva `# noqa: E501` com a justificativa no comentário.
4. **T013:** a releitura travada da consulta virou o helper `_travar_consulta`, usado também pelo
   `cancelar_consulta` da T015.
5. **Testes extras**: T006 (nome só com espaços, `profissional` vazio), T009 (corpo JSON que não é
   objeto; token inválido com `token_not_valid`), T012 (`page=abc` e `page=0`; `ordering` com um
   termo inválido entre válidos; `inicio_ate=` e `ordering=` vazios), T013
   (`test_remarcar_para_outra_profissional_grava_a_troca`,
   `test_remarcar_para_o_passado_levanta_validation_error`), T015
   (`test_cancelar_inexistente_levanta_not_found`) e T016
   (`test_cancelar_a_consulta_destrava_a_exclusao`, o teste independente da US6).
6. **T024:** o contrato `consultas.md` citava "Certifique-se de que este valor seja maior ou igual
   a 15." para duração fora da faixa, mas a tradução pt-BR do DRF 3.18.3 escreve "Certifque-se"
   (visto na resposta da API no quickstart). Os testes conferem o campo em `details`, não o texto;
   a citação foi corrigida no contrato.

### Desvios do `tasks.md` na spec 005
1. **Fase 6, opção (b)**: a pessoa responsável escolheu fazer o primeiro deploy **depois do
   merge**, pelo job `deploy` da `main`. T033 (Neon: PostgreSQL 17.12, `pt-BR-x-icu` presente,
   região `aws-us-east-1`) e T034 (Render com Auto-Deploy Off e Health Check Path
   `/api/v1/health/`; ambiente `producao` no GitHub) foram feitas antes do PR. T035 a T037
   (primeiro deploy, medições e valores nos documentos) ficam para depois do merge, e os valores
   que só existem em produção estão marcados "a medir no primeiro deploy pela main" no README, no
   `docs/ROLLBACK.md` e nos ADRs 0026 a 0029.
2. **Deploy automático do Render ao criar o serviço**: mesmo com Auto-Deploy Off, o Render fez um
   primeiro deploy sozinho, com a `main` de então (código da 004). Ele falhou como esperado: o
   `production.py` da 004 exige as `POSTGRES_*`, que não existem no Render, e parou antes do
   `wait_for_db` e do `migrate` do entrypoint antigo; nenhuma conexão com o Neon, nenhuma tabela
   criada. O serviço fica "Deploy failed" até o primeiro deploy pela `main`. Não acrescentar
   `POSTGRES_*` no Render nem usar "Manual Deploy" antes do merge (o entrypoint da 004 migraria
   a partir da imagem, contra o FR-006).
3. **T025 corrigida depois (E-023)**: `conferir_banco` captura só `ProgrammingError`, não
   `DatabaseError` como a tarefa descrevia; a falha de conexão sai com o próprio erro.
4. **T005**: o teste de guarda da 002 (`ROTAS_PUBLICAS` em `test_autenticacao.py`) ganhou `schema`
   e `docs` e foi renomeado para `test_so_as_rotas_previstas_na_p3_sao_publicas`, no mesmo commit
   de `config/urls.py` (E-021; segunda exceção autorizada à separação de arquivos compartilhados,
   além da T015).
5. **T006**: `SemParametrosLangEVersionMixin` nas duas views de documentação (E-022). O plan
   previa o lugar para isso se o teste mostrasse reflexo; o teste mostrou.
6. **T007**: `details` do `ErroEnvelope` é `DictField(allow_null=True)` (o contrato diz "objeto ou
   null"), não o `JSONField` da tarefa. O suporte ao simplejwt do drf-spectacular não reconhece
   subclasses, então as rotas de token declaram pedido e 200 com `TokenObtidoSerializer` e
   `TokenRenovadoSerializer` (`apps/core/schema.py`).
7. **Antes da T011** (`cf4e698`): `ENUM_NAME_OVERRIDES = {"EstadoDaSaudeEnum": ["ok",
   "unavailable"]}`, porque `status` e `database` do health geravam aviso de nome duplicado.
   Respostas de erro escritas à mão (409, 400 de filtro) declaram também a de sucesso, porque
   `responses` em dicionário substitui todas as respostas da ação.
8. **T013**: `env_database_url` também decodifica o nome do banco e aceita usuário ausente;
   porta não numérica ou fora da faixa vira a mensagem do contrato com `from None`, para a
   mensagem original (que pode ter partes da URL) não ir junto.
9. **T028**: passo "Host de produção" que deriva `DJANGO_ALLOWED_HOSTS` de `vars.PRODUCAO_URL` e
   falha sem ela; a `DATABASE_URL` entra só nos três passos de Django, não no job inteiro; a
   fumaça exige HTTP 200 além de `version` e `environment` (o 503 do health tem o mesmo corpo);
   cache do Poetry com chave própria (`poetry-main-...`), porque o job instala só as dependências
   de execução.
10. **T029**: os nomes das telas do Render e do Neon no `docs/ROLLBACK.md` ("Events", "Settings →
    Deploy Hook", "Restore") vêm da documentação pública; a research R12 fala em "página
    Deploys". Conferir no ensaio (T036) e corrigir o texto se a tela tiver outro nome.

Achados do analyze que entraram no plan e na spec antes do implement (não são desvio): as views
próprias de documentação com erros no envelope (armadilha 6, I1) e o ajuste dos testes da lista de
variáveis de produção na T015 (I2, FR-034).

### Desvios do `tasks.md` na spec 006
1. **Log do webhook só no serviço** (T026, decisão da pessoa responsável): a view não grava um
   log próprio; vale a linha de `aplicar_evento` em `api.pagamentos`
   (`evento_webhook evento=<id ou -> tipo=<tipo> cobranca=<id, desconhecida ou -> resultado=<...>`).
   O log de acesso da 002 já registra o status, e as falhas de token saem em `api.auth`.
2. **Resultado `desconhecida` no log do evento**: o contrato (`webhook-asaas.md`) lista
   `aplicado` e `ignorado` como resultados e `desconhecida` só como cobrança; o serviço devolve e
   registra também `resultado=desconhecida`, para separar no log um evento de cobrança
   inexistente de uma transição ignorada. Sem dado pessoal; a resposta continua 200.
3. **Mensagem própria do corpo sem identificador**: o contrato só diz 400 `validation_error`; a
   API responde `Informe payment.id ou payment.externalReference.` em
   `details.payment.non_field_errors` (constante `MENSAGEM_PAGAMENTO_SEM_IDENTIFICADOR`).
4. **Campo desconhecido → 400** nas rotas de cobranças e contas (`Campo não permitido: <nome>.`,
   em `non_field_errors`, como o contrato pede). O `tasks.md` dizia "como na 004", mas a 004
   ignora campos desconhecidos; valeu o contrato. Campos só de leitura (`id`, `criado_em`...) são
   aceitos e ignorados, para o `PUT` aceitar de volta o que o `GET` devolveu.
5. **Mensagens que o contrato não fixava**: filtro de situação inválida → `Situação inválida. Use
   pendente, paga, vencida, cancelada ou estornada.`; `forma_pagamento` vazia ou nula recebe a
   mesma mensagem da forma inválida.
6. **Schema**: as docstrings dos serializers viram a descrição dos componentes, então ficaram
   escritas para quem lê a documentação (notas internas em comentário); as listas não têm exemplo,
   porque o drf-spectacular embrulharia o exemplo na paginação com um endereço de exemplo do DRF.
   Lacuna conhecida: o `PUT` de conta mostra `profissional` como obrigatório (M-038).
7. **T042, fora do `tasks.md` original**: o comentário acima de `ROTAS_PUBLICAS` em
   `apps/core/tests/test_autenticacao.py` passou a citar o webhook, com autorização da pessoa
   responsável (só o comentário; as mudanças autorizadas pelo FR-031 foram a própria lista, na
   T026, e a contagem de operações protegidas, de 12 para 21).
8. **Detalhes do gateway do sandbox**: valores vão como número JSON com 2 casas; o id do `DELETE`
   passa por `urllib.parse.quote`; 3xx não seguido, `OSError` e `http.client.HTTPException` viram
   `GatewayIndisponivel`; o `__repr__` do gateway não mostra a chave; `GatewayError` descarta
   qualquer argumento, para nenhum texto da Asaas chegar ao envelope.

**Conferência do compose com `$` (T004, 2026-12-11)**: com o `docker compose` v2.39.2 e só chave
fictícia, uma linha sem aspas ou com aspas duplas entregou a chave **vazia** ao contêiner (com
aviso de variável não definida); com aspas simples, o compose tirou um par de aspas e manteve o
`$`. O `load_env_file` passou a fazer o mesmo (T007), e o `docs/ASAAS.md` manda escrever
`ASAAS_API_KEY='...'`. Tabela completa em `specs/006-asaas-mock/research.md`, R4, "Conferência".
As regras do teste que procura chave e token no repositório estão no ADR 0037.

## Melhorias propostas

| ID | Melhoria | Motivo | Esforço (P/M/G) | Prioridade |
| --- | --- | --- | --- | --- |
| M-001 | Revogação de refresh token (blacklist) | Logout real e resposta a vazamento | P | Alta |
| M-002 | Duração de consulta com bloqueio de sobreposição | Hoje só o mesmo horário exato é bloqueado | M | **Resolvida na 004**: duração de 15 a 240 min (padrão 50), intervalos `[inicio, fim)` da mesma pessoa profissional não se cruzam (409), garantido por trava na linha da pessoa profissional (ADRs 0020 e 0021) |
| M-003 | `statement_timeout` por conexão no health | Um banco que aceita a conexão mas não responde não é limitado pelo `connect_timeout` de 3 s e pode prender o health até o `--timeout 30` do gunicorn (risco aceito no ADR 0006) | P | Média |
| M-004 | Schema OpenAPI cobrindo o health e as respostas de erro da 001 | Pendência da spec 005 (constituição P7, seção Vigência); até lá o contrato vive em `specs/001-fundacao/contracts/` | P | **Resolvida na 005**: schema gerado pelo drf-spectacular com o health (200 e 503 com o corpo de saúde) e o envelope de erro em cada operação pela `AutoSchemaLacrei` (ADR 0031) |
| M-005 | Tirar as migrations do entrypoint do contêiner | Com mais de uma instância subindo junto, duas podem migrar ao mesmo tempo; pendência da 005 (ADR 0007) | P | **Resolvida na 005**: o entrypoint só migra com `RUN_MIGRATIONS_ON_START=true` (o compose liga); em produção, o job `deploy` da CI migra uma vez por deploy, antes do gancho do Render (ADR 0026) |
| M-006 | Log de erro inesperado sem a mensagem da exceção | O traceback em `api.errors` (e em `django.request`) inclui a mensagem da exceção, que pode trazer valores de linhas do banco (ex.: `IntegrityError` com e-mail). Na 001 não há dado pessoal, mas a regra de logs sem dados pessoais precisa cobrir isso; pendência da 002 (logs) | P | **Resolvida na 002**: `JsonFormatter` (T005) registra só tipo, pilha e causas, sem a mensagem (ADR 0014) |
| M-007 | Cache compartilhado para os limites de requisição e `THROTTLE_NUM_PROXIES` da plataforma | Com contagem em memória, o limite efetivo é multiplicado pelo número de workers e instâncias e zera ao reiniciar; atrás do proxy, `0` contaria todos como o IP do proxy (ADR 0013) | P | **Resolvida na 005**: contagem em cache no banco (`DatabaseCache`, tabela `cache_limites`) em produção e `THROTTLE_NUM_PROXIES` medido no Render (ADR 0028). **Parcial**: a contagem compartilhada funciona (sobrevive a deploy e vale para os 2 workers), mas o `X-Forwarded-For` do Render não traz o endereço de quem chama (E-027); `THROTTLE_NUM_PROXIES=1` conta por intermediário do Render. Continua na M-030 |
| M-008 | Retirar a exceção do health no redirecionamento para HTTPS | O health responde por HTTP puro em produção só porque ainda não se conhece a plataforma; confirmar as verificações internas e retirar (ADR 0015) | P | **Resolvida na 005**, decidido **manter** a exceção: a verificação de saúde do Render conta 3xx como saudável, e sem a exceção uma versão sem banco entraria no tráfego (ADR 0029) |
| M-009 | Schema OpenAPI das rotas de token e das respostas 401 e 429 | Constituição P7, seção Vigência: vale a partir da 005; até lá o contrato vive em `specs/002-seguranca-auth-logs/contracts/` | P | **Resolvida na 005**: rotas de token sem segurança, com 400, 401, 415 e 429 no envelope (ADR 0031) |
| M-010 | Confirmar a collation ICU `pt-BR-x-icu` no PostgreSQL de produção (Neon) | A lista de profissionais ordena com `Collate(..., "pt-BR-x-icu")`; sem ICU a consulta falha (ADR 0019) | P | **Resolvida na 005**: `pt-BR-x-icu` presente no Neon (PostgreSQL 17.12), conferida também a cada deploy pelo comando `conferir_banco` (ADR 0026) |
| M-011 | Schema OpenAPI das rotas de profissionais e do 409 `conflict` | Constituição P7, seção Vigência: vale a partir da 005, junto de M-004 e M-009; até lá o contrato vive em `specs/003-profissionais/contracts/` | P | **Resolvida na 005**: rotas de profissionais com filtros, 400 de parâmetro repetido e os motivos do 409 (ADR 0031) |
| M-012 | Política de retenção dos cadastros inativos de profissionais | A exclusão lógica guarda nome social, endereço e contato de quem saiu sem prazo (P5, LGPD); por exemplo, anonimizar contato e endereço depois de N anos sem consulta (ADR 0018) | M | Média |
| M-013 | Busca e filtro de cidade sem diferença de acentos | Hoje `Sao Paulo` não encontra `São Paulo`; exigiria a extensão `unaccent` ou uma collation não determinística (ADR 0019); só se for pedido | P | Baixa |
| M-014 | Restrição de exclusão no banco contra sobreposição de consultas | Segunda garantia, além da trava do serviço: `ExclusionConstraint` com `tstzrange(inicio, fim)` e a extensão `btree_gist`, só para consultas agendadas; pegaria uma gravação feita fora do serviço (shell, migration de dados). Exige `django.contrib.postgres` e habilitar a extensão por migration (ADR 0021) | M | Média |
| M-015 | Política de retenção dos dados de consultas antigas | A consulta guarda o nome social da pessoa atendida sem prazo (P5, LGPD); por exemplo, anonimizar o nome depois de N anos, junto da M-012 (ADR 0020) | M | Média |
| M-016 | Schema OpenAPI das rotas de consultas e dos motivos do 409 | Constituição P7, seção Vigência: vale a partir da 005, junto de M-004, M-009 e M-011; até lá o contrato vive em `specs/004-consultas/contracts/` | P | **Resolvida na 005**: rotas de consultas com filtros, 400 de parâmetro repetido e os motivos do 409 por operação (ADR 0031) |
| M-017 | Mensagem geral do 409 `conflict` mais genérica | "Os dados informados conflitam com um cadastro existente." soa estranha num `DELETE` de consulta cancelada ou de profissional com consulta, que não envia dados; o motivo certo já vai em `details`. Ex.: "A operação conflita com o estado atual do registro." (achado T1 do `/speckit-analyze` da 004) | P | Baixa |
| M-018 | `PUT` com o mesmo `inicio` não conferir a janela | O `PUT` sempre envia `inicio`, então corrigir só o nome de uma consulta a menos de 1 min do início dá 400 pela janela; o `PATCH` só com o nome passa. Não corrigido na revisão do PR #5 porque o contrato (`contracts/consultas.md`) diz que a janela é conferida "quando `inicio` é enviado"; mudar para "quando `inicio` muda" altera o contrato | P | **Resolvida na 004** (revisão do PR #5): a janela só é conferida quando o início ou a pessoa profissional muda (ADR 0024, E-019) |
| M-019 | Recusar parâmetro de lista repetido | `?situacao=agendada&situacao=cancelada` usa só o último valor e responde 200, sem aviso; vale para consultas e profissionais. Recusar com 400 seria comportamento novo, fora da spec e dos contratos; não corrigido na revisão do PR #5 | P | **Resolvida na 004** (revisão do PR #5): repetido responde 400 nas duas listas, pela função `validar_parametros_da_lista` de `apps/core/parametros.py` (ADR 0025) |
| M-020 | Ignorar parâmetro de lista só com espaços | `?ordering=%20` (ou `situacao`, `profissional`) responde 400, enquanto `?ordering=` é ignorado; o contrato fala de parâmetro vazio, e espaço não é vazio. Harmonizar com a lista de profissionais na mesma mudança; não corrigido na revisão do PR #5 | P | **Resolvida na 004** (revisão do PR #5): vazio ou só com espaços é ignorado nas duas listas (ADR 0025) |
| M-021 | Alinhar o AGENTS.md com os testes de serviço de momento fixo | O AGENTS.md pede datas relativas a `timezone.now()`, mas os testes de serviço da 004 usam `AGORA` fixo (10/03/2030), como decidido no `research.md` R3. Todas as chamadas recebem `AGORA`, então não há bomba-relógio. Não corrigido na revisão do PR #5: é decisão do plano; basta citar a exceção no AGENTS.md ou derivar `AGORA` de `timezone.now()` | P | **Resolvida na 004** (revisão do PR #5): `AGORA` passou a ser `timezone.now()` arredondado ao minuto, fixo durante a execução; o R3 continua valendo (o serviço recebe `agora`) |
| M-022 | Swagger UI servida pela própria API, sem script de terceiro | Hoje a página carrega a Swagger UI do jsDelivr (versão fixa 5.33.1); um CDN ou pacote comprometido poderia ler o token colado na página. Servir pelo `drf-spectacular-sidecar` exige `staticfiles`, `collectstatic` na imagem e um servidor de estáticos (`whitenoise`) (ADR 0032) | M | Média |
| M-023 | Limitador de requisições com contagem atômica | Os limites nativos do DRF leem, acrescentam e gravam sem trava: pedidos simultâneos do mesmo cliente podem passar alguns a mais. Um limitador próprio com `UPDATE ... SET n = n + 1` pelo ORM (`F()`) numa tabela própria tornaria a contagem exata também nesse caso (FR-007, ADR 0028) | M | Baixa |
| M-024 | Pooler do Neon e `CONN_MAX_AGE` com mais instâncias ou workers | Hoje a conexão é direta e cada pedido abre uma (`CONN_MAX_AGE = 0`); com 1 instância e 2 workers são no máximo 2 conexões, contra 112 da menor compute do Neon. Com mais instâncias, o pooler exige `DISABLE_SERVER_SIDE_CURSORS` e uma URL direta separada para o `migrate` (ADR 0027) | M | Baixa |
| M-025 | Separar "viva" de "pronta" no health | Com o banco fora por mais de 15 s, o Render tira a instância do tráfego, e depois de 60 s a reinicia, embora o processo esteja bem; o cliente vê a página de erro do Render, não o 503 da API. Uma rota de vida sem banco para a plataforma e o health atual para pessoas e monitores evitaria o reinício (ADR 0029) | M | Média |
| M-026 | Conferências de entrada no início do job `deploy` | O job só confere `PRODUCAO_URL` antes de migrar. (1) Uma `PRODUCAO_URL` com barra no fim viraria `//api/v1/health/`, 404 com `APPEND_SLASH = False`, e a fumaça falharia por tempo esgotado com a produção saudável; (2) sem o segredo `RENDER_DEPLOY_HOOK_URL`, as migrations rodariam no Neon e só o gancho falharia. Tirar a barra final, exigir `https://` e conferir os dois segredos antes de qualquer escrita no banco. Não aplicado na revisão do PR #6: os valores reais foram conferidos na T034, a migration aplicada sem deploy é compatível com o código no ar (FR-006), e mexer no job antes do primeiro deploy real aumentaria o risco (ADR 0026) | P | Baixa |
| M-027 | `DATABASE_URL` exportada no terminal não alcançar testes e migrations por engano | O procedimento da primeira conta (README, `docs/ROLLBACK.md`) exporta a conexão de produção no terminal; quem esquecer o `unset` e rodar `manage.py test` ou `migrate` de outra branch atinge o Neon de produção, porque `base.py` dá precedência à URL em todos os ambientes. Ex.: `test.py` recusar `DATABASE_URL`, ou exigir uma variável explícita para usá-la fora de produção. Não aplicado na revisão do PR #6: muda `config/settings/test.py`, que o plan da 005 não prevê, e o procedimento depende da URL valer em desenvolvimento (ADR 0027) | P | Média |
| M-028 | Limites da descrição do schema lidos das settings | A descrição geral do schema (`SPECTACULAR_SETTINGS`) e o resumo da rota de token escrevem 5/min, 60/hora e 1000/hora fixos, mas as taxas vêm de `THROTTLE_RATE_*`; trocar a taxa no ambiente deixaria a documentação errada. Montar o texto a partir de `DEFAULT_THROTTLE_RATES`. Não aplicado na revisão do PR #6: as taxas de produção são as padrão (ADR 0031) | P | Baixa |
| M-029 | `test_entrypoint.py` sem depender do PyYAML transitivo | O teste importa `yaml`, que só está instalado porque o `drf-spectacular` depende do PyYAML; se essa dependência mudar, o módulo de testes quebra. Conferir o compose por texto ou declarar o PyYAML no grupo de desenvolvimento (com confirmação). Não aplicado na revisão do PR #6 | P | Baixa |
| M-030 | Identificar quem chama pelo endereço real no Render | O `X-Forwarded-For` que chega à API só tem intermediários do Render (`127.0.0.1` e `10.x`), então os limites de requisição contam por intermediário, não por pessoa (E-027): uma pessoa errando a senha 5 vezes bloqueia, por 1 min, o login de quem passa pelo mesmo intermediário, e quem tenta senhas ganha 5 tentativas por minuto por intermediário. Descobrir em produção onde o Render entrega o endereço de quem chama (outro cabeçalho, como `True-Client-IP` ou `CF-Connecting-IP`, conferido sem registrar o valor em log) e usar esse cabeçalho num `get_ident` próprio dos limites, com teste e ADR. Mudança de código fora do plano da spec 005: precisa de decisão da pessoa responsável | M | Alta |
| M-031 | Tabela de eventos do webhook com retenção curta | Hoje a auditoria dos avisos da Asaas é só o log (id do evento, tipo, cobrança, resultado); se for preciso provar o que chegou e quando, uma tabela com o `id` do evento único e limpeza automática (por exemplo, 90 dias) atenderia sem crescer sem limite (ADR 0036) | M | Baixa |
| M-032 | Reconciliação periódica das cobranças `pendente` com a Asaas | Se a fila do webhook ficar interrompida por mais de 14 dias, a Asaas apaga os eventos e a cobrança fica `pendente` na API para sempre. Um comando agendado que consulte na Asaas as pendentes vencidas há mais de N dias corrigiria a situação (ADR 0036) | M | Média |
| M-033 | Conferir a carteira na Asaas no cadastro da conta de recebimento | Hoje uma carteira errada ou da própria conta só aparece como 502 na primeira cobrança (ADR 0038) | P | Média |
| M-034 | Cancelar a cobrança junto com a consulta | Hoje são rotas separadas, e uma cobrança esquecida pode ser paga depois de a consulta ser cancelada (risco aceito no ADR 0039; estorno manual). Muda a resposta do `DELETE` da 004, que passaria a depender da Asaas | M | Média |
| M-035 | Limite de tamanho do corpo JSON nas rotas das specs 001 a 004 | O `DATA_UPLOAD_MAX_MEMORY_SIZE` (2,5 MB) do Django não vale para JSON lido pelo DRF; só o webhook confere o `Content-Length`. As rotas com JWT aceitam corpo de qualquer tamanho (achado H1 do `/speckit-analyze` da 006) | P | Média |
| M-036 | Reaproveitar clientes da Asaas sem guardar o documento | Cada cobrança cria um cliente novo na conta da Lacrei Saúde, porque a API não guarda CPF/CNPJ (ADR 0037). Ex.: guardar o id do cliente da Asaas por consulta ou por pessoa atendida, sem o documento | M | Baixa |
| M-037 | Gateway do sandbox sem seguir redirecionamento | O `urllib.request.urlopen` segue até 10 redirecionamentos e repete os cabeçalhos do pedido, inclusive `access_token` (a chave), mesmo que o destino seja outro servidor. Hoje o endereço é o HTTPS fixo do sandbox e não se espera redirecionamento. Um opener sem `HTTPRedirectHandler` (30x vira `GatewayIndisponivel`, 502), com 2 testes; obrigatório antes de qualquer uso fora do sandbox (ADR 0033) | P | Alta |
| M-038 | `PUT` de conta de recebimento sem `profissional` obrigatório no schema | O drf-spectacular monta o corpo do `PUT` sem instância e marca `profissional` como obrigatório, mas a API aceita o `PUT` sem ele (a descrição da operação diz isso). Um serializer só de documentação para o `PUT` corrigiria o componente | P | Baixa |
| M-039 | Prazo total da Asaas medido por relógio | O `timeout` do `urlopen` vale por operação de rede (conexão e cada leitura): uma resposta enviada aos poucos ou um DNS lento podem passar dos 10 s do FR-008, e o mínimo de 1 s por chamada deixa a última passar até 1 s do prazo (SC-006 pede 502 em até 11 s). Ex.: chamada numa thread com `join(prazo restante)`, ou prazo conferido a cada leitura, com teste de resposta lenta. Achado do `/speckit-converge`; a pessoa responsável decidiu documentar sem mudar código (ADR 0033) | M | Média |
| M-040 | Tratar o pagamento de cobrança vencida já substituída | Hoje o webhook responde 200 sem mudar nada e registra `resultado=conflito` (E-030); a pessoa pode ter pagado duas vezes e o estorno é manual. Ex.: registrar o pagamento na cobrança vencida e cancelar a nova na Asaas, ou impedir nova cobrança enquanto a anterior estiver `vencida` (muda o FR-002) | M | Alta |
| M-041 | Recusar remarcação de consulta com cobrança ativa | A cobrança guarda a carteira e o vencimento da criação; o `PUT`/`PATCH` da 004 aceita trocar a pessoa profissional ou a data, e a divisão iria para a carteira de quem atendia antes (ADR 0035). Ex.: 409 ao trocar profissional ou início com cobrança `pendente` ou `paga`; muda uma regra da 004, então precisa de spec própria. Achado 2 do `/code-review` do PR #9 | M | Alta |
| M-042 | Evento do webhook sem `payment` responder 200 | O contrato diz 200 para "outro tipo de evento" e 400 para corpo sem `payment.id` e `payment.externalReference`; a validação vem antes, então um evento de outro tipo sem `payment` recebe 400 e conta como falha na fila da Asaas. Hoje só chegam os eventos marcados no painel, e os de cobrança sempre trazem `payment` (`docs/ASAAS.md`). Ex.: `payment` opcional e conferido só para os tipos de `TRANSICOES_WEBHOOK`. Achado 4 do `/code-review` do PR #9 | P | Média |
| M-043 | Cancelar na Asaas a cobrança que o banco recusou | Se a restrição de uma cobrança ativa recusar a gravação depois de `criar_cobranca` na Asaas, a API responde 409 e a cobrança remota fica viva, sem registro na API (ADR 0035). Hoje nenhum caminho chega lá sem a trava. Ex.: chamar `cancelar_cobranca` da porta antes do 409, ou registrar o `asaas_id` em log de aviso. Achado 5 do `/code-review` do PR #9 | P | Baixa |
| M-044 | Conferir a situação da órfã antes de removê-la | Uma órfã de tempo esgotado já paga (pelo painel) faz a Asaas recusar a remoção, e toda nova tentativa daquela consulta dá 502 (ADR 0035). Ex.: órfã paga vira a cobrança da consulta, ou um 409 claro. Achado 6 do `/code-review` do PR #9 | P | Baixa |
| M-045 | Staging de verdade | Hoje só existem o ambiente local e a produção ([ADR 0040](adr/0040-producao-unica-sem-staging-com-staging-documentado.md)); as settings de produção já aceitam `APP_ENV=staging`. Passos: (1) branch `staging` do banco no Neon; (2) segundo serviço no Render com a mesma imagem, `APP_ENV=staging`, a `DATABASE_URL` da branch nova e segredos próprios (`DJANGO_SECRET_KEY` diferente); (3) job na CI que publica no staging com o mesmo roteiro do job `deploy` (migrate, `createcachetable`, `conferir_banco`, gancho, health); (4) ambiente `staging` no GitHub com os segredos dele; (5) regra de promoção: só vai à `main` o que passou no staging. Antes, conferir os limites dos planos gratuitos do Render e do Neon. Custo estimado: 1 a 2 dias. Fica para depois pelo prazo da entrega (18/12/2026) e pelo congelamento da `main` durante a avaliação (21 a 31/12/2026) | M | Média |
| M-046 | Autorização por papel e por dono do registro | Hoje a única permissão é `IsAuthenticated` (global): toda conta autenticada lê e altera todos os dados, inclusive agendas e cobranças de qualquer pessoa profissional. Num serviço de saúde, o mínimo seria separar papéis, por exemplo operação (tudo), pessoa profissional (só a própria agenda e as próprias cobranças) e leitura. Ex.: grupos do Django com permissões por ação e querysets filtrados pela conta ligada à pessoa profissional, com testes de 403 e de 404 entre contas. Achado da revisão final antes da entrega (17/12/2026) | G | Alta |

## Dependências adicionadas

| Pacote | Versão | Para quê | Spec |
| --- | --- | --- | --- |
| `django` | `~5.2.20` | Framework exigido pelo desafio; 5.2 é LTS (suporte até abril de 2028) | 001 |
| `djangorestframework` | `~3.18.3` | Exigido pelo desafio; views, handler de exceções e renderização JSON | 001 |
| `psycopg[binary]` | `~3.3.10` | Driver PostgreSQL recomendado pelo Django 5.2; o pacote binário evita compilar a libpq na imagem | 001 |
| `gunicorn` | `~27.0.1` | Servidor WSGI do contêiner; `runserver` não serve para produção (ADR 0008) | 001 |
| `ruff` (dev) | `0.17.6` | Lint e formatação (P1); versão exata porque versões novas mudam a formatação | 001 |
| `coverage` (dev) | `~7.18.0` | Cobertura com `fail_under = 70` (P2) | 001 |
| `djangorestframework-simplejwt` | `~5.5.1` | Autenticação JWT pedida na spec: obter e renovar token, tokens sem estado com expiração, sem tabela nova (ADR 0010). Traz `pyjwt` como dependência transitiva | 002 |
| `django-cors-headers` | `~4.9.0` | CORS com preflight, `Vary: Origin` e cabeçalhos de resposta testados, só para as origens listadas (ADR 0012) | 002 |
| `drf-spectacular` | `~0.30.0` | Gera o schema OpenAPI 3 a partir do código (P7, seção Vigência), serve o schema e a Swagger UI, valida na CI com `--validate --fail-on-warn` e tem suporte próprio ao simplejwt (ADRs 0031 e 0032). Transitivas instaladas: `attrs` 26.1.0, `inflection` 0.6.1, `jsonschema` 4.26.0, `jsonschema-specifications` 2025.9.1, `pyyaml` 6.0.4, `referencing` 0.37.0, `rpds-py` 2026.9.1, `uritemplate` 4.2.0. A lista oficial do 0.30.0 vai até o DRF 3.17; com o 3.18.3, o schema saiu válido antes de qualquer ajuste, com as 7 rotas, 0 avisos e um único erro do gerador (serializer do health, resolvido no `@extend_schema` da `HealthView`) | 005 |

A spec 003 não acrescentou dependência: filtros, ordem e paginação usam só Django e DRF.
`django-filter` foi considerada e descartada (dependência nova para 4 filtros simples, e a ordem
inválida ainda precisaria de 400 próprio; R7 da spec 003 e ADR 0019).

A spec 004 também não acrescentou dependência nem extensão do PostgreSQL: a sobreposição de
consultas é garantida por `select_for_update` do ORM (ADR 0021); `django.contrib.postgres` com
`btree_gist` ficou como melhoria (M-014).

A spec 005 acrescentou só o `drf-spectacular`. Ficaram de fora, de propósito: o
`drf-spectacular-sidecar` e o `whitenoise` (a Swagger UI vem do CDN com versão fixa, M-022), o
`dj-database-url` (leitor próprio de `DATABASE_URL`, ADR 0027) e o Redis (contagem dos limites em
cache no banco, ADR 0028).

A spec 006 não acrescentou dependência: a conversa com a Asaas usa `urllib.request` da
biblioteca padrão (ADR 0033), e os dígitos verificadores de CPF e CNPJ são conferidos por código
próprio em `apps/pagamentos/fields.py`. Ficaram de fora, de propósito: `requests` e `httpx`
(sessão e reenvio automático não pagam a dependência para 4 chamadas), SDKs não oficiais da Asaas,
`django-filter` (como na 003 e na 004) e `validate-docbr`.

## Emendas da constituição

Toda mudança em `.specify/memory/constitution.md` ganha uma linha aqui, como exige a seção
Governance da constituição. Versão semântica: MAJOR remove ou redefine princípio; MINOR adiciona
princípio ou seção ou amplia regra; PATCH só esclarece redação.

| Versão | Data | Mudança | Justificativa |
| --- | --- | --- | --- |
| 1.0.0 | 2026-12-08 | Ratificação: princípios P1–P8, Restrições de Produção, Fluxo de Desenvolvimento e Governance. | Ponto de partida do projeto. |
| 1.1.0 | 2026-12-08 | P4: 503 entra na lista de status semânticos, e o endpoint de saúde com o banco indisponível responde 503 com o próprio corpo de saúde (`status`, `database`, `environment`, `version`), única exceção ao envelope de erro. Nova seção Vigência: `check --deploy` sem alertas vale a partir da spec 002; o schema OpenAPI de P7 vale a partir da spec 005, que documenta também o health e os erros da 001. | A spec 001 decidiu que o health responde 503 com o corpo de saúde, o que a 1.0.0 não permitia (achado C1 do `/speckit-analyze`). As duas regras adiadas dependem de CI de segurança (002) e de ambiente de produção (005), que ainda não existem; a vigência explícita substitui o "adiado por decisão" do plano (achado H1). |
| 1.2.0 | 2026-12-09 | P3: exceção única à sanitização para senhas, que passam por serializer com tamanho máximo, mas não são alteradas nem recusadas pela regra de texto (HTML, caracteres de controle, espaços nas pontas); continuam proibidas em exibição, texto guardado e log. | A spec 002 decidiu nas Clarifications que a senha fica fora da regra de texto, porque remover espaços ou recusar `<` impediria a pessoa de usar a própria senha. Registrar a isenção só em ADR contrariaria a Governance ("nunca ignorando o princípio"): achado D1 (CRITICAL) do `/speckit-analyze` da 002. |

## Uso de IA

O que cada agente fez, as falhas que a IA gerou, como foram corrigidas e onde a pessoa
responsável decidiu diferente estão na seção
[Uso de IA e Refatoração do README](../README.md#uso-de-ia-e-refatoração), com links para os
erros desta página.
