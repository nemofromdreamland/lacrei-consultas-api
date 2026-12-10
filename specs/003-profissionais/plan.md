# Implementation Plan: Cadastro de profissionais de saúde

**Branch**: `003-profissionais` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-profissionais/spec.md`

## Summary

Criar o primeiro dado de domínio: o cadastro de profissionais de saúde, numa app nova
`apps/profissionais/`, sob `/api/v1/profissionais/`, com o token da 002.

- **Modelo `Profissional`**: UUID, nome social como identificação principal, sem nome civil (P5),
  profissão e UF em listas fechadas, endereço em campos planos, e-mail obrigatório, telefone e
  pronomes opcionais, `ativo` interno e datas de controle.
- **Unicidade**: registro profissional (sem diferença de caixa e espaços) e e-mail (sem diferença
  de caixa), só entre ativos. Garantida por restrições únicas parciais e funcionais no
  PostgreSQL, com verificação prévia no serviço e conversão da violação concorrente em 409
  `conflict` (código novo no envelope).
- **Exclusão lógica**: `DELETE` marca inativo com atualização condicional; inativo vira 404 em
  tudo. A recusa por consulta futura fica registrada para a 004, em ponto único do serviço.
- **Lista**: paginação por número (20, até 100), ordem por nome social com collation ICU
  `pt-BR-x-icu` e escolha validada (400 para campo fora da lista), filtros `profissao`, `uf`,
  `cidade` e `q` validados por serializer, sem `django-filter`.

Nenhuma dependência nova. Detalhes e alternativas em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 5.2 LTS, DRF 3.18, psycopg 3, simplejwt 5.5 e
django-cors-headers 4.9 (das specs 001 e 002). Nenhuma nova.

**Storage**: PostgreSQL 17. Uma tabela nova (`profissionais_profissional`) com 2 índices únicos
parciais e funcionais ([data-model.md](data-model.md)). Collation ICU `pt-BR-x-icu`, presente na
imagem `postgres:17-alpine` (908 collations ICU, conferido).

**Testing**: `APITestCase` contra PostgreSQL, `coverage` com `fail_under = 70`;
`APITransactionTestCase` com 2 threads só para o teste de concorrência real ([R10](research.md#r10-testes))

**Target Platform**: contêiner Linux (`python:3.13-slim`) com gunicorn, como na 001

**Project Type**: web service (API REST)

**Performance Goals**: sem meta nova. Escala esperada de centenas a poucos milhares de cadastros;
a lista é paginada (no máximo 100 por página), e o `count` da paginação faz um `COUNT(*)` por
pedido, aceitável nessa escala.

**Constraints**: nenhum `AllowAny`; todo texto do corpo passa por serializer com `SanitizedCharField`
(P3); na query string, filtros e ordem passam por serializer; `page` e `page_size` são
convertidos para inteiro pelo paginador do DRF e nunca usados como texto; parâmetros
desconhecidos são ignorados; nenhum dado do cadastro em log; nenhum arquivo compartilhado além dos
listados abaixo; sem SQL próprio (`Collate`, `Lower`, `Replace` são funções do ORM)

**Scale/Scope**: 1 app, 1 modelo, 1 migration, 6 operações HTTP em 2 rotas, 1 código de erro novo
(`conflict`), 1 classe de paginação reutilizável

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Ruff sem exceção nova; type hints em `services.py`, `filtros.py`, `apps/core/paginacao.py` e na exceção nova. |
| **P2 Testes** | ✅ | `APITestCase` para cada operação: caminho feliz, 400, 404, 401 e 409 (unicidade é regra de negócio). Concorrência provada por teste real com threads ([R10](research.md#r10-testes)). PostgreSQL, sem SQLite. 409 no `DELETE`: N/A até a 004 (FR-013). |
| **P3 Segurança** | ✅ | Rotas só com autenticação (padrão global da 002, sem `AllowAny`). Corpo validado por serializer; todo texto com `SanitizedCharField` (inclusive e-mail, CEP, telefone, `cidade`, `q`). Exceção: `profissao` usa `ChoiceField`, que só aceita os 10 códigos da lista fechada, então nenhum texto livre entra por ele (citado no ADR 0016). Query string: filtros e ordem validados por serializer; `page` e `page_size` são convertidos para inteiro pelo paginador do DRF e nunca usados como texto; parâmetros desconhecidos são ignorados (leitura da P3 registrada no ADR 0019). Só ORM: as restrições e a ordenação usam `Lower`, `Replace` e `Collate`. Nenhum dado do cadastro em log ([R11](research.md#r11-logs-do-domínio)). |
| **P4 JSON padronizado** | ✅ | 409 no envelope com código novo `conflict` e `details` escrito pelo serviço ([contracts/erros.md](contracts/erros.md)); 400, 401, 404, 405 e 429 pelos handlers existentes. |
| **P5 Linguagem inclusiva e dados mínimos** | ✅ | Nome social obrigatório e principal; nenhum campo de nome civil; pronomes opcionais. Só os campos fechados no clarify. Mensagens novas neutras. **Ponto de atenção**: a exclusão lógica guarda dados de quem saiu; a justificativa (histórico de quem atendeu) e o custo ficam no ADR. |
| **P6 Commits** | ✅ | Branch `003-profissionais`; um commit por tarefa; `config/**` em commits separados. |
| **P7 Documentação viva** | ✅ (schema OpenAPI ainda não vigente) | README (rotas novas e exemplos), 4 ADRs, `DECISOES_E_ERROS.md`. **Schema OpenAPI**: pela seção Vigência, vale a partir da 005, que DEVE documentar também estas rotas e o 409; até lá o contrato vive em [contracts/](contracts/). |
| **P8 Simplicidade** | ✅ | Nenhuma dependência; `django-filter` descartada ([R7](research.md#r7-filtros-sem-django-filter)). Nada para consultas além do ponto único previsto no FR-013. |
| **Restrições de Produção** | ✅ | Nada muda em `production.py`; o `check --deploy` da CI continua sem alertas. |
| **Fluxo de Desenvolvimento** | ✅ | specify → clarify (5 perguntas) → plan concluídos; seguem tasks → analyze → implement. |

**Resultado do gate**: aprovado para a Fase 0 e a Fase 1, sem violações a justificar.

### Reavaliação após a Fase 1

Depois de [data-model.md](data-model.md), [contracts/](contracts/) e [quickstart.md](quickstart.md),
nenhum conflito novo. Dois achados da pesquisa entraram no desenho em vez de virar risco:

- a collation padrão do banco ordena por byte (`Ana Bruno Zé ana carla Álvaro`), resolvida com
  `Collate(..., "pt-BR-x-icu")` ([R6](research.md#r6-ordenação-com-collation-icu)). Fica um risco
  para a 005: confirmar ICU no PostgreSQL de produção;
- o `OrderingFilter` do DRF ignora campo inválido em silêncio, e a spec pede 400, por isso o
  filtro de ordem é próprio.

## Dependências

Nenhuma nova. Fora da lista, de propósito: `django-filter`
([R7](research.md#r7-filtros-sem-django-filter)). Toda dependência nova exige confirmação.

## Arquivos compartilhados que esta spec cria ou edita

Só estes ficam autorizados sem confirmação (AGENTS.md). Cada um vai em commit separado e é citado
no handoff.

| Arquivo | Ação | Conteúdo |
| --- | --- | --- |
| `config/settings/base.py` | editar | `"apps.profissionais"` em `INSTALLED_APPS`. |
| `config/urls.py` | editar | `path("api/v1/", include("apps.profissionais.urls"))`. |

Não previsto: `pyproject.toml`, `poetry.lock`, `config/settings/{development,production,test}.py`,
`config/env.py`, `.env.example` (nenhuma variável nova), `Dockerfile`, `docker-compose.yml`,
`docker/entrypoint.sh` (o `migrate` dele já aplica a migration nova) e `.github/workflows/**`.

Outros arquivos (não compartilhados): `apps/profissionais/**`, `apps/core/exceptions.py`,
`apps/core/paginacao.py`, `apps/core/tests/test_erros.py`, `README.md`, `AGENTS.md` (estrutura),
ADRs em `docs/adr/`, `docs/DECISOES_E_ERROS.md` e `docs/ROADMAP.md`.

## Project Structure

### Documentation (this feature)

```text
specs/003-profissionais/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # Fase 0: decisões e alternativas (R1–R11)
├── data-model.md        # Fase 1: Profissional, restrições, ciclo de vida, serviços
├── quickstart.md        # Fase 1: roteiro de validação ponta a ponta
├── contracts/
│   ├── profissionais.md # rotas, corpo, lista, exclusão
│   └── erros.md         # código novo conflict (409)
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

Só o que esta spec cria (+) ou altera (~):

```text
config/
├── settings/base.py               ~ INSTALLED_APPS
└── urls.py                        ~ include de apps.profissionais.urls
apps/core/
├── exceptions.py                  ~ ConflictError, "conflict" em MENSAGENS, details no handler
├── paginacao.py                   + PaginacaoPadrao (20, page_size até 100)
└── tests/
    ├── test_erros.py              ~ ConflictError no envelope
    └── test_paginacao.py          + PaginacaoPadrao (testes unitários)
apps/profissionais/
├── __init__.py                    +
├── apps.py                        +
├── models.py                      + Profissional, Profissao, UF, restrições
├── migrations/0001_initial.py     + gerada por makemigrations
├── serializers.py                 + ProfissionalSerializer, campo de UF
├── services.py                    + conflitos_de_unicidade, criar, atualizar, excluir
├── filtros.py                     + FiltrosProfissionaisSerializer, filtro de lista e ordem
├── views.py                       + ProfissionalViewSet
├── urls.py                        + SimpleRouter
└── tests/
    ├── __init__.py                +
    ├── utils.py                   + dados_validos, cliente autenticado
    ├── test_modelo.py             + restrições no banco
    ├── test_serializers.py        + validação dos campos sem HTTP
    ├── test_services.py           + unicidade e exclusão sem HTTP
    ├── test_criar.py              + 201, 400, 401, campos ignorados
    ├── test_buscar.py             + 200, 404, 401
    ├── test_listar.py             + paginação, ordem, filtros, 400, 404, 401
    ├── test_atualizar.py          + PUT, PATCH, 400, 404, 401, somente leitura
    ├── test_excluir.py            + 204, 404, 401, inativo, recadastro
    ├── test_unicidade.py          + 409 (criar, atualizar, caixa e espaços, corrida simulada)
    ├── test_concorrencia.py       + 2 threads reais (APITransactionTestCase)
    └── test_transversal.py        + 405, credencial em todas as rotas, logs sem dados do cadastro
```

**Structure Decision**: app própria, como o AGENTS.md prevê (`apps/profissionais/`). Paginação e
`ConflictError` vão para `apps/core`, porque a 004 reutiliza as duas.

## Ordem sugerida de implementação

Para o `/speckit-tasks` (cada etapa termina com lint, testes e commit):

1. `ConflictError` no envelope + testes em `test_erros.py` (base do 409).
2. `PaginacaoPadrao` em `apps/core/paginacao.py`, com testes unitários em
   `apps/core/tests/test_paginacao.py` (e testada também pela lista, etapa 7).
3. App `profissionais` com modelo e migration; `INSTALLED_APPS` (compartilhado, commit separado);
   testes das restrições no banco.
4. Serviços (unicidade e exclusão) + testes sem HTTP.
5. Serializer, viewset e rotas; `config/urls.py` (compartilhado, commit separado).
6. US1 criar e buscar: testes de 201, 200, 400, 401, 404 e campos ignorados.
7. US2 lista: filtros, ordem e paginação + testes.
8. US3 atualizar + testes.
9. US4 excluir + testes.
10. US5 unicidade pela API + corrida simulada + teste de concorrência real.
11. Logs sem dados do cadastro (SC-005).
12. README, AGENTS.md, ADRs, `DECISOES_E_ERROS.md`, `ROADMAP.md` e validação pelo
    [quickstart.md](quickstart.md).

## ADRs que a spec vai gerar

Escritos no fim da spec, em `docs/adr/`, com linha no índice de `docs/DECISOES_E_ERROS.md`.

| Nº previsto | Título | Base |
| --- | --- | --- |
| 0016 | Cadastro de profissionais com nome social, campos planos e listas fechadas | [R1](research.md#r1-app-modelo-e-campos-adr), [R4](research.md#r4-serializer-e-validação-de-entrada) |
| 0017 | Unicidade de registro e e-mail com restrição parcial no banco e 409 `conflict` | [R2](research.md#r2-unicidade-de-registro-e-e-mail-adr), [R8](research.md#r8-envelope-do-409) |
| 0018 | Exclusão lógica e recusa por consultas futuras (regra para a 004) | [R3](research.md#r3-exclusão-lógica-adr) |
| 0019 | Lista paginada, ordenada com collation ICU e filtrada sem dependências | [R5](research.md#r5-paginação-adr-junto-com-r6-e-r7) a [R7](research.md#r7-filtros-sem-django-filter) |

Melhorias a registrar: confirmar ICU no PostgreSQL de produção (005); schema OpenAPI destas rotas
(005, junto de M-004 e M-009).

## Complexity Tracking

Nenhuma violação a justificar.
