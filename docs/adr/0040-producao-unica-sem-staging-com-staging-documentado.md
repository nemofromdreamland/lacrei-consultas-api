# ADR 0040 — Produção única, sem staging, com staging documentado

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 007-entrega

## Contexto
Hoje existem só o ambiente local (Docker Compose, `APP_ENV=development`) e a produção (Render
Free com Neon Free, `APP_ENV=production`), publicada pelo job `deploy` da CI a cada merge na
`main` (ADR 0026). O desafio pede, como opcional, staging e produção separados e aceita "como
seria (ou foi)". A entrega vence em 18/12/2026, 23h59, e a `main` fica congelada durante a
avaliação (21 a 31/12/2026, `docs/ROADMAP.md`). `config/settings/production.py` já aceita
`APP_ENV=staging`, mas nada mais está pronto para um segundo ambiente. Base: research R7 e R11 e
o clarify da spec 007.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Staging no Render e no Neon agora (segundo serviço, branch do banco, job na CI) | Versão conferida num ambiente igual antes de ir ao ar | 1 a 2 dias de trabalho que o prazo não tem; muda a CI às vésperas da entrega; superfície nova a manter sem uso previsto |
| Ambiente de pré-visualização por PR | Cada PR conferido isolado | Mais peças ainda (um serviço e um banco por PR); mesmo problema de prazo |
| **Só documentar como seria, com os passos registrados como melhoria** | Nenhuma mudança de código, CI ou plataforma; os passos ficam prontos para quem continuar | Nenhuma versão é conferida num ambiente igual à produção antes do deploy |

## Decisão
Nenhum staging é criado. O README, seção "Ambientes", descreve o que existe, o que já está pronto
(`APP_ENV=staging` aceito pelas settings de produção) e os passos que faltariam; os passos viram a
melhoria M-045 em `docs/DECISOES_E_ERROS.md`.

## Do que abrimos mão
- **Versão conferida num ambiente igual à produção antes de ir ao ar:** um defeito que só
  aparece com o Render, o Neon ou os dados de produção é visto depois do deploy. Mitigação: a CI
  roda lint, schema, checagem de produção, testes contra PostgreSQL 17 e build antes de
  publicar; o job `deploy` para antes do gancho se a migration ou a conferência do banco falhar e
  confere o health com o commit novo (ADR 0026); o rollback pelo painel do Render foi ensaiado em
  44 s ([docs/ROLLBACK.md](../ROLLBACK.md)).

## Quando revisitar
Se o projeto continuar depois da avaliação, ou no primeiro defeito que só aparecer em produção.
O caminho é a M-045: branch do banco no Neon, segundo serviço no Render com `APP_ENV=staging`,
ambiente `staging` no GitHub, job na CI e regra de promoção para a `main`.
