# Escopo da 008-revisao-final (entrada para o `/speckit-specify`)

Escrito em 14/12/2026, enquanto a 007-entrega estava em especificação. Este arquivo é a fonte de
escopo da 008: o `/speckit-specify` lê daqui e gera o `spec.md` **nesta mesma pasta**
(`SPECIFY_FEATURE_DIRECTORY=specs/008-revisao-final`, para não criar outra pasta). A linha da 008
no `docs/ROADMAP.md` entra no mesmo commit do `spec.md`, depois do merge da 007 e com esta branch
rebaseada na `main` (o ROADMAP é editado pela 007 até lá).

## Contexto

- Desafio técnico de Back-end da Lacrei Saúde, versão do Notion conferida em 14/12/2026. Trilha:
  **Voluntariado (Desenvolvimento Back-end)**. Entrega por e-mail até **18/12/2026, 23h59
  (Brasília)**; avaliação de 21 a 31/12/2026.
- Specs 001 a 006 na `main` e em produção (`https://lacrei-consultas-api.onrender.com`). A 007
  completa a documentação que o desafio exige (Uso de IA, rollback, decisões, LGPD, arquitetura,
  ambientes).
- A 008 começa a revisão **depois do merge da 007**: ela revisa o resultado final da `main`.
  Especificação, clarify, plan e tasks podem ser feitos antes, neste worktree, escrevendo só nesta
  pasta (regra de trabalho em paralelo do `AGENTS.md`).

## Objetivo

Revisar o projeto inteiro contra o desafio e contra a qualidade que o projeto se impôs
(constituição, `AGENTS.md`), corrigir e aperfeiçoar o que a revisão encontrar, preparar o acesso de
quem avalia e responder, com evidência, **se a aplicação está pronta para a entrega**.

## Entregas

### 1. Matriz do desafio com evidência (`specs/008-revisao-final/revisao.md`)

Uma linha por item do desafio, com: onde está (seção, arquivo, ADR, link), a evidência (comando
rodado e resultado, link de produção, execução da CI) e a situação (ok, parcial, falha). O PDF do
desafio não está no repositório; os itens são estes:

- **CRUD**: pessoas profissionais (nome social, profissão, endereço, contato); consultas (data e
  pessoa profissional como chave estrangeira); busca de consultas pelo ID da pessoa profissional;
  todos os retornos em JSON.
- **Segurança**: sanitização e validação; proteção contra SQL Injection; CORS configurado;
  autenticação (JWT); logs de acesso e de erro; credenciais fora do Git, só `.env.example`.
- **Tecnologias**: Python 3.13, Django 5 + DRF, Poetry, PostgreSQL, Docker, GitHub Actions, Ruff.
- **Testes**: `APITestCase`; cobertura mínima de 70% medida com `coverage`; CRUD de consultas, CRUD
  de profissionais, erros e autenticação (requisição inválida, dados ausentes, 401/403).
- **Pipeline**: lint (Ruff), testes, build da imagem, deploy (opcional).
- **Deploy (opcional)**: staging e produção.
- **Documentação obrigatória**: README com setup local e com Docker; como rodar o projeto; como
  rodar os testes com `APITestCase` e medir a cobertura; fluxo de deploy (CI/CD); justificativas
  técnicas; seção "Uso de IA e Refatoração"; fluxo de rollback no README; erros encontrados,
  decisões e melhorias registrados no repositório.
- **Bônus**: integração com a Asaas para split (mock, arquitetura ou real); documentação da API
  (Swagger, Redoc ou Postman).
- **Entrega**: repositório público no GitHub; link do deploy.

### 2. Revisão por área, com achados classificados

Cada achado recebe gravidade: **crítica** (reprova um item obrigatório ou expõe segredo ou dado
pessoal), **alta** (erro funcional ou de documentação que quem avalia percebe), **média** ou
**baixa**. Áreas:

- **Segurança**: segredos em todo o histórico do Git (não só na versão atual); alertas do
  Dependabot e do code scanning pelo `gh api`; `/security-review`; OWASP API Top 10 aplicado às
  rotas (inclusive o fato de toda conta autenticada ver todos os dados, que precisa estar
  justificado na documentação); `check --deploy`; cabeçalhos de segurança, CORS e limites
  conferidos **em produção**; logs de produção sem dados pessoais.
- **Código**: ruff; type hints e docstrings; código morto; duplicação; regras fora de
  `services.py`; nenhum `# noqa` sem justificativa; nenhum SQL cru.
- **Testes**: cobertura por arquivo e linhas não cobertas que importam; testes que dependem de
  horário ou de ordem; tempo da suíte; nome de teste que não descreve o comportamento.
