# ADR 0001 — Settings divididas por ambiente e `DEBUG` desligado por padrão

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
A API roda em quatro situações (desenvolvimento local, testes, homologação e produção) que mudam
poucas coisas entre si: `DEBUG`, hosts aceitos, hasher de senha e exigência de variáveis. Com
`DEBUG=True`, o Django ignora os handlers de erro e devolve páginas HTML com stack trace e
caminhos, o que quebra a regra "toda resposta é JSON" (constituição P4) justamente no ambiente
que a pessoa avaliadora sobe com `docker compose up`. Também é comum rodar testes com as
settings erradas por esquecer a variável `DJANGO_SETTINGS_MODULE`.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Arquivo único com `if` por ambiente | Um arquivo só | Mistura regras de produção e de teste; difícil de revisar |
| `django-configurations` / `django-environ` | Classes ou helpers prontos | Dependência nova sem ganho real (P8) |
| **`config/settings/{base,development,test,production}.py` com `from .base import *`** | Padrão documentado do Django; cada arquivo muda só o necessário | Exige exceção de lint para o import com `*` |

## Decisão
`base.py` tem tudo o que é comum; os demais começam com `from .base import *`. O `manage.py`
usa `config.settings.test` no subcomando `test` e `config.settings.development` nos outros
(variável do ambiente sempre prevalece); `config/wsgi.py` usa `config.settings.production` por
padrão, e o `Dockerfile` define `DJANGO_SETTINGS_MODULE=config.settings.production` para o
entrypoint (`manage.py wait_for_db` e `migrate`) usar as mesmas settings do gunicorn (E-005); o
`docker-compose.yml` troca para development. `DEBUG` vem de `DJANGO_DEBUG` com padrão `False` em development e é `False` fixo em
production; `APPEND_SLASH = False`.

## Do que abrimos mão
- **Exceção de lint:** o `from .base import *` aciona F403 e F405 do Ruff. Aceitamos uma única
  exceção por arquivo, só em `config/settings/*.py`, com comentário no `pyproject.toml`; é a
  única exceção do projeto. Mitigação: os testes de configuração importam os módulos e conferem
  os valores, o que pega nomes indefinidos que o F405 deixaria passar.
- **Sem página de depuração por padrão:** em desenvolvimento, erros fora do DRF chegam como
  JSON genérico; para ver o stack trace é preciso olhar o log ou ligar `DJANGO_DEBUG=True`
  conscientemente. Mitigação: o log registra toda falha 500 com `exc_info` e `request_id`.
- **Padrão de produção no WSGI:** quem rodar o gunicorn fora do compose sem definir a variável
  cai nas settings de produção e precisa de todas as variáveis obrigatórias. Preferimos falhar
  cedo a subir sem proteção.

## Quando revisitar
Se surgir um quinto ambiente com diferenças grandes (ex.: execução assíncrona de tarefas) ou se
o número de `if` dentro de `base.py` passar de três, avaliar classes de configuração.
