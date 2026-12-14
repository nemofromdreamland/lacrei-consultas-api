# Implementation Plan: Documentação de entrega do desafio

**Branch**: `007-entrega` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/007-entrega/spec.md`

## Summary

Completar a documentação que o desafio da Lacrei Saúde cobra no critério "README completo +
rollback", sem mudar código: quatro itens obrigatórios no README (uso de IA e refatoração,
rollback, decisões técnicas, testes com `APITestCase`) e três opcionais (ambientes, LGPD,
`docs/ARQUITETURA.md`). Prazo de entrega: 18/12/2026, 23h59 (Brasília).

- **README**: um bloco "Para quem avalia" no topo, com âncoras para cada item; acréscimos em
  "Testes, cobertura e lint" e em "Deploy e produção" (subseção "Rollback"); seções novas
  "Ambientes", "Decisões técnicas", "LGPD e dados pessoais" e "Uso de IA e Refatoração"
  ([R3](research.md#r3-lugar-das-seções-novas-no-readme), [contracts/readme.md](contracts/readme.md)).
- **Uso de IA**: fatos levantados pelo agente nas fontes registradas (28 dos 32 E-0xx têm um
  agente como origem; um caso por categoria do desafio, inclusive tipagem pelo E-029), sem
  citar o E-028 (FR-007, revisão de 14/12/2026), rascunho revisado pela pessoa responsável antes da tarefa fechar
  ([R1](research.md#r1-fontes-da-seção-uso-de-ia-e-refatoração), [R2](research.md#r2-participação-do-codex-e-do-spec-kit), [R10](research.md#r10-registro-da-revisão-da-pessoa-responsável)).
- **`docs/`**: `ARQUITETURA.md` novo; ADR 0040 (produção única, staging documentado); em
  `DECISOES_E_ERROS.md`, a seção "Uso de IA" passa a apontar para o README, a linha do ADR 0040
  no índice e a melhoria M-045 (staging) ([R8](research.md#r8-conteúdo-de-docsarquiteturamd), [R11](research.md#r11-adr-0040-e-m-045)).
- **Validação**: diff só nos arquivos permitidos, links relativos conferidos, teste transversal de
  segredos, suíte inteira na CI com 722 testes, fatos conferidos no `/speckit-converge`
  ([R9](research.md#r9-como-validar-uma-spec-só-de-documentação), [quickstart.md](quickstart.md)).

**Nenhuma dependência nova, nenhum arquivo de código, configuração, CI ou migration.**

## Technical Context

**Language/Version**: Markdown no estilo do GitHub (com Mermaid, que o GitHub desenha). Python
3.13 só para rodar a suíte existente e o script de conferência de links no scratchpad.

**Primary Dependencies**: nenhuma nova. As da `main` (specs 001 a 006) continuam iguais.

**Storage**: N/A (nenhuma migration, nenhum dado).

**Testing**: suíte existente com `APITestCase` contra PostgreSQL (722 testes em 14/12/2026,
cobertura 99%), sem teste novo; em especial `apps.pagamentos.tests.test_transversal`, que lê todo
arquivo versionado atrás de chave e token. Conferências de documentação no
[quickstart.md](quickstart.md).

**Target Platform**: leitura no GitHub (repositório público) e, para quem clona, em qualquer
editor de Markdown.

**Project Type**: documentação de um web service (API REST) já entregue.

**Performance Goals**: quem avalia acha os 4 itens obrigatórios em até 5 min (SC-001).

**Constraints**: só `README.md`, `docs/**`, `AGENTS.md` e `specs/007-entrega/**` mudam (FR-001);
nenhum segredo, dado pessoal real nem o host de produção da Asaas nos textos (FR-021); todo fato e
número com fonte registrada (FR-005, FR-019); seções novas curtas (cerca de 20 linhas para LGPD e
ambientes, uma tela para uso de IA); português do Brasil com linguagem neutra (P5, P7).

**Scale/Scope**: README de 818 para cerca de 950 linhas (4 seções novas, 1 bloco, 2 acréscimos);
1 arquivo novo em `docs/` (`ARQUITETURA.md`, até cerca de 150 linhas); 1 ADR; 3 mudanças em
`docs/DECISOES_E_ERROS.md`; 1 frase no `AGENTS.md`; `docs/ROADMAP.md` com os status.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Situação | Como o plano cumpre |
| --- | --- | --- |
| **P1 Qualidade** | ✅ | Nenhum código muda; `ruff check` e `ruff format --check` continuam limpos (rodados ao fim de cada tarefa, como manda o fluxo). |
| **P2 Testes** | ✅ | Nenhum teste é apagado, pulado ou alterado; a suíte inteira roda na CI do PR com a mesma contagem da `main` (SC-006). A seção de testes do README descreve o que a P2 já exige (FR-011). |
| **P3 Segurança** | ✅ | Textos sem chave, token, senha, conexão de banco nem o host de produção da Asaas; exemplos com marcadores (`<token>`, `'...'`) como manda o handoff da 006; teste transversal de segredos rodado depois de escrever (FR-021). O E-028 não é citado no README (FR-007). |
| **P4 JSON padronizado** | ✅ N/A | Nenhuma resposta da API muda. |
| **P5 Linguagem e dados mínimos** | ✅ | Linguagem neutra; a seção de LGPD descreve a minimização que já existe e diz o que falta, sem prometer conformidade (FR-015). Nenhum dado pessoal real nos exemplos. |
| **P6 Commits** | ✅ | Um commit por tarefa, `docs(<escopo>)`, na branch `007-entrega`, PR para a `main` com a CI verde. |
| **P7 Documentação viva** | ✅ | É o objetivo da spec. ADR 0040 com "Do que abrimos mão" e "Quando revisitar", em uma página; linha no índice; M-045 registrada; números concretos; termos explicados na primeira aparição. Schema OpenAPI não muda. |
| **P8 Simplicidade** | ✅ | Nenhuma dependência; nada fora dos itens 1 a 7 do ROADMAP; staging de verdade fica fora (ADR 0040); verificador de links não entra na CI ([R9](research.md#r9-como-validar-uma-spec-só-de-documentação)). |
| **Restrições de Produção** | ✅ N/A | Nada de configuração muda. |
| **Fluxo** | ✅ | specify → clarify → plan → tasks → analyze → implement → converge; analyze sem CRITICAL antes de implementar. |

**Resultado**: passa, sem violação; Complexity Tracking vazio.

**Re-check depois do design (Phase 1)**: passa. Os contratos ([contracts/](contracts/)) só
descrevem a estrutura dos textos; nenhum deles toca código, configuração ou CI.

## Project Structure

### Documentation (this feature)

```text
specs/007-entrega/
├── spec.md              # especificação e clarificações
├── plan.md              # este arquivo
├── research.md          # Phase 0: fontes, inventário de falhas da IA, decisões de conteúdo
├── data-model.md        # Phase 1: seções, fontes e falhas da IA (o "modelo" de uma spec de documentação)
├── quickstart.md        # Phase 1: como validar a entrega
├── contracts/
│   ├── readme.md        # estrutura obrigatória de cada seção nova ou alterada do README
│   └── docs.md          # estrutura de docs/ARQUITETURA.md, do ADR 0040 e das mudanças em docs/
├── checklists/
│   └── requirements.md  # qualidade da spec
└── tasks.md             # Phase 2 (/speckit-tasks)
```

### Source Code (repository root)

Nenhum arquivo de código muda. Arquivos tocados pela implementação:

```text
README.md                          # bloco "Para quem avalia", 4 seções novas, 2 acréscimos
AGENTS.md                          # 1 frase em "Stack e versões" (feita neste plano, R12)
docs/
├── ARQUITETURA.md                 # novo
├── adr/0040-producao-unica-sem-staging-com-staging-documentado.md   # novo
├── DECISOES_E_ERROS.md            # índice (0040), M-045, seção "Uso de IA" → README
└── ROADMAP.md                     # status da 007 nas fases
```

**Structure Decision**: tudo no README, exceto a arquitetura (arquivo próprio, já previsto na
estrutura do `AGENTS.md`) e o ADR. Os arquivos compartilhados da lista do `AGENTS.md`
(`pyproject.toml`, `poetry.lock`, `config/**`, `docker*`, `Dockerfile`, `.github/workflows/**`)
não mudam.

## Ordem sugerida de implementação

1. Itens obrigatórios primeiro (P1): testes (FR-011), rollback (FR-009), decisões técnicas
   (FR-010), depois o rascunho de uso de IA (FR-004 a FR-008), entregue à pessoa responsável em
   16/12 para revisão.
2. Enquanto a revisão acontece: ADR 0040 e M-045, ambientes (FR-012, FR-013), LGPD (FR-014,
   FR-015), `docs/ARQUITETURA.md` (FR-016, FR-017).
3. Por último: bloco "Para quem avalia" (depende das âncoras finais), revisão incorporada,
   conferências do quickstart, README/ROADMAP/DECISOES atualizados (FR-022).

## Complexity Tracking

Nenhuma violação da constituição.
