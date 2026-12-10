# ADR 0003 — Códigos de ambiente (`APP_ENV`) e versão definida no build

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
O health informa `environment` e `version` (FR-010) para quem opera o serviço saber, sem acesso
ao servidor, qual código está rodando e onde. Homologação e produção usam as mesmas settings
(`production.py`) e só diferem no nome. A versão precisa refletir o commit da imagem, não um
número digitado à mão.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Derivar o ambiente do módulo de settings | Nada a configurar | Não distingue homologação de produção |
| Nomes em português (`homologacao`) | Igual ao domínio | Quebra a convenção de códigos em inglês |
| **`APP_ENV` com 3 valores e `APP_VERSION` via `ARG` do Docker** | Explícito; a CI passa o SHA | Uma variável a mais |

## Decisão
`APP_ENV` aceita exatamente `development`, `staging` e `production` (padrão `development`);
fora da lista, a inicialização falha com a lista de valores aceitos. `production.py` só aceita
`staging` ou `production`. `APP_VERSION` vem do `ARG APP_VERSION=dev` do Dockerfile (a CI usa
`--build-arg APP_VERSION=${{ github.sha }}`); sem ela, vale `"dev"`.

## Do que abrimos mão
- **Sem valor `test`:** os testes rodam com `development`. Mitigação: o módulo de settings de
  teste é conferido por um teste próprio.
- **Versão só a partir da imagem:** rodando com `manage.py runserver`, a versão é sempre `dev`.
  Mitigação: a versão só importa nos ambientes publicados, que sempre usam a imagem.
- **SHA completo de 40 caracteres:** longo para ler no health. Mitigação: a spec 005 pode passar
  o SHA curto no deploy sem mudar o código.

## Quando revisitar
Se surgir um ambiente de preview por pull request, avaliar um quarto valor (`preview`) ou um
`APP_ENV` livre com prefixo.

**Nota de encerramento (2026-12-10, spec 005):** em produção, o Render constrói a imagem sem `APP_VERSION`; a versão passa a ser lida na execução, com `RENDER_GIT_COMMIT` quando a imagem não traz `APP_VERSION`. Ver ADR 0030.
