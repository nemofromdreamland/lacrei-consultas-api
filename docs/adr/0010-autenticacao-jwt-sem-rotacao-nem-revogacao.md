# ADR 0010 — Autenticação JWT com simplejwt, sem rotação nem revogação

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 002-seguranca-auth-logs

## Contexto
Até a 001, a permissão padrão negava tudo, mas não havia forma de se autenticar. As specs 003 a
006 precisam de rotas protegidas. A descrição da spec pede JWT (token assinado que carrega a
própria validade, sem consulta a tabela) com a biblioteca `djangorestframework-simplejwt`, e as
Clarifications fixaram acesso de 15 min e renovação de 24 h, sem rotação. Ao ler o código da
versão 5.5.1, achamos um defeito: renovar o token de uma conta apagada faz
`User.objects.get(...)` sem tratar `DoesNotExist` e responde 500.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `TokenAuthentication` nativo do DRF | Sem dependência | Token sem expiração e guardado em tabela; contraria a duração da spec |
| `dj-rest-auth` ou `djoser` | Fluxos prontos | Cadastro, recuperação de senha e e-mail, tudo fora de escopo (P8) |
| JWT próprio com `pyjwt` | Controle total | Código de segurança a manter e testar |
| **simplejwt `~5.5.1`, com serializers próprios** | Pedida na spec; a mais usada com DRF; não cria tabela | Defeito do 500 a corrigir; sem revogação sem o app de blacklist |

## Decisão
`DEFAULT_AUTHENTICATION_CLASSES = [JWTAuthentication]`, HS256 assinado pela `SECRET_KEY`,
cabeçalho `Authorization: Bearer <token>`. Rotas públicas `POST /api/v1/auth/token/` e
`/auth/token/refresh/` (as views do simplejwt já têm `authentication_classes = ()` e
`permission_classes = ()`; nenhum `AllowAny` novo). `SIMPLE_JWT` em `config/settings/base.py`:
acesso de `JWT_ACCESS_TOKEN_MINUTES` (15), renovação de `JWT_REFRESH_TOKEN_HOURS` (24),
`ROTATE_REFRESH_TOKENS = False`, sem o app de blacklist e `UPDATE_LAST_LOGIN = False` (sem
escrita no banco a cada login). Em `apps/core/autenticacao.py`: `ObterTokenSerializer` aplica a
regra de texto ao nome de usuário (ADR 0011) e `RenovarTokenSerializer` converte o
`DoesNotExist` da conta apagada no mesmo 401 `authentication_failed` da conta inativa. O
envelope usa só o código (`token_not_valid` é novo) e a mensagem da tabela do projeto, nunca o
`detail` em inglês da biblioteca. Rota protegida sem credencial passa de 403 para 401.

## Do que abrimos mão
- **Logout e revogação:** um token emitido vale até expirar, mesmo depois de a pessoa "sair" ou
  de um vazamento; o de renovação, por até 24 h. Mitigação: acesso curto (15 min); conta
  desativada ou apagada para de funcionar na próxima chamada; trocar a `SECRET_KEY` invalida
  todos os tokens. A blacklist é a melhoria M-001.
- **Sem rotação do token de renovação:** sem blacklist, o token antigo continuaria válido, então
  rotacionar só aumentaria o número de tokens válidos. Mitigação: a rotação entra junto com a
  M-001.
- **`last_login` não é atualizado** pelo pedido de token. Mitigação: nenhuma necessária hoje;
  nada no projeto lê esse campo.
- **Correção local de um defeito da biblioteca:** o `RenovarTokenSerializer` depende do
  comportamento interno da 5.5.1. Mitigação: teste de conta apagada em `test_autenticacao.py`
  quebra se uma versão nova mudar o comportamento; faixa `~5.5.1` só aceita correções.
- **Mudança visível:** clientes que tratavam 403 em rota protegida sem credencial passam a
  receber 401. Mitigação: ainda não há rota de domínio nem cliente; registrado no PR e no README.

## Quando revisitar
Quando houver logout, troca de senha que precise invalidar sessões ou incidente de vazamento
(M-001: ligar `rest_framework_simplejwt.token_blacklist`, com tabela e rotação). Também ao
atualizar o simplejwt para uma versão que corrija o `DoesNotExist` na renovação.
