# ADR 0008 — Gunicorn e imagem em dois estágios no contêiner

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
O `runserver` do Django não é feito para produção (um processo, sem controle de workers nem
tempo-limite). A imagem precisa ser pequena, rodar sem root, não carregar o Poetry nem o `.env` e
receber a versão do código no build (FR-010). O repositório é desenvolvido no Windows com
`core.filemode=false`, então o Git não guarda o bit de execução de scripts de forma confiável.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| uvicorn (ASGI) | Pronto para código assíncrono | Não há código assíncrono (P8) |
| uWSGI | Muito configurável | Configuração maior; manutenção reduzida |
| Imagem Alpine para Python | Menor | Wheels musl e builds mais lentos |
| **gunicorn síncrono + `python:3.13-slim` em dois estágios** | Servidor WSGI mais usado com Django; Poetry fora da imagem final | Imagem slim maior que Alpine |

## Decisão
Estágio `build`: Poetry 2.0.1 fixo, `POETRY_VIRTUALENVS_IN_PROJECT=true` e
`poetry install --only main --no-root`, gerando `/app/.venv`. Estágio `final`: copia o venv para
o **mesmo** caminho `/app/.venv` (os scripts guardam caminho absoluto), põe `/app/.venv/bin` no
`PATH`, copia o código, roda como `app` (UID 1000, com diretório home) e define
`ARG/ENV APP_VERSION=dev` e `ENV WEB_CONCURRENCY=2`. `ENTRYPOINT ["sh", "docker/entrypoint.sh"]`
chama o script via `sh`, sem depender do bit de execução. `CMD` em forma exec, sem `--workers`
(o gunicorn lê `WEB_CONCURRENCY` sozinho): `gunicorn config.wsgi:application --bind 0.0.0.0:8000
--timeout 30`, sem log de acesso.

## Do que abrimos mão
- **Workers síncronos:** cada worker atende uma requisição por vez; com 2 workers, duas
  requisições lentas seguram o serviço. Mitigação: `--timeout 30` e `WEB_CONCURRENCY`
  configurável.
- **Sem log de acesso:** não há registro de cada requisição atendida. Mitigação: chega na spec
  002, em JSON estruturado.
  - *Nota (2026-12-09, spec 002):* o log de acesso agora vem da aplicação
    (`AccessLogMiddleware`, logger `api.access`, ADR 0014), em JSON e com o `request_id`. O
    gunicorn continua sem `--access-logfile`, para haver um único registro por requisição.
- **Diretório home para o usuário `app`:** o gunicorn 27 cria o socket do servidor de controle
  em `~/.gunicorn/`; sem home, registra `Permission denied` na subida (E-001). Mitigação: o
  usuário é criado com `--create-home`, sem shell de login.
- **Verificação de imports precisa pular o entrypoint:** `docker run <imagem> python -c ...`
  passa pelo `entrypoint.sh` e tenta o banco. Mitigação: usar `--entrypoint python`.

## Quando revisitar
Se surgir código assíncrono (webhooks com espera longa, na 006) ou se a latência sob carga pedir
workers `gthread`.
