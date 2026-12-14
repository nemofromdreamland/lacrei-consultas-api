# Quickstart: validar a documentação de entrega (spec 007)

Roteiro para conferir a 007 antes do PR e no `/speckit-converge`. Pré-requisitos: branch
`007-entrega` atualizada, `poetry install`, Docker com o banco (`docker compose up -d db`) e o
`gh` autenticado.

## 1. Escopo do diff (SC-005, FR-001)

```bash
git fetch origin
git diff --name-only origin/main...HEAD
```

Esperado: só `README.md`, `AGENTS.md`, arquivos em `docs/` e em `specs/007-entrega/`. Qualquer
outro arquivo reprova.

## 2. Links relativos (SC-003, FR-020)

Um script de conferência no scratchpad da sessão (não versionado, rodado com `python -I`) lê o
`README.md` e os `.md` de `docs/`, extrai os links `[texto](caminho)` que não começam com `http`
nem `#`, resolve cada caminho a partir da pasta do arquivo e confere que existe.

Esperado: zero links quebrados. Depois do push, abrir o README da branch no GitHub e clicar em
cada link do bloco "Para quem avalia" (as âncoras só são conferidas lá).

## 3. Segredos e host proibido (FR-021)

```bash
poetry run python manage.py test apps.pagamentos.tests.test_transversal
git diff origin/main...HEAD -- README.md AGENTS.md docs/ | grep '^+' | grep -niE 'postgres(ql)?://|token=|senha=' || echo "nada encontrado"
```

Esperado: testes OK; o `grep` não acha nada nos acréscimos (nenhum valor de conexão, chave ou
token). Conferir também, à mão, que o host de produção da Asaas não aparece nos arquivos
alterados (só pode aparecer em `docs/` como proibido, e esta spec não precisa citá-lo).

## 4. Lint e suíte (SC-006)

```bash
poetry run ruff check . && poetry run ruff format --check .
poetry run coverage run manage.py test --noinput; echo "exit=$?"; poetry run coverage report | tail -1
```

Esperado: lint limpo; 722 testes, OK, `exit=0`; cobertura 99% (a mesma da `main`). A CI do PR
precisa mostrar o mesmo.

## 5. Conteúdo, item por item

| Item | Onde | Conferir |
| --- | --- | --- |
| 1 | README, "Uso de IA e Refatoração" | 4 partes; um caso por categoria com E-0xx e link; sem afirmação absoluta sobre credenciais e sem citar o E-028 (FR-007); revisão registrada no handoff e no PR ([contracts/readme.md](contracts/readme.md)) |
| 2 | README, "Rollback" | 4 caminhos, 2 deploys, 6 h, 44 s; nada contraditório com `docs/ROLLBACK.md` |
| 3 | README, "Decisões técnicas" | 8 áreas; todo link abre um ADR existente |
| 4 | README, "Testes, cobertura e lint" | `APITestCase`; comando de uma app funciona (`poetry run python manage.py test apps.core`) |
| 5 | README, "Ambientes" | diz que não há staging; passos que faltam; ADR 0040 e M-045 existem |
| 6 | README, "LGPD e dados pessoais" | "faz" e "não faz"; sem afirmar conformidade |
| 7 | `docs/ARQUITETURA.md` | apps iguais às de `apps/`; middlewares na ordem de `config/settings/base.py` |

## 6. Leitura como quem avalia (SC-001)

Uma pessoa (ou o agente, em sessão nova sem contexto) abre só o README no GitHub e cronometra
quanto leva para achar os 4 itens obrigatórios. Esperado: até 5 min no total.

## 7. Fatos (SC-008)

Para cada número e identificador dos textos novos (E-0xx, ADR, PR, 722, 99%, 44 s, 6 h, 2
deploys, 39 ADRs + 1), abrir a fonte e conferir. Qualquer divergência vira correção antes do PR.
