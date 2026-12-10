# ADR 0006 — Health check sem SQL próprio e 503 com corpo de saúde

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
`GET /api/v1/health/` diz a orquestradores e monitores se a API e o banco respondem (FR-008 a
FR-011), em menos de 1 s com o banco no ar e em no máximo 4 s com ele fora (SC-002). A
constituição proíbe SQL escrito no código (P3, sem `cursor()`) e exigia o envelope em todo erro;
a emenda 1.1.0 de P4 passou a prever o 503 do health com o próprio corpo de saúde, porque
monitores esperam o mesmo formato em 200 e 503 para saber qual dependência falhou.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `SELECT 1` com `cursor()` | Direto | Proibido por P3 |
| Consulta ORM a uma tabela | Sem SQL escrito | Depende de migrations; mais lenta |
| Verificação numa thread com tempo-limite | Limita qualquer travamento | Deixa conexões penduradas |
| `django-health-check` | Pronto | Dependência nova (P8) |
| **`ensure_connection()` + `is_usable()` com `connect_timeout` de 3 s** | API do Django, sem SQL nosso | Não limita um banco que aceita a conexão e não responde |

## Decisão
`apps/core/health.py` (`banco_disponivel()`) chama `connection.ensure_connection()` e
`connection.is_usable()`, capturando `django.db.Error`, e registra falhas no logger `api.health`
sem host, usuário, senha nem mensagem do driver. O banco usa `OPTIONS = {"connect_timeout": 3}`
e `CONN_MAX_AGE = 0`. `HealthView` é pública (`AllowAny`, única exceção de P3 nesta spec), aceita
só `GET` e responde as quatro chaves `status`, `database`, `environment` e `version`: 200 com
`"ok"` e 503 com `"unavailable"`, sem o envelope (P4, constituição 1.1.0).

## Do que abrimos mão
- **Banco que aceita a conexão mas não responde:** o `connect_timeout` só cobre a abertura da
  conexão. Se o servidor aceitar e travar no `SELECT 1` interno do `is_usable()`, a requisição
  fica presa até o `--timeout 30` do gunicorn. Mitigação: risco aceito e registrado como melhoria
  (M-003, `statement_timeout` por conexão).
- **`connect_timeout` vale por endereço:** a libpq aplica os 3 s a cada IP. Um host de banco que
  resolve para vários IPs pode fazer o 503 passar de 4 s (ex.: 2 IPs fora do ar, cerca de 6 s).
  Mitigação: o compose usa um único host (`db`); revisitar na 005 com o banco gerenciado.
- **Resolução de DNS fora do `connect_timeout`:** os 3 s só começam depois de o nome do host
  ser resolvido. No compose, com o `db` parado, o nome some do DNS do Docker e a resolução
  falhava em cerca de 8 s, levando o 503 a 9,1 s (E-003). Mitigação: `dns_opt` `timeout:1` e
  `attempts:1` no serviço `web` (503 medido em 1,3 a 1,6 s; pior caso 1 s + 3 s = 4 s). Em
  outra plataforma (005), o tempo de DNS precisa ser medido de novo.
- **HEAD e OPTIONS respondem 405:** alguns monitores usam HEAD. Mitigação: Docker e Render (005)
  usam GET.
- **Conexão nova por requisição:** com `CONN_MAX_AGE = 0`, cada chamada ao health abre uma
  conexão (alguns milissegundos a mais). Mitigação: é o que garante que o limite de 3 s valha.

## Quando revisitar
Na spec 005, ao ligar o banco gerenciado: medir o 503 com o host real e decidir sobre
`statement_timeout`.

**Nota de encerramento (2026-12-10, spec 005):** a medição do 503 com o Neon (5 chamadas com a senha trocada) e o número de endereços do host do Neon ficaram definidos no ADR 0029; valores a medir no primeiro deploy pela main. Se o host resolver para mais de um endereço, o pior caso calculado entra aqui. Ver ADR 0029.
