# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-14 (sétima sessão da 006; quarta de
  `/speckit-implement`, sessão 4 de 7: T020 a T024).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Último commit de
  código: `a91b058` feat(pagamentos): rotas para criar e buscar cobranças; depois dele, só o
  commit deste handoff. Commits desta sessão, um por tarefa:
  - `57c957f` T020 feat(pagamentos): roteador da app;
  - `8062fe8` T021 build(config): rotas da app pagamentos (arquivo compartilhado, commit separado);
  - `44f6f10` T022 feat(pagamentos): filtros das listas de contas e cobranças;
  - `028d781` T023 feat(pagamentos): rotas de contas de recebimento;
  - `a91b058` T024 feat(pagamentos): rotas para criar e buscar cobranças.
  - Sessões anteriores: T001 a T011 (`047b60c` a `f41f908`, handoff `060ab7f`); T012 a T015
    (`307e5b4` a `399a082`, handoff `94bd39b`); T016 a T019 (`cd9861b` a `f8b986c`, handoff
    `097c17d`).
- **Concluído nesta sessão (IDs de tasks.md):** T020 a T024. Phase 3 (US5, contas) completa e
  a T024 (única tarefa da Phase 4) também: o MVP (conta + cobrança com divisão, com o mock) está
  no ar. Ao assumir: branch certa, sem upstream, árvore limpa, 611 testes OK (exit 0).
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** **T025** (sessão 5 do plano de sessões: T025 a T028).
- **Estado de testes e lint:** suíte inteira com **649 testes, OK, código de saída 0** (rodada
  depois da T024; eram 611). Depois da Phase 3 (T023): 628, OK. `apps.pagamentos` sozinha: 145;
  `apps.pagamentos apps.core`: 402. `ruff check` e `ruff format --check` limpos.
  `makemigrations --check --dry-run` sem mudanças. `spectacular --validate --fail-on-warn` sem
  aviso depois da T023 e da T024 (`schema.yml` está no `.gitignore`; não versionar). Todos os
  arquivos tocados com `i/lf w/lf`.
- **Arquivos compartilhados alterados nesta sessão:** só `config/urls.py` (T021, uma linha:
  `path("api/v1/", include("apps.pagamentos.urls"))` depois do de consultas). Fora do app, só a
  mudança autorizada pelo FR-031: `test_toda_operacao_protegida_declara_401_no_envelope`
  (`apps/core/tests/test_schema.py`) foi de `12` para `17` (T023) e para `19` (T024); faltam
  +1 na T027 e +1 na T028 (total 21). Nada em `config/settings/**`, `.env.example`,
  `pyproject.toml`, `poetry.lock`, `docker*`, `.github/**`, `apps/core/` (exceto esse número),
  `apps/profissionais/` ou `apps/consultas/`. Ainda falta, nas próximas sessões:
  `config/settings/base.py` (T032).
- **O que existe agora (para as próximas tarefas):**
  - `apps/pagamentos/urls.py`: `SimpleRouter` com `contas-recebimento` (basename
    `conta-recebimento`) e `cobrancas` (basename `cobranca`). A rota do webhook ainda não existe.
  - `apps/pagamentos/filtros.py`: `FiltrosContasSerializer`, `FiltrosCobrancasSerializer`,
    `MENSAGEM_UUID_INVALIDO`, `MENSAGEM_SITUACAO_INVALIDA` e o backend `FiltroPagamentos`, que lê
    o serializer de filtros do atributo **`filtros_serializer` da view** e só age em
    `action == "list"`. A ordem fica no `queryset` da view, não no backend.
  - `apps/pagamentos/serializers.py`: `RecusaCamposDesconhecidosMixin`, `UUIDEmTextoField`,
    `ContaRecebimentoSerializer` (com `dados_do_servico()`, que troca `profissional_id` por
    `profissional`), `PedidoCobrancaSerializer`, `CobrancaSerializer` (só leitura) e as mensagens
    `MENSAGEM_CAMPO_NAO_PERMITIDO`, `MENSAGEM_CARTEIRA_INVALIDA`, `MENSAGEM_VALOR_FORA_DA_FAIXA`,
    `MENSAGEM_FORMA_INVALIDA`.
  - `apps/pagamentos/views.py`: `ContaRecebimentoViewSet` (lista, criação, busca, PUT, PATCH;
    sem destroy) e `CobrancaViewSet` (só `create` próprio e `retrieve`). **Hoje `GET
    /api/v1/cobrancas/` e `DELETE /api/v1/cobrancas/<id>/` respondem 405**, até a T027 e a T028.
    Na lista (T027): acrescentar `mixins.ListModelMixin`, `filter_backends = [FiltroPagamentos]`,
    `filtros_serializer = FiltrosCobrancasSerializer`, `pagination_class = PaginacaoPadrao`,
    ordem `-criado_em`, `id` no `queryset` e `parameters=[FiltrosCobrancasSerializer]` no
    `@extend_schema`. Exemplos de erro prontos em `views.py` para reaproveitar.
