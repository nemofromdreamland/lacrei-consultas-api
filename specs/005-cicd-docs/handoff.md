# Handoff da spec 005-cicd-docs

- **Agente e data/hora:** Claude Code (Opus 5.5), 2026-12-10, fim da tarde.
- **Branch e último commit:** `005-cicd-docs`, `7628751 ci(cicd): schema OpenAPI validado sem
  avisos no job lint`. Branch **não publicada** (sem push).
- **Concluído nesta sessão (IDs de tasks.md):** T001 a T012 (fases 1 e 2 inteiras).

  | Tarefa | Commit |
  | --- | --- |
  | T001 | `435a704` build(deps): adiciona drf-spectacular 0.30 |
  | T002 | `a559965` docs(roadmap): spec 005 em implementação |
  | T003 | `5f04252` build(config): drf-spectacular, templates e settings do schema |
  | T004 | `593dec3` feat(core): views do schema e da documentação com erros no envelope JSON |
  | T005 | `7f5c93b` build(config): rotas schema/ e docs/ em /api/v1/ |
  | T006 | `26beb13` test(core): rotas de documentação públicas com erros no envelope |
  | T007 | `f142cf8` feat(core): AutoSchema com envelope de erro e schema do health e do token |
  | T008 | `0756da5` build(config): AutoSchemaLacrei como gerador do schema |
  | T009 | `c0fad96` test(core): cobertura do schema, envelope, health e token |
  | T010 | `783d8be` feat(profissionais): schema OpenAPI com filtros, 400 repetido e motivos do 409 |
  | (antes da T011) | `cf4e698` build(config): nomes dos enums do schema |
  | T011 | `87d2673` feat(consultas): schema OpenAPI com filtros, 400 repetido e motivos do 409 |
  | T012 | `7628751` ci(cicd): schema OpenAPI validado sem avisos no job lint |

- **Em andamento (o que ficou pela metade e onde):** nada. A T013 não foi começada (árvore limpa).
- **Próxima tarefa:** T013 (`env_database_url` em `config/env.py`), início da fase 3. Parar ao
  fim da T032 (fase 5); a fase 6 é conduzida pela pessoa responsável.
- **Estado de testes e lint:** suíte inteira verde com **463 testes** (437 anteriores + 26 novos)
  no estado da T011; a T012 só mexeu no `ci.yml`. Ruff check e format limpos.
  `spectacular --validate --fail-on-warn` sai com 0; `check --deploy --fail-level WARNING` com as
  variáveis de produção (ainda com `POSTGRES_*`) sem alertas. Cobertura ainda não medida nesta
  spec (medir na T032).
- **Arquivos compartilhados alterados:** `pyproject.toml` e `poetry.lock` (T001);
  `config/settings/base.py` (T003, T008, `cf4e698`); `config/urls.py` (T005);
  `.github/workflows/ci.yml` (T012). Todos previstos no plan.md.
- **Pacotes transitivos do drf-spectacular 0.30.0 (para a tabela da T042):** attrs 26.1.0,
  inflection 0.6.1, jsonschema 4.26.0, jsonschema-specifications 2025.9.1, pyyaml 6.0.4,
  referencing 0.37.0, rpds-py 2026.9.1, uritemplate 4.2.0. Django 5.2.20 e DRF 3.18.3 sem
  mudança. Ponto de partida da T001: 0 avisos e 4 erros do gerador (1 único: `HealthView`
  "unable to guess serializer"), schema válido com as 7 rotas: compatível com o DRF 3.18.3.
- **Decisões tomadas que ainda não viraram ADR (para "Desvios" da T042):**
  1. **T005**: o teste de guarda da 002 que lista as rotas públicas
     (`apps/core/tests/test_autenticacao.py`) ganhou `schema` e `docs` em `ROTAS_PUBLICAS` e foi
     renomeado de `test_apenas_tres_rotas_sao_publicas` para
     `test_so_as_rotas_previstas_na_p3_sao_publicas`, **no mesmo commit** de `config/urls.py`
     (amend autorizado pela pessoa responsável; segunda exceção à separação de arquivos
     compartilhados, além da T015).
  2. **T006 (armadilha 6 / achado C1 confirmado)**: `?version=` era refletido no `info.version`
     do schema e no `Content-Disposition`; com quebra de linha no valor, `/api/v1/schema/`
     respondia **500**. Correção: `SemParametrosLangEVersionMixin` em `apps/core/views.py`
     descarta `lang` e `version` nas duas rotas. O teste cobre `<script>` e CRLF.
  3. **T007**: `details` do `ErroEnvelope` é `DictField(allow_null=True)` (o contrato diz "objeto
     ou null"), não o `JSONField` da tarefa. O suporte ao simplejwt do drf-spectacular não
     reconhece subclasses (`match_subclasses = False`), então `request` e `200` das rotas de token
     são declarados com `TokenObtidoSerializer` e `TokenRenovadoSerializer` (`apps/core/schema.py`).
  4. **`cf4e698`**: `ENUM_NAME_OVERRIDES = {"EstadoDaSaudeEnum": ["ok", "unavailable"]}` (os
     campos `status` e `database` do health geravam o aviso de nome duplicado de enum).
  5. Respostas de erro escritas à mão (409, 400 de filtro) declaram também a resposta de sucesso,
     porque `responses` em dicionário substitui todas as respostas da ação; as demais vêm da
     `AutoSchemaLacrei` por `setdefault`.
- **Erros encontrados (para a T042):**
  - **E-021**: o tasks.md não previu o teste de guarda das rotas públicas da 002; o commit da
    T005 deixou a suíte vermelha (1 falha) e foi corrigido com amend antes de publicar.
  - **E-022**: reflexo de `?version=` no schema e no cabeçalho, com 500 por quebra de linha
    (item 2 acima).
- **Problemas abertos e armadilhas:**
  - O DRF acrescenta `head` ao mapa de ações do viewset na primeira requisição à rota; o teste de
    cobertura de rotas (`test_schema.py`) filtra pelos métodos HTTP. Sem isso, o resultado
    depende da ordem dos testes.
  - No mock de `THROTTLE_RATES`, inclua também `user` (o `UserRateThrottle` é global); sem ele o
    teste recebe 500 de `ImproperlyConfigured`.
  - Ao conferir a suíte, use o código de saída do comando de teste. `... | grep` encadeado com
    `&&` mascara falha (foi assim que o E-021 passou para um commit).
  - O schema responde `Content-Disposition` com o título (tem "·" e "ú"): não é erro.
  - Da T013 em diante valem as armadilhas 8 a 11 do tasks.md.
- **Comandos para retomar:**
  ```bash
  git switch 005-cicd-docs && git status && git log --oneline -3
  docker compose up -d db
  poetry run python manage.py test --noinput            # esperado: 463 testes, OK
  poetry run python manage.py spectacular --validate --fail-on-warn --format openapi-json --file schema.json; rm -f schema.json
  ```
