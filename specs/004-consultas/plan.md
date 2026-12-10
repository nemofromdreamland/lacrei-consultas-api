# Implementation Plan: Agendamento de consultas e busca por profissional

**Branch**: `004-consultas` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/004-consultas/spec.md`

## Summary

Criar as consultas numa app nova `apps/consultas/`, sob `/api/v1/consultas/`, com o token da 002,
e fechar as pendências da 003 sobre exclusão de profissionais.

- **Modelo `Consulta`**: UUID, pessoa profissional (chave estrangeira `PROTECT`), início com fuso,
  duração em minutos (15–240, padrão 50), fim guardado e recalculado pelo serviço, nome social da
  pessoa atendida (único dado dela, P5), situação `agendada`/`cancelada` e datas de controle.
- **Sobreposição (M-002)**: intervalos `[inicio, fim)` de consultas agendadas da mesma pessoa
  profissional não se cruzam; 409 `conflict`. Garantida por trava (`select_for_update`) na linha
  da pessoa profissional, que também resolve a corrida entre agendamento e exclusão.
- **Ciclo de vida**: só consulta agendada que ainda não começou pode ser remarcada ou cancelada;
  cancelamento lógico pelo `DELETE` (204), a consulta continua na busca e na lista.
- **Lista e busca por profissional**: paginação da 003 (`PaginacaoPadrao`), ordem por início,
  filtros `profissional`, `inicio_de`, `inicio_ate` e `situacao` validados por serializer, só na
  ação `list`, sem `django-filter`.
- **Pendência da 003**: `excluir_profissional` passa a travar o cadastro e responder 409 enquanto
  houver consulta agendada não terminada; consulta nova não aponta para cadastro inativo (400).

Nenhuma dependência nova. Detalhes e alternativas em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 5.2 LTS, DRF 3.18, psycopg 3, simplejwt 5.5 e
django-cors-headers 4.9 (das specs 001 e 002). Nenhuma nova.

**Storage**: PostgreSQL 17. Uma tabela nova (`consultas_consulta`) com chave estrangeira para
`profissionais_profissional`, 2 restrições de checagem e 2 índices
([data-model.md](data-model.md)). Nenhuma extensão do PostgreSQL. Nenhuma migration nova em
`profissionais`.

**Testing**: `APITestCase` contra PostgreSQL, `coverage` com `fail_under = 70`;
`APITransactionTestCase` com 2 threads para as duas corridas reais ([R10](research.md#r10-testes))

**Target Platform**: contêiner Linux (`python:3.13-slim`) com gunicorn, como na 001

**Project Type**: web service (API REST)

**Performance Goals**: sem meta nova. Escala esperada de milhares a dezenas de milhares de
consultas; índice `(profissional_id, inicio)` para sobreposição e busca por profissional; lista
paginada (até 100 por página) com `select_related` da pessoa profissional
([R12](research.md#r12-desempenho-e-índices)).

**Constraints**: nenhum `AllowAny`; todo texto do corpo passa por serializer com
`SanitizedCharField` (P3); na query string, filtros e ordem passam por serializer, parâmetros
vazios e desconhecidos são ignorados; nenhum dado da consulta em log; sem SQL próprio (travas com
`select_for_update` do ORM); regras no serviço com `agora` injetável; nenhum arquivo compartilhado
além dos listados abaixo

**Scale/Scope**: 1 app, 1 modelo, 1 migration, 6 operações HTTP em 2 rotas, 1 mudança de regra
na exclusão de profissionais, 0 códigos de erro novos

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Ruff sem exceção nova; type hints em `services.py` e `filtros.py` de consultas e na função alterada de profissionais. |
| **P2 Testes** | ✅ | `APITestCase` para cada operação: caminho feliz, 400, 404, 401 e 409 (sobreposição, consulta iniciada ou cancelada, exclusão de profissional). Corridas provadas por testes reais com threads. PostgreSQL. Datas relativas a `timezone.now()`. |
| **P3 Segurança** | ✅ | Rotas só com autenticação (padrão global da 002). Corpo validado por serializer; o único texto livre (`nome_social_pessoa_atendida`) usa `SanitizedCharField`; `profissional` é `UUIDField`, `inicio` é `DateTimeField`, `duracao_minutos` é inteiro com faixa, `situacao` do filtro é `ChoiceField`: nenhum texto livre entra por eles. Query string validada por serializer. Só ORM. Nenhum dado da consulta em log ([R11](research.md#r11-logs-do-domínio)). |
| **P4 JSON padronizado** | ✅ | 400 e 409 pelos códigos existentes (`validation_error`, `conflict`), com motivo em `details` escrito pelo serviço ([contracts/erros.md](contracts/erros.md)); 401, 404, 405 e 429 pelos handlers existentes. |
| **P5 Linguagem inclusiva e dados mínimos** | ✅ | Da pessoa atendida, só o nome social (clarify); sem nome civil, documento, contato ou texto livre sobre o atendimento; o nome da pessoa atendida não é filtro (fora da URL). Mensagens novas neutras ("pessoa profissional", "pessoa atendida"). **Ponto de atenção**: consultas guardam o nome social da pessoa atendida sem prazo; retenção entra como melhoria, junto da M-012. |
| **P6 Commits** | ✅ | Branch `004-consultas`; um commit por tarefa; `config/**` em commits separados. |
| **P7 Documentação viva** | ✅ (schema OpenAPI ainda não vigente) | README (rotas novas, exemplos, mudança na exclusão de profissionais), ADRs, `DECISOES_E_ERROS.md` (M-002 resolvida). **Schema OpenAPI**: pela seção Vigência, vale a partir da 005; até lá o contrato vive em [contracts/](contracts/), e a 005 DEVE documentar também estas rotas. |
| **P8 Simplicidade** | ✅ | Nenhuma dependência; sem `django-filter`, sem `django.contrib.postgres` nem extensão `btree_gist` ([R2](research.md#r2-sobreposição-e-exclusão-serializadas-por-trava-na-pessoa-profissional-adr)). Nada além do que a spec pede (sem situação "realizada", sem agenda de disponibilidade). |
| **Restrições de Produção** | ✅ | Nada muda em `production.py`; o `check --deploy` da CI continua sem alertas. |
| **Fluxo de Desenvolvimento** | ✅ | specify → clarify (5 perguntas) → plan concluídos; seguem tasks → analyze → implement. |

**Resultado do gate**: aprovado para a Fase 0 e a Fase 1, sem violações a justificar.

### Reavaliação após a Fase 1

Depois de [data-model.md](data-model.md), [contracts/](contracts/) e [quickstart.md](quickstart.md),
nenhum conflito novo. Três achados da pesquisa entraram no desenho em vez de virar risco:

- `UUIDField` e `DateField` do DRF recusam string vazia com 400; como a spec manda ignorar
  parâmetro vazio, o filtro só valida os parâmetros preenchidos
  ([R6](research.md#r6-filtros-da-lista-sem-django-filter));
- `select_for_update()` com `select_related` trava também a pessoa profissional e quebraria a
  ordem das travas; a releitura travada da consulta não usa `select_related`
  ([R2](research.md#r2-sobreposição-e-exclusão-serializadas-por-trava-na-pessoa-profissional-adr));
- coluna gerada para `fim` não é aceita pelo PostgreSQL (`timestamptz + interval` não é imutável);
  `fim` é gravado pelo serviço ([R1](research.md#r1-app-modelo-e-campos-adr)).

## Dependências

Nenhuma nova. Fora da lista, de propósito: `django-filter` (como na 003) e
`django.contrib.postgres` com `btree_gist` ([R2](research.md#r2-sobreposição-e-exclusão-serializadas-por-trava-na-pessoa-profissional-adr)).
Toda dependência nova exige confirmação.

## Arquivos compartilhados que esta spec cria ou edita

Só estes ficam autorizados sem confirmação (AGENTS.md). Cada um vai em commit separado e é citado
no handoff.

| Arquivo | Ação | Conteúdo |
| --- | --- | --- |
| `config/settings/base.py` | editar | `"apps.consultas"` em `INSTALLED_APPS`. |
| `config/urls.py` | editar | `path("api/v1/", include("apps.consultas.urls"))`. |

Não previsto: `pyproject.toml`, `poetry.lock`, `config/settings/{development,production,test}.py`,
`config/env.py`, `.env.example` (nenhuma variável nova), `Dockerfile`, `docker-compose.yml`,
`docker/entrypoint.sh` (o `migrate` dele já aplica a migration nova) e `.github/workflows/**`.

Outros arquivos (não compartilhados): `apps/consultas/**`, `apps/profissionais/services.py`
(`excluir_profissional`), `README.md`, `AGENTS.md` (stack e estrutura), ADRs em `docs/adr/`,
`docs/DECISOES_E_ERROS.md` e `docs/ROADMAP.md`. Nada muda em `apps/core/`.

## Project Structure

### Documentation (this feature)

```text
specs/004-consultas/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # Fase 0: decisões e alternativas (R1–R12)
├── data-model.md        # Fase 1: Consulta, ciclo de vida, momentos, serviços
├── quickstart.md        # Fase 1: roteiro de validação ponta a ponta
├── contracts/
│   ├── consultas.md     # rotas, corpo, lista, cancelamento, efeito na exclusão
│   └── erros.md         # motivos do 409 e ordem dos erros
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

Só o que esta spec cria (+) ou altera (~):

```text
config/
├── settings/base.py               ~ INSTALLED_APPS
└── urls.py                        ~ include de apps.consultas.urls
apps/profissionais/
└── services.py                    ~ excluir_profissional: trava + recusa por consulta (409)
apps/consultas/
├── __init__.py                    +
├── apps.py                        +
├── models.py                      + Consulta, SituacaoConsulta, restrições, índices
├── migrations/0001_initial.py     + gerada por makemigrations
├── serializers.py                 + ConsultaSerializer
├── services.py                    + validar_inicio, agendar, remarcar, cancelar, tem_consulta_que_impede_exclusao
├── filtros.py                     + FiltrosConsultasSerializer, filtro de lista e ordem
├── views.py                       + ConsultaViewSet
├── urls.py                        + SimpleRouter
└── tests/
    ├── __init__.py                +
    ├── utils.py                   + criar_profissional, dados_validos, consulta pelo ORM, cliente autenticado
    ├── test_modelo.py             + restrições no banco, PROTECT
    ├── test_serializers.py        + validação dos campos sem HTTP
    ├── test_services.py           + janela, sobreposição, estado, exclusão, com agora fixo
    ├── test_agendar.py            + 201, 400, 401, campos ignorados, cadastro inativo
    ├── test_buscar.py             + 200 (agendada e cancelada), 404, 401
    ├── test_sobreposicao.py       + 409, encostadas, outra pessoa profissional, cancelada
    ├── test_listar.py             + paginação, ordem, filtros, histórico de inativo, 400, 404, 401
    ├── test_remarcar.py           + PUT, PATCH, 400, 404, 401, 409 (iniciada, cancelada, horário)
    ├── test_cancelar.py           + 204, 404, 401, 409
    ├── test_exclusao_profissional.py + 409 com consulta futura ou em andamento; 204 com passada ou cancelada
    ├── test_concorrencia.py       + 2 threads reais: sobreposição e agendamento x exclusão
    └── test_transversal.py        + 405, credencial em todas as rotas, logs sem dados da consulta
```

**Structure Decision**: app própria, como o AGENTS.md prevê (`apps/consultas/`). A regra
"consulta que impede a exclusão" mora em `apps/consultas/services.py` e é chamada pelo ponto único
de `apps/profissionais/services.py` ([R8](research.md#r8-exclusão-de-profissional-pendência-da-003)).

## Ordem sugerida de implementação

Para o `/speckit-tasks` (cada etapa termina com lint, testes e commit):

1. App `consultas` com modelo e migration; `INSTALLED_APPS` (compartilhado, commit separado);
   testes das restrições no banco e do `PROTECT`.
2. Serviços (janela, sobreposição, agendar, remarcar, cancelar, consulta que impede exclusão) +
   testes sem HTTP com `agora` fixo.
3. Exclusão de profissional com trava e 409 + testes (`test_exclusao_profissional.py`) e os
   testes da 003 verdes.
4. Serializer, viewset e rotas; `config/urls.py` (compartilhado, commit separado).
5. US1 agendar e buscar: 201, 200, 400, 401, 404, campos ignorados, cadastro inativo.
6. US2 sobreposição pela API.
7. US3 lista e busca por profissional: filtros, ordem, paginação, histórico de inativo.
8. US4 remarcar.
9. US5 cancelar.
10. US6 exclusão de profissional pela API.
11. Concorrência real (sobreposição; agendamento x exclusão).
12. Transversal: 405, 401 em todas as rotas, logs sem dados da consulta (SC-006).
13. README, AGENTS.md, ADRs, `DECISOES_E_ERROS.md`, `ROADMAP.md` e validação pelo
    [quickstart.md](quickstart.md).

## ADRs que a spec vai gerar

Escritos no fim da spec, em `docs/adr/`, com linha no índice de `docs/DECISOES_E_ERROS.md`.

| Nº previsto | Título | Base |
| --- | --- | --- |
| 0020 | Consulta com nome social da pessoa atendida, duração e fim guardado | [R1](research.md#r1-app-modelo-e-campos-adr), [R4](research.md#r4-data-e-hora-fuso-e-formato), [R5](research.md#r5-serializer-e-validação-de-entrada) |
| 0021 | Sobreposição e exclusão de profissional serializadas por trava na pessoa profissional | [R2](research.md#r2-sobreposição-e-exclusão-serializadas-por-trava-na-pessoa-profissional-adr), [R8](research.md#r8-exclusão-de-profissional-pendência-da-003) |
| 0022 | Cancelamento lógico e consulta imutável depois do início | [R3](research.md#r3-regras-de-horário-futuro-janela-de-365-dias-e-consulta-iniciada), [R9](research.md#r9-cancelamento-lógico-adr) |
| 0023 | Busca por profissional como filtro da lista, com histórico de cadastros inativos | [R6](research.md#r6-filtros-da-lista-sem-django-filter) |

Melhorias a registrar (a partir de M-014): restrição de exclusão no banco (`btree_gist`) como
segunda garantia contra sobreposição; retenção dos dados de consultas antigas (nome social da
pessoa atendida), junto da M-012; schema OpenAPI das rotas de consultas (005, junto de M-004,
M-009 e M-011). M-002 passa a "resolvida na 004". Erros a partir de E-015.

## Complexity Tracking

Nenhuma violação a justificar.