- **Decisões tomadas que ainda não viraram ADR:**
  - As do plan (R2 a R15, ADRs 0033 a 0039 previstos) e as das sessões anteriores (ver handoff
    `097c17d`: busca do webhook por `asaas_id`, log do evento no serviço, exceções fora do
    `except`, relógio depois da trava, `IntegrityError` por nome da restrição ou tipo).
  - **Campo desconhecido → 400** em `non_field_errors` com `Campo não permitido: <nome>.` (texto
    de `contracts/cobrancas.md`), um item por campo, em ordem alfabética, antes de validar os
    campos. O tasks.md diz "como na 004", mas a 004 **ignora** campos desconhecidos; segui o
    contrato e o texto do tasks.md (400 em `non_field_errors`). Campos só de leitura declarados
    no serializer (`id`, `criado_em`...) são aceitos e ignorados, para o `PUT` aceitar de volta o
    que o `GET` devolveu. Vale citar no ADR das rotas ou em DECISOES_E_ERROS.
  - **`UUIDEmTextoField`**: o `UUIDField` do DRF aceita número JSON e o converte
    (`123` → `00000000-...-00000000007b`), o que gravaria uma carteira inventada. A carteira e a
    `consulta` do pedido só aceitam texto. Achado durante a T023 (teste com `carteira=123`
    deu 201); candidato a erro E-029 no fim da spec (não afeta as specs 001 a 004 de forma
    perigosa: lá um UUID inventado vira "não encontrado").
  - Mensagem da situação inválida no filtro: `Situação inválida. Use pendente, paga, vencida,
    cancelada ou estornada.` (o contrato só diz "400 com a lista de valores"). UUID inválido no
    filtro com a mensagem explícita `Informe um UUID válido.` (a do contrato).
  - `forma_pagamento` vazia ou nula também recebe `Forma de pagamento inválida. Use pix ou
    boleto.`; `valor` como número JSON é aceito (o DRF converte por `str`, sem `float` no
    cálculo); `10.001` dá a mensagem padrão do DRF (`max_decimal_places`), como no contrato.
  - O serializer do pedido confere a existência da consulta **sem trava** (400 do contrato); o
    serviço relê com trava e mantém a própria checagem.
  - Docstring de serializer vira descrição do componente no schema: as docstrings dos
    serializers são para quem lê a documentação, e as notas internas ficam em comentário. Os
    viewsets não têm docstring pelo mesmo motivo.
  - Lacuna conhecida de documentação: no schema, o `PUT` de conta mostra `profissional` como
    obrigatório (o drf-spectacular monta o corpo sem instância); na prática é opcional, e a
    descrição da operação diz isso.
  - Testes extras além da lista do tasks.md (um comportamento cada): `test_put_sem_carteira_400`,
    `test_conta_de_profissional_inativo_continua_visivel_e_alteravel` (contrato),
    `test_valores_nas_pontas_da_faixa_sao_aceitos`, `test_busca_cobranca_cancelada_200`
    (contrato).
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas no topo do `tasks.md` continuam valendo.
  - `test_criar_cobranca.py` fixa `PAGAMENTOS_PERCENTUAL_PROFISSIONAL=80` com `override_settings`
    na classe (o serviço lê a configuração na chamada), para o `.env` local não mudar o teste.
  - `dados_cobranca(consulta, /, **sobrescritos)`: para trocar o campo `consulta` do corpo, passe
    a consulta posicional e `consulta=` como sobrescrito; um helper com parâmetro `consulta`
    nomeado engole o sobrescrito (foi o erro do primeiro rascunho da T024).
  - **Docker Desktop**: se `docker compose up -d db` falhar com `dockerDesktopLinuxEngine ... cannot
    find the file`, o Docker Desktop está fechado; abra-o e espere `docker info` responder.
  - **CRLF**: confira com `git ls-files --eol <arquivo>` (`i/lf w/lf`); não confie em
    `grep -cU $'\r'` no Bash desta ferramenta. Script Python que grava arquivo: `newline="\n"`.
  - **Contexto de exceção**: nunca levante a exceção da porta (nem o `GatewayError`) dentro de
    um `except` sem `from None`; preferível levantar fora, como em `services.py`.
  - **Possível melhoria (não registrada ainda; avaliar como M-0xx no fim da spec):** o `urlopen`
    padrão segue redirecionamentos e copia cabeçalhos, inclusive `access_token`. Não mude sem
    decisão da pessoa responsável. O log do webhook (handoff anterior) também fica para a T026.
  - `test_constants.py` varre todo `.py` de `apps/` e `config/` atrás do host de produção da
    Asaas: nunca escreva esse host em código, comentário ou teste.
  - `importar_settings` do core não recarrega `config.settings.test`; use
    `_importar_settings_de_teste` de `apps/pagamentos/tests/test_configuracao.py` se precisar.
  - `manage.py shell -c` não imprime nada neste ambiente (abre o console interativo e sai); para
    conferir algo do Django, escreva um teste ou rode a suíte.
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha. A suíte inteira leva cerca de 3 a 4 min. Nunca duas execuções ao mesmo tempo.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036; a M-035 é o limite de corpo JSON).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 649 testes, OK, exit=0
  ```
