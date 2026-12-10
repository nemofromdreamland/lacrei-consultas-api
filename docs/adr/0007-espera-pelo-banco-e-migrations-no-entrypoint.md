# ADR 0007 — Espera pelo banco com comando próprio e migrations no entrypoint

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
Com `docker compose up`, o PostgreSQL leva alguns segundos para aceitar conexões, e a aplicação
não pode falhar nesse intervalo (FR-004: nova tentativa a cada 1 s, até 60 s, saída diferente de
zero ao esgotar). A mesma imagem vai rodar fora do compose na spec 005 (Render), onde
`depends_on` não existe. As migrations precisam estar aplicadas antes do primeiro request, sem
passo manual (SC-001).

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `wait-for-it.sh` / `dockerize` | Prontos | Script ou binário de terceiros na imagem |
| Só `depends_on: service_healthy` | Nativo do compose | Não vale fora do compose |
| `restart: on-failure` sem espera | Nada a escrever | A subida falha algumas vezes antes de funcionar, o que confunde quem avalia |
| **Comando `wait_for_db` + `docker/entrypoint.sh`** | Sem dependência; testável; vale em qualquer plataforma | Código próprio |

## Decisão
`python manage.py wait_for_db` tenta `connection.ensure_connection()`, fecha a conexão a cada
falha, espera `--interval` (1 s) e desiste quando o relógio (`time.monotonic()`) passa de
`--timeout` (padrão `DB_WAIT_TIMEOUT`, 60 s), com `CommandError("O banco de dados não respondeu em
60 s.")` e código de saída 1. O prazo é medido por relógio, não por contagem de tentativas,
porque cada tentativa pode levar até 3 s (`connect_timeout`). `docker/entrypoint.sh` roda
`wait_for_db`, `migrate --noinput` e `exec "$@"`. O compose também usa
`depends_on: condition: service_healthy` com `pg_isready`.

## Do que abrimos mão
- **Migrations a cada subida do contêiner:** com uma instância e só as migrations de `auth` e
  `contenttypes`, isso leva menos de 1 s. Com duas ou mais instâncias subindo juntas, duas
  podem tentar migrar ao mesmo tempo. Mitigação: registrado como melhoria (M-005), para a 005.
- **Erro de configuração não é "espera":** se `POSTGRES_DB` estiver vazio, o Django levanta
  `ImproperlyConfigured` na primeira tentativa e o comando sai na hora, com stack trace no log,
  em vez de esperar 60 s. Preferimos assim: esperar não resolveria.
- **Até 3 s além do prazo:** a última tentativa pode começar pouco antes do fim e durar até 3 s.

## Quando revisitar
Na spec 005, ao configurar o deploy: mover `migrate` para um passo de release único se houver
mais de uma instância.

**Nota de encerramento (2026-12-10, spec 005):** o `migrate` saiu da subida da imagem de produção; o entrypoint só migra com `RUN_MIGRATIONS_ON_START=true` (o compose liga), e em produção as migrations rodam uma vez por deploy no job `deploy` da CI, antes do gancho do Render. Ver ADR 0026.