- **API**: rotas, status e códigos de erro consistentes entre as apps; mensagens em português do
  Brasil com linguagem neutra; paginação e filtros iguais; schema OpenAPI com exemplos em todas as
  operações.
- **Docker e CI**: imagem sem usuário root, `.dockerignore`, tamanho da imagem; actions com versão
  fixa, permissões mínimas, tempo dos jobs; o `docker compose up --build` do README funcionando do
  zero.
- **Documentação**: números do README (testes, cobertura, versões) iguais aos da última CI; links
  relativos funcionando no GitHub; ADRs com "Do que abrimos mão"; índice do
  `docs/DECISOES_E_ERROS.md` completo; `AGENTS.md` fiel ao código.

### 3. Correções e aperfeiçoamentos

- Todo achado crítico ou alto é corrigido. Médios e baixos: corrigidos se o risco for baixo; se não,
  viram melhoria M-0xx com motivo.
- **Triagem das melhorias registradas** (M-001 a M-044 em `docs/DECISOES_E_ERROS.md`): cada uma
  fica implementada, adiada com motivo ou descartada com motivo. Candidatas de valor para a
  avaliação: M-030 (endereço real de quem chama no Render; hoje os limites podem ser contados
  juntos para todas as pessoas, o que afeta quem avalia), M-026 (conferências no início do job
  `deploy`), M-028 (limites do schema lidos das settings), M-029 (teste sem depender do PyYAML
  transitivo), M-035 (limite de corpo JSON nas rotas antigas), M-022 (Swagger UI sem script de
  terceiro; exige dependência nova e confirmação).
- Dependência nova continua exigindo confirmação. Sem migration, salvo achado que a exija.

### 4. Facilidades para quem avalia

- **Tabela "Checklist do desafio" no README**: cada item da matriz aponta para onde está, para a
  pessoa conferir item por item sem ler o README inteiro.
- **Seção "Teste em 2 minutos" no topo do README**: pela Swagger UI de produção (credenciais
  enviadas no e-mail) ou localmente com Docker.
- **Dados de demonstração**: comando Django (ex.: `carregar_demonstracao`) que cria pessoas
  profissionais, consultas, conta de recebimento e cobrança (mock), todos fictícios (nomes
  inventados, e-mails `@example.com`), sem duplicar se rodar de novo, com testes. Serve também para
  quem roda localmente.
- **Conta de avaliação em produção**: usuário comum (não superusuário), criado ou atualizado por
  comando com a senha lida de variável de ambiente, nunca do código nem de argumento. Um job
  manual da CI (`workflow_dispatch`, environment `producao`) roda os dois comandos em produção;
  arquivo e nome do job decididos no plan. A senha vem de um secret do environment (ex.:
  `AVALIACAO_SENHA`), cadastrado com `gh secret set` (lê sem eco); é a única ação manual prevista.
  O mesmo job, com uma opção, desativa a conta depois da avaliação (a partir de 01/01/2027).
- **Teste de fumaça do fluxo completo**: script que percorre token → profissional → consulta →
  conta de recebimento → cobrança (mock) → webhook → busca por profissional, contra o ambiente
  local e contra produção (com a conta de avaliação). O resultado é evidência da matriz.
- **Verificação como pessoa de fora**: clone limpo numa pasta nova seguindo o README ao pé da
  letra, e a Swagger de produção numa janela anônima seguindo os passos do e-mail.

### 5. Veredito e e-mail

- **Critérios do veredito**, fixados antes da revisão: todos os itens obrigatórios da matriz ok com
  evidência; nenhum achado crítico ou alto aberto; CI verde na `main`; produção respondendo com o
  commit da `main`; clone limpo e teste de fumaça ok. O veredito ("pronto" ou "não pronto", com o
  que falta) fica no fim do `revisao.md`.
- **E-mail de entrega**: o texto é devolvido **na conversa da sessão** que fechar a spec, **não fica
  salvo** em nenhum arquivo do repositório. Assunto no formato do desafio
  (`[Desafio Técnico - Back-end - Voluntariado] - <nome>`); corpo com 3 ou 4 destaques, link do
  repositório, link da Swagger de produção, link da tabela de checklist, os passos de teste, aviso
  da primeira chamada lenta do plano gratuito, marcador `<senha>` e marcador para o texto de
  motivação.

## Regras de execução

- O `tasks.md` começa com as tarefas de revisão; cada achado vira tarefa nova no mesmo arquivo, com
  commit próprio, lint e testes (como o `/speckit-converge` faz).
- Mudanças em arquivos compartilhados em commits separados, citadas no handoff.
- **Congelamento**: a partir de 18/12/2026, 12h, só entram correções que bloqueiam a entrega; o
  resto vira M-0xx documentada.
- Fora do escopo: staging de verdade (fica documentado pela 007), mudanças de regra de negócio.
