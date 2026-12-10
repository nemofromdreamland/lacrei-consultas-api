# Handoff — spec 002-seguranca-auth-logs

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10 01:25 UTC
- **Branch e último commit:** `002-seguranca-auth-logs` · `b74037a docs(decisoes): dependências,
  erros e melhorias da spec 002; M-006 resolvida` (mais o commit deste handoff). Nada enviado ao
  remoto ainda.
- **Concluído (IDs de tasks.md):** T001 a T034 marcadas `[X]`. Nesta sessão: T026 a T034, um
  commit por tarefa (`a51269c` a `b74037a`); a T033 foi registrada em `7230b52` e a T034 neste
  commit.
- **Resultado do `/speckit-converge` (T034):** convergido, 0 achados (29 FR, 8 SC, 30 cenários
  de aceitação, 13 edge cases, R1–R12 e P1–P8 conferidos). Nenhuma fase de convergência
  acrescentada ao `tasks.md`.
- **Arquivos compartilhados alterados nesta sessão:** `.env.example` (T026, commit próprio
  `a51269c`, previsto no plan.md). O `.env` local (fora do Git) ganhou só as 8 variáveis novas,
  acrescentadas ao fim, sem mudar as existentes.
- **Em andamento (o que ficou pela metade e onde):** nada pela metade; árvore limpa.
- **Próxima tarefa:** T035 (ROADMAP "em revisão", rebase, push e PR) **só quando a pessoa
  responsável pedir**.
- **Resultado da validação pelo quickstart (T033, 2026-12-10, `docker compose up --build`):**
  1. Testes, lint e cobertura: `ruff check` e `ruff format --check` limpos; 183 testes verdes;
     cobertura total **99%** (1894 linhas, 13 sem cobertura; SC-008 ≥ 70% ok).
  2. Conta e token: `createsuperuser --noinput --username equipe` criou a conta; pedido de token
     200 com `access` e `refresh`; renovação 200 só com `access`; `GET /auth/token/` 405
     `method_not_allowed`; health com `Authorization: Bearer invalido` 200.
  3. Credenciais erradas: senha errada e usuário inexistente, os dois 401
     `authentication_failed` com a mesma mensagem.
  4. Limite do token: 12 pedidos com senha errada deram 10 × 401 e depois 429 (5 por worker, com
     `WEB_CONCURRENCY=2`, como documentado no ADR 0013); pedido com a senha correta na mesma
     janela recebeu 429 `throttled` com `Retry-After: 57`; liberou (200) 49 s depois.
  5. Texto com HTML: 400 `validation_error`, `details.username` =
     `["Este campo não pode conter HTML."]` (lista, formato padrão do DRF).
  6. CORS: preflight de `http://localhost:3000` 200, `content-length: 0`,
     `access-control-allow-origin` da origem e `authorization` nos cabeçalhos permitidos; origem
     `https://outra.exemplo` 200 sem `access-control-allow-origin`. Com `CORS_ALLOWED_ORIGINS=*`
     no `.env`, o `web` saiu com código 1 e `ImproperlyConfigured: CORS_ALLOWED_ORIGINS não
     aceita '*'. Liste as origens.`; valor desfeito e serviço de volta (health 200).
  7. Registros: só linhas JSON nos registros de requisição (`api.access` e `api.auth`), chaves
     dentro da lista fechada; `request_id` do log igual ao `X-Request-ID` das respostas
     (conferido nos 401, 400, 405 e num health com `?email=...`); `path` sem query string;
     avisos `api.auth` nos dois 401; **0 ocorrências** de `Bearer`, dos tokens, da senha,
     `"equipe"`, `errada`, `invalido` e do e-mail da query no log inteiro do `web`.
  8. Checagem de produção local com `--fail-level WARNING`: `System check identified no issues
     (0 silenced).`, código 0. O passo da CI só fica verde de verdade no primeiro push (T035).
- **Estado de testes e lint:** 183 testes verdes na suíte inteira; `ruff check` e
  `ruff format --check` limpos.
- **Decisões tomadas que ainda não viraram ADR:** nenhuma. ADRs 0010 a 0015 escritos (T029–T031)
  e indexados; nota no ADR 0008.
- **Desvios do tasks.md:** os 5 do handoff anterior estão em `docs/DECISOES_E_ERROS.md`
  ("Desvios do `tasks.md` na spec 002"), com a citação do `contracts/texto.md` corrigida. Nesta
  sessão: T028 mudou uma linha do `AGENTS.md` (a lista de `apps/core/` passou a citar
  `autenticacao.py` e `logging.py`), em vez de "nenhuma mudança"; T032 também restaurou o título
  "Melhorias propostas" de `docs/DECISOES_E_ERROS.md`, apagado por engano na 001 (E-012).
- **Problemas abertos e armadilhas:**
  - O banco local do compose agora tem a conta `equipe` (criada na validação); não afeta testes.
  - O serviço `web` ficou no ar (`docker compose up -d`); pare com `docker compose stop` se
    precisar. Nunca `docker compose down -v`.
  - No Windows, gravar com LF (o repositório usa LF); conferir com `grep -c $'\r' <arquivo>`.
  - Rota protegida sem credencial passou de 403 para 401 (citar no PR, T035; registrado em E-010).
  - Duas execuções de `manage.py test` ao mesmo tempo colidem no banco de teste; rode uma por vez
    (e use `--noinput` para não travar no prompt de apagar o banco).
- **Comandos para retomar:**
  ```bash
  git switch 002-seguranca-auth-logs && git status && git log --oneline -12
  docker compose up -d db
  poetry run python manage.py test --noinput
  poetry run ruff check . && poetry run ruff format --check .
  ```
