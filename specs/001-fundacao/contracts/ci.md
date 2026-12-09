# Contrato: verificação automática (CI)

Requisitos: FR-020 a FR-022, SC-006, SC-007. Decisões:
[research.md R13 a R15](../research.md#r14-ci-no-github-actions).

Arquivo: `.github/workflows/ci.yml`. Disparo: todo `push` (qualquer branch) e todo
`pull_request`. Permissões: `contents: read`. Uma execução nova cancela a anterior da mesma
branch.

| Job | Etapas | Reprova quando |
| --- | --- | --- |
| `lint` | `poetry run ruff check .` · `poetry run ruff format --check .` | qualquer erro de lint ou arquivo fora do formato |
| `test` | serviço `postgres:17-alpine` com healthcheck; Python 3.13; `poetry install`; `poetry run coverage run manage.py test`; `poetry run coverage report` | teste falhando, erro de migração ou cobertura total abaixo de 70% (`fail_under` no `pyproject.toml`) |
| `build` | `docker build --build-arg APP_VERSION=${{ github.sha }} .` | falha no build da imagem |

Regras:
- Os três jobs são independentes e todos precisam passar para a verificação ficar verde.
- Nenhum job publica imagem nem faz login em registro.
- Os testes nunca usam SQLite.
- Segredos: nenhum segredo do repositório é necessário. A `DJANGO_SECRET_KEY` do job de teste é
  um valor descartável gerado na execução.
- Fora desta spec: teste de fumaça da imagem e schema OpenAPI (005), `check --deploy` (002).

Validação (SC-006): um PR com erro de lint, com teste quebrado e com Dockerfile inválido deve
reprovar o job correspondente; ver [quickstart.md](../quickstart.md#5-verificação-automática).
