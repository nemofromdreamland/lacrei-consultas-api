# Handoff da spec 006-asaas-mock

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-11 (quinta sessão da 006; segunda
  de `/speckit-implement`, sessão 2 de 7: T012 a T015).
- **Branch e último commit:** `006-asaas-mock`, **sem upstream** (no primeiro push, use
  `git push -u origin 006-asaas-mock`). Tudo só local, sem push e sem PR. Último commit de
  código: `399a082` feat(pagamentos): gateway do sandbox da Asaas com urllib e prazo de 10 s;
  depois dele, só o commit deste handoff. Commits desta sessão, um por tarefa:
  - `307e5b4` T012 feat(pagamentos): modelos ContaRecebimento e Cobranca;
  - `96acd56` T013 feat(pagamentos): campo de CPF ou CNPJ com dígitos verificadores;
  - `25d4cba` T014 feat(pagamentos): porta de pagamentos e gateway mock sem estado;
  - `399a082` T015 feat(pagamentos): gateway do sandbox da Asaas com urllib e prazo de 10 s.
  - Sessão anterior (T001 a T011): `047b60c` a `f41f908`, handoff em `060ab7f`.
- **Concluído nesta sessão (IDs de tasks.md):** T012 a T015 (Phase 2, etapas 3 a 5). Ao assumir:
  branch certa, sem upstream, árvore limpa, 520 testes OK (código de saída 0).
- **Em andamento:** nada. Árvore limpa depois do commit deste handoff.
- **Próxima tarefa:** **T016** (Phase 2, etapa 6: serviços sem HTTP). Sessão 3 do plano de
  sessões: T016 a T019.
- **Estado de testes e lint:** suíte inteira com **562 testes, OK, código de saída 0** (rodada
  depois da T015; eram 520: +13 `test_modelo.py`, +7 `test_fields.py`, +8 `test_gateway_mock.py`,
  +14 `test_gateway_asaas.py`). `apps.pagamentos` sozinha: 58 testes. `ruff check` e
  `ruff format --check` limpos. `makemigrations --check --dry-run` sem mudanças.
- **Arquivos compartilhados alterados nesta sessão:** nenhum. Nada em `config/**`, `.env.example`,
  `pyproject.toml`, `poetry.lock`, `docker*`, `.github/**`, `apps/core/`, `apps/profissionais/` ou
  `apps/consultas/`. Nenhum teste existente mudou. Ainda faltam, nas próximas sessões:
  `config/settings/base.py` (T032) e `config/urls.py` (T021).
- **O que existe agora em `apps/pagamentos/`:**
  - `models.py`: `SituacaoCobranca`, `SITUACOES_ATIVAS`, `FormaPagamento`, `ContaRecebimento`,
    `Cobranca`, com as 4 restrições e o índice do data-model; `migrations/0001_initial.py` gerada
    por `makemigrations` (depende de `consultas.0001` e `profissionais.0001`).
  - `fields.py`: `CpfCnpjField`, `MENSAGEM_CPF_CNPJ_INVALIDO`, `cpf_valido`, `cnpj_valido`.
  - `gateway/porta.py` (dataclasses congeladas, exceções, ABC), `gateway/mock.py` (`GatewayMock`),
    `gateway/asaas.py` (`GatewayAsaasSandbox`), `gateway/__init__.py` (`obter_gateway()`).
  - `tests/utils.py` completo: URLs, `conta_no_banco`, `cobranca_no_banco`, `dados_cobranca`,
    `evento`, `ClienteAutenticadoMixin` (usuário `equipe-pagamentos`), `TOKEN_WEBHOOK_TESTE`.
