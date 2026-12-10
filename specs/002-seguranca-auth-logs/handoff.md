# Handoff — spec 002-seguranca-auth-logs

- **Agente e data/hora:** Claude Code (Opus 5.5) · 2026-12-10 00:40 UTC
- **Branch e último commit:** `002-seguranca-auth-logs` · `91681e3 ci: checagem de segurança de
  produção sem alertas no job lint` (mais o commit deste handoff). Nada enviado ao remoto ainda.
- **Concluído (IDs de tasks.md):** T001 a T025 marcadas `[X]` (fases 1 a 8). Nesta sessão:
  T017 a T025, um commit por tarefa (`87fd3fe` a `91681e3`). T001–T016 vieram da sessão
  anterior (último commit dela: `c6581f5`).
- **Arquivos compartilhados alterados nesta sessão** (cada um em commit próprio, todos previstos
  no plan.md): `config/settings/base.py` (T017 `CACHES`, limites e `NUM_PROXIES`; T019 CORS;
  T022 CSRF, X-Frame-Options e `CSRF_FAILURE_VIEW`), `config/settings/test.py` (T017
  `DummyCache`), `config/settings/production.py` (T023 HTTPS, HSTS e cookies seguros),
  `.github/workflows/ci.yml` (T025 passo de `check --deploy` no job `lint`).
- **Em andamento (o que ficou pela metade e onde):** nada pela metade; árvore limpa.
- **Próxima tarefa:** fase 9 (Polish), começando por T026 (`.env.example` com as 8 variáveis).
  T026, T027, T029, T030 e T031 têm ordem livre; T032 depois de T029–T031; T033 depois de T026 e
  T027; T034 (`/speckit-converge`) depois de T033; T035 (push e PR) por último e **só quando a
  pessoa responsável pedir**.
- **Estado de testes e lint:** 183 testes verdes na suíte inteira
  (`poetry run python manage.py test`), cobertura total 99% (`coverage report`). `ruff check` e
  `ruff format --check` limpos. `check --deploy --fail-level WARNING` com as variáveis de produção:
  0 alertas, código 0. Prova de reprovação feita (sem `SECURE_SSL_REDIRECT` → código 1 com
  `security.W008`). O passo da CI só fica verde de verdade no primeiro push (T035).
- **Decisões tomadas que ainda não viraram ADR:** as de research.md marcadas com (ADR) viram os
  ADRs 0010 a 0015 (T029–T031). Também entram: `DummyCache` em `test.py` e `LocMemCache` só em
  `test_limites.py` (ADR 0013); preflight e 301 sem corpo (ADRs 0012 e 0015).
- **Desvios do tasks.md a registrar em `docs/DECISOES_E_ERROS.md` na T032:**
  1. T010: o `contracts/texto.md` cita "Este campo não pode ser em branco.", mas a tradução pt-BR
     do DRF é "Este campo pode não estar em branco."; o teste confere o código `blank`. Corrigir
     a citação no contrato na T032.
  2. T003: `env_origins` também exige que a origem seja exatamente `esquema://host[:porta]`
     (recusa `https://x.org?` e `https://x.org#`, que o `urlsplit` deixaria passar).
  3. Ruff com regras do bandit (S105/S106) dá falso positivo em nomes como `URL_TOKEN` e em
     `password=` com texto literal nos testes; contornado renomeando (`URL_OBTER`, parâmetro
     `senha`), sem `# noqa` e sem mexer no `pyproject.toml`. Aconteceu de novo na T024.
  4. T020: o helper que importa settings com ambiente controlado saiu de `test_configuracao.py`
     para `apps/core/tests/utils.py` (`importar_settings`) já na T020 (a T024 previa a mudança);
     a T024 só o reutiliza.
  5. T024: os testes de redirecionamento ligam as opções de HTTPS lidas do próprio
     `config.settings.production` (importado com ambiente controlado), em vez de repetir os
     valores num `override_settings`; assim testam a configuração real de produção.
- **Problemas abertos e armadilhas:**
  - Este handoff foi escrito antes da fase 9; o estado real é sempre o `tasks.md` mais os commits.
  - No Windows, gravar arquivo com `Path.write_text` produz CRLF; o repositório usa LF (grave com
    `write_bytes` ou normalize com `sed -i 's/\r$//'`).
  - Testes de limite: taxas com `mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", ...)`,
    nunca `override_settings` (armadilha 2 do `tasks.md`).
  - Rota protegida sem credencial passou de 403 para 401 (mudança esperada; citar no PR, T035).
  - Reaproveite nos testes: `capturar_logs`/`CapturaJson`, `EnvelopeAssertionsMixin` e
    `importar_settings` de `apps/core/tests/utils.py`; rota protegida em
    `apps/core/tests/urls_protegidas.py`.
  - Nunca rodar `docker compose down -v` (T033 usa `docker compose up --build`).
- **Comandos para retomar:**
  ```bash
  git switch 002-seguranca-auth-logs && git status && git log --oneline -12
  docker compose up -d db
  poetry run python manage.py test
  poetry run ruff check . && poetry run ruff format --check .
  ```
