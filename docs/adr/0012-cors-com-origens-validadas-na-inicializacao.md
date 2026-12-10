# ADR 0012 — CORS com django-cors-headers e origens validadas na inicialização

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 002-seguranca-auth-logs

## Contexto
CORS (Cross-Origin Resource Sharing) é o conjunto de cabeçalhos com que a API diz ao navegador
quais sites podem ler suas respostas. A constituição (P3) exige aceitar só as origens de
`CORS_ALLOWED_ORIGINS` e proíbe `CORS_ALLOW_ALL_ORIGINS`. Antes de uma chamada com
`Authorization`, o navegador faz uma verificação prévia (preflight: `OPTIONS` com
`Access-Control-Request-Method`) sem credencial, que não pode esbarrar na autenticação. A
checagem de sistema da biblioteca (`corsheaders.E013`) só roda nos comandos do `manage.py`, não
quando o gunicorn sobe.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Middleware próprio | Sem dependência | Preflight, `Vary: Origin` e cabeçalhos de resposta a escrever e manter (código de segurança) |
| Biblioteca confiando só na checagem de sistema dela | Sem código próprio | Serviço sobe com configuração inválida pelo gunicorn |
| **`django-cors-headers ~4.9.0` + validação própria na carga das settings** | Biblioteca prevista desde o plano da 001; valor errado impede a subida | Uma dependência nova (P8, justificada) |

## Decisão
`CORS_ALLOWED_ORIGINS = env_origins()` em `config/settings/base.py`. `env_origins()`
(`config/env.py`) recusa com `ImproperlyConfigured`, citando o valor, `*`, esquema diferente de
`http`/`https`, caminho, barra final, query ou fragmento; cada origem precisa ser exatamente
`esquema://host[:porta]` (recusa também `https://x.org?` e `https://x.org#`, que o `urlsplit`
deixaria passar). Lista vazia = nenhuma origem autorizada. `CORS_ALLOW_CREDENTIALS = False`
(autenticação por cabeçalho, sem cookies), `CORS_ALLOW_HEADERS` = padrão da biblioteca mais
`x-request-id`, `CORS_EXPOSE_HEADERS = ["X-Request-ID"]`. `CORS_ALLOW_ALL_ORIGINS` e
`CORS_ALLOWED_ORIGIN_REGEXES` não são definidos. `CorsMiddleware` fica antes do
`CommonMiddleware` e responde o preflight antes do DRF, por isso não exige autenticação; a
resposta é 200 **sem corpo** (exceção prevista no contrato `erros.md`, como o 204), e os testes
conferem o corpo vazio.

## Do que abrimos mão
- **Dependência nova:** mais um pacote a atualizar. Mitigação: faixa `~4.9.0` (só correções);
  justificada em `docs/DECISOES_E_ERROS.md`.
- **Sem curingas de subdomínio:** cada origem precisa ser listada (ex.: ambientes de preview com
  URL variável não funcionam sem editar a variável). Mitigação: a lista aceita várias origens
  separadas por vírgula.
- **Preflight sem envelope:** a resposta 200 do preflight não é JSON. Mitigação: não tem corpo
  algum; a P4 trata respostas sem corpo como o 204.
- **Origem não listada não recebe erro:** a API responde normalmente, só sem os cabeçalhos
  `Access-Control-*`; quem bloqueia é o navegador. Mitigação: é o comportamento padrão de CORS,
  e o CORS não substitui a autenticação, que continua exigida.

## Quando revisitar
Quando existir o cliente web (spec 007) ou um ambiente com origens variáveis (previews na 005);
se for preciso cookie entre origens, reavaliar junto com CSRF.
