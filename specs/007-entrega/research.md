# Research: Documentação de entrega do desafio (spec 007)

Pesquisa feita em 2026-12-14 sobre o repositório na branch `007-entrega` (base `d94cf0c`, igual à
`main` depois do PR #10) e sobre o GitHub (`gh`). Nenhum item ficou como NEEDS CLARIFICATION.

## R1. Fontes da seção "Uso de IA e Refatoração"

**Decisão**: as fontes são, nesta ordem: (1) os E-001 a E-032 de `docs/DECISOES_E_ERROS.md`, pelo
campo "Origem"; (2) os achados de revisão registrados no mesmo arquivo (E-0xx e M-0xx que citam
`/code-review` ou `/speckit-analyze`) e as seções "Desvios do `tasks.md`"; (3) os `handoff.md` das
specs 002 a 006; (4) a descrição dos PRs #2 a #10 e os 2 comentários de revisão do PR #4.

**Fatos levantados**:

- No GitHub, nenhum PR tem revisão formal (`pulls/N/reviews` vazio nos PRs #2 a #6 e #9); só o
  PR #4 tem 2 comentários, com os achados `nit` do `/code-review high` e a segunda revisão. As
  revisões dos demais PRs estão registradas no repositório (E-014, E-017 a E-020, E-024, E-025,
  E-030, E-031 e M-040 a M-044) e nas descrições dos PRs.
- Dos 32 erros, **28 têm um agente como origem ou coautor**; ficam fora, por origem só no
  ambiente, na plataforma ou numa dependência: E-003, E-013, E-016 e E-022. Os E-026, E-027 e
  E-028 têm origem compartilhada (agente e pessoa responsável ou plataforma) e entram, com a
  parte de cada um dita como está no registro.
- Todo E-0xx com agente cita o **Claude Code**. Nenhum cita o Codex (ver R2).

**Inventário por categoria do desafio** (candidatos; a seção usa 1 ou 2 por categoria):

| Categoria | Candidatos (E-0xx) | O que a IA gerou | Como foi corrigido |
| --- | --- | --- | --- |
| Segurança | E-010, E-018, E-028 | rota protegida com 403 no lugar de 401; cancelamento depois do início por corrida de trava; instrução que levou a colar a conexão do banco no chat | autenticação JWT padrão com `WWW-Authenticate`; conferência depois da trava; troca da senha e regra de segredo sem eco |
| Modelagem | E-014, E-019, E-015 | atualização que reativava cadastro excluído; troca de profissional a menos de 1 min; nome de índice acima do limite | trava e `update_fields`; janela conferida quando o início ou a pessoa muda; nome encurtado |
| Testes | E-021, E-032, E-002 | teste de guarda das rotas públicas vermelho; teste do 502 intermitente pelo `request_id`; verificação da imagem que passava pelo entrypoint | lista de rotas públicas atualizada; comparação pelo código e não pelo texto; verificação sem o entrypoint |
| Tipagem | E-029 | `UUIDField` do DRF aceitava o inteiro `123` como carteira e gravava um UUID inventado | campo próprio que só aceita texto no formato UUID, com teste |
| Outras (robustez) | E-004, E-006, E-017, E-023, E-024, E-030, E-031 | 500 em requisição malformada, em token de conta apagada, em data extrema e no webhook; diagnóstico de banco errado; prazo da Asaas consumido pela trava | envelope 400/401, conversão segura, mensagens certas, 200 com aviso, prazo contado depois da trava |

**Ajuste na spec**: o caso-limite da spec dizia que não havia caso de tipagem registrado. O E-029
é um caso de tipagem (tipo do dado de entrada); a spec passa a citá-lo, e a pessoa responsável
confirma a classificação na revisão (FR-006).

**Decisões em que a pessoa responsável decidiu diferente da IA** (fatos registrados; o relato dela
completa): na revisão do PR #9, ela mandou corrigir só os achados 1 e 3 e transformar 2, 4, 5 e 6
em melhorias (handoff da 006); na 006, delegou as 5 clarificações à recomendação do agente; o
M-039 foi documentado sem mudar código por decisão dela. Onde ela rejeitou uma sugestão da IA, só
ela sabe: entra no relato dela (FR-006).

**Alternativas consideradas**: usar o histórico das conversas com os agentes (rejeitado: não é
fonte registrada, não é público e pode conter dado que não deve ir ao README); usar só os E-0xx
(rejeitado: perde os achados de revisão que viraram M-0xx).

## R2. Participação do Codex e do Spec Kit

**Decisão**: a seção diz o que os registros mostram e deixa o resto para o relato da pessoa
responsável.

**Fatos**: o Spec Kit 1.0.6 foi iniciado com a integração do Codex (`.specify/init-options.json`:
`"ai": "codex"`), e o `AGENTS.md` define o revezamento entre Claude Code e Codex com o handoff.
Todos os 5 `handoff.md` (specs 002 a 006) foram escritos pelo Claude Code (Opus 5.5), e os 342
commits com coautoria de agente citam o Claude Code. Não há registro de sessão do Codex.

**Consequência para o texto**: "Codex configurado como segundo agente do revezamento (AGENTS.md),
sem sessão registrada" é o que os registros sustentam; se a pessoa responsável usou o Codex fora
do repositório (por exemplo, para revisar), ela acrescenta.

## R3. Lugar das seções novas no README

**Decisão**: nenhuma seção existente é reescrita; as novas entram assim (README de 818 linhas em
14/12/2026, alvo de até cerca de 950):

1. Logo depois da tabela de endereços do topo: um bloco **"Para quem avalia"** de 5 a 8 linhas,
   com links-âncora para os 4 itens obrigatórios e para LGPD, ambientes e arquitetura (SC-001).
2. **"Testes, cobertura e lint"** (existente): ganha o parágrafo de `APITestCase` e o comando de
   uma app (FR-011).
3. **"Deploy e produção"** (existente): ganha a subseção **"Rollback"**, que substitui o item de
   rollback do fim de "O que esperar do plano gratuito" por um resumo com link (FR-009).
4. Depois de "Deploy e produção": **"Ambientes"** (FR-012).
5. Antes de "Documentação": **"Decisões técnicas"** (FR-010), **"LGPD e dados pessoais"**
   (FR-014, FR-015) e **"Uso de IA e Refatoração"** (FR-004 a FR-007), nessa ordem.
6. **"Documentação"** (existente): links para `docs/ARQUITETURA.md` e `specs/007-entrega/`.

**Alternativas**: arquivos próprios em `docs/` para LGPD e ambientes (rejeitado no clarify);
índice completo do README (rejeitado: o GitHub já mostra o sumário automático; o bloco "Para quem
avalia" basta).

## R4. Seleção das decisões técnicas

**Decisão**: 15 linhas, uma por decisão, agrupadas pelas 8 áreas do FR-010; link para o índice
completo (39 ADRs, mais o 0040 desta spec).

| Área | ADRs |
| --- | --- |
| Stack e banco | 0009 (PostgreSQL 17 em todos os ambientes, nunca SQLite), 0001 (settings por ambiente) |
| Autenticação e proteção | 0010 (JWT sem rotação nem revogação), 0012 (CORS por lista), 0028 (limites com cache em banco) |
| Formato de erro | 0004 (envelope único), 0005 (identificador da requisição) |
| Exclusão e cancelamento lógicos | 0018, 0022 |
| Sobreposição de consultas | 0021 (trava na pessoa profissional) |
| Deploy, CI e ambientes | 0026 (deploy pela CI no commit exato), 0040 (produção única, staging documentado) |
| Documentação da API | 0031 (OpenAPI com drf-spectacular) |
| Asaas | 0033 (porta com mock padrão), 0037 (CPF/CNPJ só em trânsito) |

O motivo de cada linha sai da seção "Decisão" do ADR, encurtado; nenhum motivo novo.

## R5. Resumo do rollback

**Decisão**: tabela de 4 linhas (os 4 caminhos de `docs/ROLLBACK.md`) e 3 números: rollback pelo
painel alcança os **2 deploys anteriores**; a restauração do Neon alcança **6 h**; o ensaio de
2026-12-11 levou **44 s** do clique ao health com o SHA anterior, com 104 chamadas ao health todas
200. Mais a regra de migrations (só acrescentar; remover coluna só no deploy seguinte) e a linha
"segredo exposto por engano". Fonte: `docs/ROLLBACK.md` e README "O que esperar do plano
gratuito".

## R6. LGPD: o que é feito e o que não é

**Feito** (fonte): nome social como identificação, sem nome civil (constituição P5, ADR 0016);
consulta guarda só o nome social da pessoa atendida (ADR 0020); CPF/CNPJ de quem paga só em
trânsito, nunca guardado nem em log (ADR 0037); logs em JSON sem senha, token, corpo nem dado
pessoal, e exceção sem a mensagem (ADR 0014); exclusão e cancelamento lógicos, para histórico
(ADRs 0018, 0022); segredos só em variável de ambiente, teste que varre o repositório atrás de
chave e token (spec 006); dados fictícios nos testes e nos exemplos.

**Não feito** (fonte): sem política de retenção dos cadastros inativos e das consultas antigas
(M-012, M-015); a exclusão lógica **mantém** os dados de quem saiu; sem rota para a pessoa titular
pedir acesso ou exclusão dos próprios dados; sem registro de consentimento; a busca pelos dados de
uma pessoa no backup do Neon segue o prazo de 6 h da restauração. A seção não afirma conformidade
com a LGPD.

## R7. Ambientes e o staging que não existe

**Fatos**: hoje existem o ambiente local (Docker Compose, `APP_ENV=development`) e produção
(Render Free + Neon Free, `APP_ENV=production`). `config/settings/production.py` aceita
`APP_ENV=staging` e `production`; nada mais está pronto para staging.

**Passos que faltariam** (para a M-045): (1) branch `staging` do banco no Neon, criada a partir da
produção ou vazia; (2) segundo serviço Web no Render, com a mesma imagem, `APP_ENV=staging`,
`DATABASE_URL` da branch nova e segredos próprios (`DJANGO_SECRET_KEY` diferente); (3) job na CI
que publica no staging a cada push numa branch (por exemplo, `staging`) ou em todo PR, com o mesmo
roteiro do job `deploy` (migrate, `createcachetable`, `conferir_banco`, gancho, health); (4)
ambiente `staging` no GitHub com os segredos dele; (5) regra de promoção: só vai à `main` o que
passou no staging. Custo estimado: 1 a 2 dias de trabalho. Limites dos planos gratuitos devem ser
conferidos antes (não confirmados nesta pesquisa: número de serviços gratuitos no Render e de
branches no Neon), e o texto não traz número que não foi conferido.

**Por que não agora**: prazo de 18/12/2026, e a `main` fica congelada durante a avaliação (21 a
31/12); um ambiente novo é superfície nova a manter sem uso previsto. Vira o ADR 0040 e a M-045.

## R8. Conteúdo de `docs/ARQUITETURA.md`

**Fatos do código** (conferidos em `config/settings/base.py` e `AGENTS.md`):

- Apps: `core`, `profissionais`, `consultas`, `pagamentos`, com as responsabilidades da seção
  "Estrutura" do `AGENTS.md`.
- Ordem dos middlewares: `RequestIdMiddleware` → `AccessLogMiddleware` → `SecurityMiddleware` →
  `CorsMiddleware` → `CommonMiddleware` → `CsrfViewMiddleware` → `XFrameOptionsMiddleware`.
- DRF: `JWTAuthentication` e `IsAuthenticated` por padrão; `api_exception_handler` monta o
  envelope; limites por escopo; schema por `AutoSchemaLacrei`.
- Fluxo da cobrança: pedido → serializer → `services.py` (trava na consulta, uma cobrança ativa) →
  porta → mock ou sandbox (10 s) → gravação → resposta; webhook com `asaas-access-token` →
  máquina de estados → 200.

**Decisão**: 3 seções (apps, caminho de uma requisição, fluxo da cobrança), com diagramas em
texto (blocos de código ou Mermaid, que o GitHub desenha) e links para os ADRs; até cerca de 150
linhas. **Observação**: a descrição do PR #9 cita "ARQUITETURA" na documentação, mas o arquivo não
existe; esta spec o cria.

## R9. Como validar uma spec só de documentação

**Decisão**: cinco conferências, todas no quickstart:

1. **Escopo do diff**: `git diff --name-only main...HEAD` só lista `README.md`, `docs/**`,
   `AGENTS.md` e `specs/007-entrega/**` (SC-005).
2. **Links relativos**: um script de conferência no scratchpad (não versionado) lê o README e os
   `.md` de `docs/`, extrai os links relativos e confere que o arquivo existe; as âncoras do
   bloco "Para quem avalia" são conferidas abrindo o README no GitHub, na branch do PR (SC-003).
3. **Segredos**: `poetry run python manage.py test apps.pagamentos.tests.test_transversal`
   (teste que lê todo arquivo versionado) e a busca do host de produção da Asaas nos arquivos
   alterados (FR-021).
4. **Suíte e lint**: a CI do PR com a mesma contagem da `main` (722 testes) (SC-006); localmente,
   `ruff check` e `ruff format --check` (nada de Python muda, mas o fluxo pede).
5. **Fatos**: cada número e identificador citado é conferido contra a fonte (SC-008), no
   `/speckit-converge`.

**Alternativa rejeitada**: acrescentar um verificador de links à CI ou um teste que leia o README:
muda `.github/workflows/` ou `apps/`, fora do FR-001.

## R10. Registro da revisão da pessoa responsável

**Decisão**: a tarefa da seção de IA tem dois passos: o rascunho do agente (commit próprio) e a
revisão da pessoa responsável. A revisão é registrada no `handoff.md` da 007 (data, o que mudou) e
na descrição do PR ("Seção revisada pela pessoa responsável em <data>"). O README não traz
"revisado por", porque a seção já é escrita como relato dela.

## R11. ADR 0040 e M-045

**Decisão**: ADR 0040 "Produção única, sem staging, com staging documentado", no modelo de
`docs/adr/0000-modelo.md`, com: contexto (desafio aceita "como seria"; prazo; congelamento);
opções (staging no Render + Neon agora; só documentar; preview por PR); decisão (só documentar);
do que abrimos mão (versão conferida num ambiente igual antes de ir ao ar; hoje o que protege é a
CI, o health no deploy e o rollback de 44 s); quando revisitar (se o projeto continuar depois da
avaliação, ou ao primeiro defeito que só aparece em produção). Linha no índice e M-045 em
`docs/DECISOES_E_ERROS.md`.

## R12. AGENTS.md

**Decisão**: uma frase no parágrafo "Stack e versões": a spec 007 não acrescenta dependência nem
muda código; acrescenta `docs/ARQUITETURA.md` e as seções do README. A estrutura do `AGENTS.md` já
prevê `docs/ARQUITETURA.md`; nada mais muda. Feito neste plano, como nas specs anteriores.
