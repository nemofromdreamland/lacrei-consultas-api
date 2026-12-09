# CLAUDE.md

@AGENTS.md

Tudo acima vale integralmente. Abaixo, só o específico do Claude Code.

## Fluxo
- Comandos do Spec Kit: digite `/` para ver os nomes instalados (`/speckit.*` ou `/speckit-*`, conforme a versão): specify, clarify, plan, tasks, analyze, implement.
- Antes de implementar, confirme que o analyze não tem achados CRITICAL.
- Implemente uma tarefa de `tasks.md` por vez. Ao fim de cada tarefa: ruff, testes da app, tarefa marcada em `tasks.md` e commit.
- Use o modo de planejamento para mudanças que toquem mais de 3 arquivos.

## Revezamento com o Codex
- O Codex continua o trabalho quando esta sessão acabar. Escreva tudo pensando em quem chega depois sem nenhum contexto da conversa.
- Quando eu disser "passe o bastão", ou quando a sessão estiver perto do limite, pare na próxima tarefa concluída, atualize `specs/<spec>/handoff.md` (modelo no AGENTS.md) e faça commit.
- Ao retomar depois do Codex, comece pela rotina de assumir descrita no AGENTS.md.

## Ferramentas
- Prefira rodar comandos com `poetry run`.
- Para investigar código grande, use um subagente de busca e traga só a conclusão.
- Peça confirmação antes de: adicionar dependência, mexer em arquivos compartilhados (ver AGENTS.md), apagar arquivos ou volumes.

## Ao terminar uma spec
- Atualize `README.md`, `docs/ROADMAP.md` e `docs/DECISOES_E_ERROS.md`, e escreva os ADRs da spec em `docs/adr/`.
- Abra o PR com descrição: o que mudou, como testar (curl), checklist da Definição de Pronto.
