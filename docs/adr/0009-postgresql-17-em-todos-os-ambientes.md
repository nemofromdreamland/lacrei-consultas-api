# ADR 0009 — PostgreSQL 17 em todos os ambientes, inclusive testes e CI

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
A constituição (P2) e o AGENTS.md proíbem SQLite, inclusive em testes, porque diferenças de tipo,
fuso e restrições entre bancos escondem erros que só apareceriam em produção. O deploy da spec
005 usa o Neon, que oferece PostgreSQL 17. Testes locais e a CI precisam de um banco igual, sem
instalação manual.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| SQLite nos testes | Rápido, sem serviço | Proibido por P2; comportamento diferente |
| PostgreSQL 16 | Muito usado | Uma versão atrás sem motivo |
| **PostgreSQL 17 (`postgres:17-alpine`) local, na CI e no deploy** | Mesmo banco em todo lugar | Testes precisam do contêiner no ar |

## Decisão
O compose sobe `postgres:17-alpine` com healthcheck `pg_isready`, volume nomeado e porta presa a
`127.0.0.1` (configurável por `POSTGRES_HOST_PORT`). `config/settings/test.py` usa o mesmo banco
configurado por variáveis (o Django cria `test_<POSTGRES_DB>`). Na CI, `services: postgres` usa a
mesma imagem, com variáveis do job e uma `DJANGO_SECRET_KEY` descartável gerada na execução.

## Do que abrimos mão
- **Testes dependem do Docker:** sem `docker compose up -d db`, os testes falham ao conectar. A
  suíte da fundação (71 testes) leva cerca de 20 s, contra poucos segundos em SQLite.
  Mitigação: o README e o AGENTS.md mostram o comando de subir só o banco.
- **Senha descartável visível no workflow:** a senha do PostgreSQL da CI está no YAML. Mitigação:
  o banco só existe durante o job e não é acessível de fora.
- **Imagem Alpine do banco:** usa musl, diferente do Neon. Mitigação: só muda o sistema
  operacional, não a versão do PostgreSQL.

## Quando revisitar
Quando o Neon ou o GitHub Actions passarem a recomendar PostgreSQL 18, ou se a suíte passar de
5 minutos na CI.