- **Decisões tomadas que ainda não viraram ADR:**
  - As 10 do plan (R2 a R15), previstas nos ADRs 0033 a 0039 (tabela do `plan.md`), e as da
    sessão anterior (R4 conferida na T004; `GatewayError` descarta argumentos).
  - `CpfCnpjField`: `trim_whitespace=False` (espaço nas pontas também é recusado, não aparado);
    valor que não é texto (ex.: número JSON) é recusado com a mesma mensagem; todas as mensagens
    de erro do `CharField` (`invalid`, `blank`, `max_length`, nulo e surrogate) trocadas pela
    mensagem fixa. Dígitos só ASCII (`[0-9]`, não `\d`).
  - Gateway do sandbox: `value` e `fixedValue` vão como número JSON (`float` de um `Decimal`
    quantizado em 2 casas; `150.00` sai como `150.0`, `79.99` como `79.99`). O `asaas_id` do
    `DELETE` passa por `urllib.parse.quote(safe="")`. `_chamar` recebe também `operacao` (nome
    usado no log). 3xx devolvido como `HTTPError` vira `GatewayIndisponivel`. `OSError` e
    `http.client.HTTPException` (conexão caída) também viram `GatewayIndisponivel`.
    `GatewayAsaasSandbox.__repr__` não mostra a chave. Forma fora de `pix`/`boleto` levanta
    `GatewayRecusou(400)` sem chamar a Asaas.
  - `# noqa: S310` justificado nas duas linhas de `Request`/`urlopen` de `gateway/asaas.py`
    (endereço https fixo do sandbox). Cabe no ADR do cliente HTTP (R3).
- **Problemas abertos e armadilhas:**
  - As 12 armadilhas no topo do `tasks.md` continuam valendo.
  - **Nova (CRLF da migration):** no Windows, `makemigrations` grava a migration com CRLF. O
    `core.autocrlf=input` converte no commit (o repositório fica com LF), mas a cópia de trabalho
    fica CRLF até ser normalizada (`sed -i 's/\r$//' <arquivo>`). Confira com
    `git ls-files --eol <arquivo>` (esperado `i/lf w/lf`); no Bash desta ferramenta,
    `grep -cU $'\r'` contou todas as linhas de arquivos que eram LF, então não confie nele.
  - **Nova (contexto de exceção):** nunca levante a exceção da porta dentro de um `except` sem
    `from None`: o `JSONDecodeError` guarda o corpo inteiro (`.doc`) e o `HTTPError` guarda URL e
    corpo. Em `gateway/asaas.py` o JSON é lido fora do `except`; o teste
    `test_log_de_erro_nao_tem_url_corpo_chave_nem_documento` confere que nenhuma exceção original
    fica presa à da porta.
  - **Possível melhoria (não registrada ainda; avaliar como M-0xx no fim da spec):** o
    `urlopen` padrão segue redirecionamentos e copia os cabeçalhos, inclusive `access_token`, para
    o novo endereço. A Asaas não redireciona a API, e o endereço é https fixo, mas um opener sem
    `HTTPRedirectHandler` fecharia o caso. Não foi feito porque o tasks.md manda testar com
    `urlopen` substituído; mudar exige decisão.
  - `test_constants.py` varre todo `.py` de `apps/` e `config/` atrás do host de produção da
    Asaas: nunca escreva esse host em código, comentário ou teste.
  - `importar_settings` do core não recarrega `config.settings.test`; use
    `_importar_settings_de_teste` de `apps/pagamentos/tests/test_configuracao.py` se precisar.
  - Ao conferir a suíte, use o código de saída do comando de teste; `| grep` com `&&` mascara
    falha.
  - Próximos números livres: ADR **0033** (previstos 0033 a 0039), **E-029**, **M-031**
    (previstas M-031 a M-036; a M-035 é o limite de corpo JSON).
- **Comandos para retomar:**

  ```bash
  git switch 006-asaas-mock && git status && git log --oneline -5
  docker compose up -d db
  poetry run python manage.py test --noinput > /tmp/suite.txt 2>&1; echo "exit=$?"; tail -4 /tmp/suite.txt   # esperado: 562 testes, OK, exit=0
  ```
