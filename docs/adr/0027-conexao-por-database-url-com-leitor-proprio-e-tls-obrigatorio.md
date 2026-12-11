# ADR 0027 — Conexão com o banco por DATABASE_URL com leitor próprio, TLS obrigatório e sem pooler

- **Status:** aceita · **Data:** 2026-12-10 · **Spec:** 005-cicd-docs

## Contexto
O Neon entrega a conexão pronta como URL (`postgresql://usuario:senha@host/banco?sslmode=require&channel_binding=require`).
Até a 004, as settings liam cinco variáveis `POSTGRES_*`; copiar as partes da URL do Neon para
cinco variáveis no Render e cinco segredos no GitHub multiplicaria os erros de cópia, e o `sslmode`
ainda precisaria de uma sexta. O FR-004 exige TLS até o banco, e o FR-019 limita as credenciais do
deploy a duas. A configuração do projeto é lida por funções próprias em `config/env.py` (ADR 0002),
e a constituição prefere nativo a dependência nova (P8).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Manter só as `POSTGRES_*` | Nada muda | 5 a 6 valores copiados à mão em dois lugares |
| `dj-database-url` | Pronto e conhecido | Dependência nova para cerca de 25 linhas; aceita parâmetros que não queremos (como `connect_timeout`) |
| Pooler do Neon (`-pooler`) | Mais conexões simultâneas | Exige `DISABLE_SERVER_SIDE_CURSORS` e uma segunda URL para o `migrate` |
| **Leitor próprio `env_database_url`, conexão direta, `sslmode` mínimo em produção** | Uma credencial; regra de TLS no nosso código | Cerca de 25 linhas a manter e testar |

## Decisão
`env_database_url` (`config/env.py`) aceita `postgres://` ou `postgresql://`, decodifica usuário,
senha e nome do banco, usa a porta 5432 por padrão e leva para `OPTIONS` só `sslmode` e
`channel_binding`; `connect_timeout` continua fixo em 3 s (ADR 0006) e a URL não o troca. Se a
`DATABASE_URL` existir, ela prevalece sobre as `POSTGRES_*` em `base.py` (o compose e a CI de
testes continuam com as `POSTGRES_*`). `production.py` exige a `DATABASE_URL` no lugar das quatro
`POSTGRES_*` e a relê com `exigir_tls=True`: sem `sslmode` igual a `require`, `verify-ca` ou
`verify-full`, a inicialização falha. Nenhuma mensagem repete a URL, que tem a senha (testes com
senha fictícia em `apps/core/tests/test_database_url.py`). Em produção, conexão **direta** (sem
`-pooler`) para a API e para o job `deploy`, com `CONN_MAX_AGE = 0` (ADR 0006): 1 instância com 2
workers abre no máximo 2 conexões, contra 112 da menor compute do Neon. A URL que o Neon entrega
traz `sslmode=require`. Em uso em produção (2026-12-11): `sslmode=require&channel_binding=require`,
como o Neon entrega, no Render e no job `deploy`. O `verify-full` não foi testado na spec 005.

## Do que abrimos mão
- **Cerca de 25 linhas de leitor próprio em vez do `dj-database-url`:** formatos fora do padrão
  (soquete Unix, vários hosts) não são aceitos. Mitigação: o Neon e o compose usam o formato comum;
  14 testes cobrem leitura, precedência, porta inválida e mensagens sem o valor.
- **`sslmode=require` cifra, mas não confere o certificado do servidor:** `verify-full` exige o
  repositório de certificados da imagem e `sslrootcert=system`. Mitigação: o Neon recusa conexão
  sem TLS; o `verify-full` não foi testado na spec 005.
- **Sem pooler, o limite de conexões do Neon aparece se houver mais instâncias ou workers:** cada
  pedido abre uma conexão nova. Mitigação: com o Render Free há uma instância só; a troca fica
  registrada como M-024.
- **Uma variável que prevalece pode surpreender:** uma `DATABASE_URL` esquecida no `.env` passa por
  cima das `POSTGRES_*` (no compose, com `localhost`, o contêiner nem sobe). Mitigação: o
  `.env.example` a deixa comentada e explica a precedência.

## Quando revisitar
Com mais de uma instância ou mais workers (pooler e `CONN_MAX_AGE`, M-024), se o projeto precisar
de outro formato de URL, ou quando o `verify-full` for testado e funcionar (aí ele vira o mínimo
em produção).
