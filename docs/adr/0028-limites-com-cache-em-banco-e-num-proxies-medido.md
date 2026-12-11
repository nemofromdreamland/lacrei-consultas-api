# ADR 0028 — Limites de requisição com cache em banco e THROTTLE_NUM_PROXIES medido

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs (fecha M-007)

## Contexto
Os limites da 002 (5 pedidos de token por minuto, 60 por hora anônimos, 1000 por hora com token)
contavam em memória de cada processo (ADR 0013): com 2 workers do gunicorn, o limite efetivo
dobrava, e cada deploy zerava a contagem (M-007). Atrás do balanceador do Render, o IP que chega
ao contêiner é o do proxy; o DRF usa o `X-Forwarded-For` contado da direita, descontando
`NUM_PROXIES` saltos. A documentação do Render não diz quantos saltos acrescentam endereço a esse
cabeçalho. O clarify pediu a contagem no próprio PostgreSQL, sem serviço novo.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Manter `LocMemCache` | Nada muda | Limite multiplicado pelos processos e zerado a cada deploy |
| Redis gerenciado | Contagem rápida e atômica | Serviço novo, conta nova, mais um segredo |
| Limitador próprio com `F()` numa tabela | Contagem atômica | Código de segurança próprio e testes a mais |
| `get_ident` próprio lendo `CF-Connecting-IP` | Não depende de contar saltos | Cabeçalho não documentado pelo Render; troca a identificação do DRF |
| **`DatabaseCache` nativo e `THROTTLE_NUM_PROXIES` medido** | Sem dependência; contagem compartilhada e preservada no deploy | Não atômico sob pedidos simultâneos |

## Decisão
`config/settings/production.py` usa `django.core.cache.backends.db.DatabaseCache` com
`LOCATION = "cache_limites"`, `MAX_ENTRIES = 10000` e `CULL_FREQUENCY = 3`. A tabela é criada pelo
`createcachetable` do job `deploy` (ADR 0026), que não mexe numa tabela já existente.
Desenvolvimento e testes não mudam (`LocMemCache` e `DummyCache`, E-008). `THROTTLE_NUM_PROXIES`
começa em `1` no Render e é medido com dois testes: 6 pedidos de token com `X-Forwarded-For`
forjado diferente em cada um (o 6º precisa dar 429; senão, o número está alto demais) e, logo
depois, 1 pedido de outra rede (precisa dar 401, não 429; senão, está baixo demais).

Medido em 2026-12-11 (E-027): o primeiro teste **falhou** com `1` (6 × 401). A tabela
`cache_limites` mostrou que o `X-Forwarded-For` que chega à API só traz intermediários do Render:
com `1`, a chave é um endereço interno `10.x` que muda entre pedidos; com `2` e `3`, o 6º pedido
deu 429, mas a chave foi `127.0.0.1` para todos (um balde só). **Valor final: `1`**, o menor dos
males; contar por pessoa exige ler outro cabeçalho (M-030, fora da spec 005). O teste de outra rede
não foi feito, por não ser mais necessário. A contagem compartilhada foi conferida por evidência,
sem o deploy entre o 3º e o 4º pedido: as linhas da `cache_limites` continuaram lá depois de
dois deploys, e o 429 saiu com 2 workers. O teste literal não serve com `5/min`: um deploy leva
cerca de 50 s, e a janela de 1 min se esvazia antes.

## Do que abrimos mão
- **Pedidos simultâneos do mesmo cliente podem passar alguns a mais:** o DRF lê a lista de
  horários, acrescenta e grava sem trava ("may allow a few extra requests through"). Pedidos em
  sequência são contados exatamente (FR-007). Mitigação: limitador atômico registrado como M-023.
- **Uma contagem (`COUNT`) da tabela a cada gravação:** é como o cache em banco decide se passou
  de `MAX_ENTRIES`. Com 10 000 linhas no máximo, a consulta é pequena perto da requisição.
- **A tabela guarda o IP como chave do limite, e a linha vencida não some sozinha:** o Django só
  a apaga quando a mesma chave é lida de novo ou quando a tabela passa de `MAX_ENTRIES` (aí apaga
  primeiro as vencidas). Mitigação: o IP nunca vai para log nem para resposta, e a tabela fica no
  mesmo banco protegido por TLS (ADR 0027).
- **Mais de 10 000 IPs e contas numa janela** apagariam um terço das contagens: um cliente
  poderia ganhar pedidos a mais nesse momento. Para um desafio técnico, a folga é grande.
- **Toda rota com limite passa a depender do banco:** com o Neon fora do ar, a leitura da
  contagem falha antes da view, e até `/api/v1/schema/` e `/api/v1/docs/`, que não usam o banco,
  respondem 500. O health não tem limite (`throttle_classes = []`) e continua
  respondendo 503 com o corpo de saúde; as demais rotas já dependem do banco. Achado na revisão
  do PR #6.

## Quando revisitar
Se o tráfego crescer a ponto de a tabela encher, se pedidos simultâneos virarem abuso real
(M-023), ou se o Render mudar o caminho do `X-Forwarded-For`: refazer os dois testes de medição
a cada mudança de plataforma ou de proxy na frente do serviço.
