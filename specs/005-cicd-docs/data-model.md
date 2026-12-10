# Data Model: Entrega contínua, deploy e documentação da API

Esta spec **não cria nem altera modelos do domínio** nem migrations (FR-034). O que ela acrescenta
ao banco de produção e ao estado do sistema está abaixo. Fonte: [research.md](research.md).

## Tabela de cache `cache_limites` (só produção)

- **Criada por** `manage.py createcachetable` no job de deploy (R3, R6), não por migration. O
  comando não mexe em tabela que já existe, então roda a cada deploy sem efeito depois do primeiro.
- **Formato**: o do `DatabaseCache` do Django (chave, valor serializado, expiração). O projeto não
  lê nem escreve nela diretamente; só o DRF, pelos limites de requisição.
- **Conteúdo**: chaves dos limites do DRF (`throttle_<escopo>_<identificação>`), em que a
  identificação é o IP (anônimo e token) ou o `id` da conta (autenticado), e o valor é a lista de
  horários dos pedidos na janela. **Contém IP**, que é dado pessoal: some sozinho quando a janela
  vence (no máximo 1 dia, a maior unidade aceita pelas taxas) e nunca vai para log.
- **Tamanho**: no máximo `MAX_ENTRIES = 10000` linhas; acima disso o Django apaga 1/3 a cada
  gravação.
- **Desenvolvimento e testes**: a tabela não existe (cache em memória e cache desligado).

## Versão publicada

- **Identificação**: o `version` do health. Ordem de leitura nas settings: `APP_VERSION` →
  `RENDER_GIT_COMMIT` → `dev` (R8).
- **Ciclo**: commit na `main` → CI verde → migrations → gancho com `ref=<sha>` → build no Render →
  verificação de saúde do Render → no ar → conferência de fumaça da CI (`version == sha`).
- **Estados de um deploy no Render** (para leitura no painel; a CI não os consulta): `created`,
  `queued`, `build_in_progress`, `update_in_progress`, `live`, `build_failed`, `update_failed`,
  `canceled`, `deactivated` ([API do Render](https://api-docs.render.com/reference/retrieve-deploy)).
- **Rollback**: um deploy novo no Render com o artefato de um deploy anterior (só os 2 anteriores
  no plano gratuito) ou com outro `ref` pelo gancho ([research.md](research.md) R12).

## Configuração de produção

Conjunto de variáveis que só existe no Render e nos segredos do ambiente `producao` do GitHub;
lista e regras em [contracts/configuracao.md](contracts/configuracao.md) e
[contracts/deploy.md](contracts/deploy.md).

## Schema OpenAPI

Não é guardado: é gerado do código a cada chamada de `/api/v1/schema/` e a cada execução da CI.
Componentes em [contracts/openapi.md](contracts/openapi.md).
