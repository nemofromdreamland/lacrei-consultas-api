# ADR 0030 — Versão do health pelo RENDER_GIT_COMMIT quando a imagem não traz APP_VERSION

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs (ajusta o ADR 0003)

## Contexto
O ADR 0003 fez o `version` do health vir de `APP_VERSION`, definida no build da imagem pela CI
(`--build-arg APP_VERSION=<sha>`), com `dev` como padrão do `Dockerfile`. Em produção, quem
constrói a imagem é o Render, a partir do `Dockerfile` do commit (ADR 0026), e ele não aceita
`--build-arg` próprio. O Render define `RENDER_GIT_COMMIT` (o SHA do deploy) no build e na
execução, mas não documenta se as variáveis `RENDER_*` viram argumento de build. O FR-010 exige
que o `version` de produção seja o commit publicado, e a conferência de fumaça do job `deploy`
depende disso.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `ARG RENDER_GIT_COMMIT` no `Dockerfile` | Versão fixada na imagem | Depende de comportamento não documentado do Render |
| `APP_VERSION` fixa nas variáveis do Render | Nada muda no código | Teria de ser trocada à mão a cada deploy |
| **Ler na execução: `APP_VERSION` → `RENDER_GIT_COMMIT` → `dev`** | Usa o que o Render documenta; a CI continua igual | A imagem sozinha não sabe o próprio commit |

## Decisão
`config/settings/base.py` lê `APP_VERSION = env_str("APP_VERSION", "") or
env_str("RENDER_GIT_COMMIT", "") or "dev"`. O `Dockerfile` passa a ter `ARG APP_VERSION=` vazio
por padrão (era `dev`): o build do Render deixa `APP_VERSION=""` no ambiente, que as settings
tratam como ausente, e vale o `RENDER_GIT_COMMIT`. O build da CI continua passando o SHA, então
a imagem da CI mostra o commit sem depender do Render. Testes em
`apps/core/tests/test_configuracao.py` cobrem a ordem de leitura e o vazio. O job `deploy` só
passa quando o health de produção mostra exatamente o `github.sha`.

## Do que abrimos mão
- **Uma imagem construída fora da CI e do Render mostra `dev`:** `docker build .` sem argumento
  e sem `RENDER_GIT_COMMIT` não sabe o próprio commit. Mitigação: é o mesmo comportamento local de
  antes; quem precisa do commit passa `--build-arg APP_VERSION=$(git rev-parse HEAD)`.
- **O commit vem de uma variável da plataforma:** se o Render deixar de defini-la, produção volta
  a mostrar `dev`. Mitigação: a conferência de fumaça do job `deploy` falharia no primeiro deploy
  seguinte e deixaria o job vermelho.
- **Rollback pelo painel mostra o commit do deploy antigo** (o Render reaproveita o build), o
  que é o esperado, mas o job `deploy` não acompanha esse caminho. Mitigação: o
  `docs/ROLLBACK.md` confere a volta pelo `version` do health.

## Quando revisitar
Se o Render documentar as `RENDER_*` como argumento de build, se a imagem passar a ser publicada
num registro pela CI (aí a versão volta a ser fixada no build), ou se o projeto sair do Render.
