<!--
Sync Impact Report
- Versão: 1.1.0 → 1.2.0 (MINOR: amplia a regra de P3 com uma exceção explícita, mesmo critério
  da 1.1.0 para a exceção de P4)
- Princípios alterados: III. Segurança (senhas passam por serializer com tamanho máximo, mas não
  são alteradas nem recusadas pela regra de texto; continuam proibidas em exibição, texto
  guardado e log)
- Seções adicionadas: nenhuma
- Seções removidas: nenhuma
- Templates verificados: .specify/templates/plan-template.md ✅ (gate genérico, sem mudança);
  spec-template.md ✅; tasks-template.md ✅; checklist-template.md ✅; constitution-template.md ✅
  (nenhum cita princípios específicos)
- Artefatos dependentes: specs/002-seguranca-auth-logs (spec.md Clarifications e FR-017,
  plan.md Constitution Check, research.md R6, tasks.md T029) passam a citar a 1.2.0 em vez de
  "isenção sem emenda"; registro da emenda em docs/DECISOES_E_ERROS.md (seção "Emendas da
  constituição")
- TODOs: nenhum

Histórico: 1.0.0 (2026-12-08) — ratificação inicial, P1–P8, Restrições de Produção e Fluxo de
Desenvolvimento. 1.1.0 (2026-12-08) — P4 com 503 e exceção do health; seção Vigência.
1.2.0 (2026-12-09) — P3 com exceção da senha na regra de texto (achado D1 do /speckit-analyze
da spec 002).
-->
# Constituição da API de Gerenciamento de Consultas – Lacrei Saúde

## Core Principles

### I. Qualidade de código

- O código DEVE passar em `ruff check .` e `ruff format --check .` sem erros. A CI DEVE falhar
  se qualquer um dos dois falhar.
- O Ruff DEVE habilitar no mínimo as regras E, F, I, B, UP, S, DJ e SIM. Exceções DEVEM ser
  declaradas por arquivo, com comentário justificando.
- Funções públicas de serviços e validadores DEVEM ter type hints.
- NÃO DEVE haver código morto, `print` de depuração nem TODO sem issue associada.

**Justificativa**: lint e formatação automáticos tornam a revisão objetiva e barata.

### II. Testes

- Todo endpoint DEVE ter testes com `rest_framework.test.APITestCase` cobrindo: caminho feliz,
  validação inválida (400), recurso inexistente (404), acesso sem autenticação (401) e, quando
  houver regra de negócio, conflito (409).
- A cobertura total DEVE ser no mínimo 70%; a CI DEVE falhar abaixo disso. A meta é 85% ou mais.
- Os testes DEVEM rodar contra PostgreSQL. SQLite NÃO DEVE ser usado.
- Nenhuma tarefa é considerada pronta sem os testes correspondentes passando.

**Justificativa**: testes no mesmo banco de produção evitam diferenças de comportamento.

### III. Segurança

- Acesso a dados DEVE ser feito exclusivamente pelo ORM do Django. NÃO DEVE haver `raw()`,
  `extra()`, `cursor()` nem SQL montado com strings.
- Toda entrada DEVE ser validada e sanitizada em serializers (texto sem HTML, sem caracteres de
  controle, com tamanho máximo). Views NÃO DEVEM ler `request.data` sem passar por um serializer.
- Exceção única à sanitização: senhas DEVEM passar por serializer com tamanho máximo, mas NÃO
  DEVEM ser alteradas nem recusadas pela regra de texto (HTML, caracteres de controle, espaços nas
  pontas). Senhas NÃO DEVEM ser exibidas, guardadas como texto nem registradas em log.
- CORS DEVE aceitar só as origens listadas na variável de ambiente `CORS_ALLOWED_ORIGINS`.
  `CORS_ALLOW_ALL_ORIGINS` NÃO DEVE ser usado.
- Todo endpoint DEVE exigir autenticação, exceto: obtenção e renovação de token, health check,
  documentação da API e webhook da Asaas (que DEVE exigir um token secreto próprio no header).
- Segredos (SECRET_KEY, senhas, chaves de API) NÃO DEVEM estar no código nem no Git. DEVEM vir
  de variáveis de ambiente, com `.env.example` documentando cada uma.
- Logs NÃO DEVEM conter dados pessoais, corpo de requisição, senhas ou tokens.

**Justificativa**: a API trata dados de saúde; o padrão é negar e expor o mínimo. A senha fica fora
da regra de texto porque o risco que ela combate (marcação ou controle exibidos, guardados ou
registrados) não se aplica a um valor que só é comparado com um hash; alterá-la ou recusá-la
impediria a pessoa de usar a própria senha.

### IV. Respostas em JSON com formato padronizado

- Toda resposta da API DEVE ser JSON, inclusive 404, 405, 429, 500 e rotas fora do DRF.
- Erros DEVEM seguir o envelope
  `{"error": {"code": str, "message": str, "details": object|null, "request_id": str}}`.
- Erros NÃO DEVEM expor stack trace, SQL ou caminhos internos.
- Status HTTP DEVEM ser semânticos: 200, 201, 204, 400, 401, 403, 404, 405, 409, 429, 500, 502,
  503.
- Exceção única ao envelope: o endpoint de saúde, quando o banco de dados está indisponível, DEVE
  responder 503 com o próprio corpo de saúde (`status`, `database`, `environment`, `version`), e
  não com o envelope de erro. Nenhuma outra resposta de erro PODE dispensar o envelope.

**Justificativa**: clientes tratam qualquer erro com um único parser; o `request_id` liga erro e log.
O 503 do health é lido por orquestradores e monitores, que esperam o mesmo formato de corpo em
200 e em 503 para saber qual dependência falhou.

### V. Linguagem inclusiva e dados mínimos

- O nome social DEVE ser o campo principal de identificação da pessoa profissional. Nome civil
  NÃO DEVE ser coletado.
- Textos de API, mensagens de erro e documentação DEVEM usar linguagem neutra e respeitosa.
- Só DEVEM ser coletados os dados necessários para a funcionalidade (minimização, LGPD).

**Justificativa**: é a missão da Lacrei Saúde: cuidado e segurança para a comunidade LGBTQIAPN+.

### VI. Commits pequenos e convencionais

- Commits DEVEM seguir Conventional Commits (feat, fix, test, docs, refactor, chore, ci, build),
  com escopo do domínio, ex.: `feat(consultas): bloqueia conflito de horário`.
- Cada commit DEVE deixar lint e testes passando e tratar de um único assunto.
- Cada spec DEVE ser desenvolvida em sua própria branch `NNN-nome` e entrar na `main` por pull
  request com a CI verde.

**Justificativa**: histórico legível permite revisão, `git bisect` e rollback por commit.

### VII. Documentação viva

- O README DEVE ser atualizado na mesma branch que muda setup, comandos, variáveis de ambiente
  ou endpoints.
- Toda decisão técnica relevante DEVE ter um ADR em `docs/adr/NNNN-titulo.md`, no mesmo PR da
  spec que tomou a decisão, com as seções Contexto, Opções consideradas, Decisão, Do que abrimos
  mão e Quando revisitar. "Do que abrimos mão" NÃO PODE ficar vazia. Cada ADR DEVE caber em uma
  página.
- Erros encontrados e melhorias propostas DEVEM ser registrados em `docs/DECISOES_E_ERROS.md` no
  mesmo PR. Esse arquivo DEVE manter o índice dos ADRs.
- A documentação DEVE ser escrita em português do Brasil, com linguagem neutra, números concretos
  em vez de adjetivos ("15 min", não "rápido") e termos técnicos explicados na primeira aparição.
- O schema OpenAPI DEVE ser gerado a partir do código e descrever todos os endpoints e respostas
  de erro.

**Justificativa**: quem chega depois (pessoa ou agente) precisa entender o porquê sem a conversa.

### VIII. Simplicidade

- Recursos nativos de Django e DRF DEVEM ser preferidos a dependências novas. Toda dependência
  nova DEVE ser justificada em `docs/DECISOES_E_ERROS.md`.
- NÃO DEVE ser implementado nada fora do escopo das specs (sem funcionalidades especulativas).

**Justificativa**: cada dependência e funcionalidade é código a manter e superfície de ataque.

## Restrições de Produção

- `DEBUG` DEVE estar desligado em produção.
- `ALLOWED_HOSTS` DEVE ser explícito.
- `manage.py check --deploy` DEVE rodar sem alertas com as settings de produção.

## Vigência

Algumas regras só fazem sentido depois que a infraestrutura correspondente existe. Elas passam a
valer nas specs abaixo; antes disso, as specs DEVEM registrar no Constitution Check que a regra
ainda não está vigente, citando esta seção.

- **`manage.py check --deploy` sem alertas** (Restrições de Produção): vale a partir da spec 002,
  que coloca a checagem na CI antes de existir ambiente de produção (spec 005).
- **Schema OpenAPI** (P7, último item): vale a partir da spec 005, que DEVE documentar também o
  endpoint de saúde e as respostas de erro da spec 001.

As demais regras desta constituição valem desde a ratificação.

## Fluxo de Desenvolvimento

- Toda spec DEVE seguir o fluxo do Spec Kit: specify → clarify → plan → tasks → analyze →
  implement.
- `/speckit-analyze` DEVE ser executado antes de `/speckit-implement`, e achados CRITICAL DEVEM ser
  resolvidos antes de implementar.
- Revisões de PR DEVEM verificar conformidade com esta constituição.

## Governance

- Esta constituição prevalece sobre specs, planos e tarefas. Conflitos DEVEM ser resolvidos
  ajustando a spec ou o plano, nunca ignorando o princípio.
- Emendas DEVEM conter: descrição da mudança, justificativa, incremento de versão semântica e
  registro em `docs/DECISOES_E_ERROS.md`.
- Versionamento: MAJOR remove ou redefine princípio; MINOR adiciona princípio ou seção; PATCH
  esclarece redação sem mudar significado.
- Orientações operacionais para agentes ficam em `AGENTS.md`, subordinado a esta constituição.

**Version**: 1.2.0 | **Ratified**: 2026-12-08 | **Last Amended**: 2026-12-09
