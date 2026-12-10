# Modelo de dados (Fase 1): Segurança, autenticação e logs

**Spec**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md)

**Nenhuma tabela nova e nenhuma migration nesta spec.** O simplejwt sem o app de blacklist não
persiste nada, e as contas usam a tabela `auth_user`, criada pelas migrations de
`django.contrib.auth` desde a 001.

## Conta de acesso (`django.contrib.auth.models.User`, existente)

| Atributo usado | Regra |
| --- | --- |
| `id` | inteiro interno; vai no token como `user_id`; nunca em log |
| `username` | até 150 caracteres, único; entrada pela regra de texto |
| `password` | só o hash (PBKDF2 em produção; MD5 só nos testes, por velocidade) |
| `is_active` | `False` → pedido de token, uso do token e renovação respondem 401 |

Criada só pela equipe de operação (`manage.py createsuperuser`, já no AGENTS.md); sem cadastro
público. Não é a pessoa profissional nem a paciente das specs 003 e 004.

Estados: **ativa** ⇄ **inativa** (pelo Django). Apagada → os tokens emitidos deixam de valer na
próxima chamada ou renovação (401).

## Tokens (não persistidos)

| Claim | Acesso | Renovação |
| --- | --- | --- |
| `token_type` | `"access"` | `"refresh"` |
| `exp` | emissão + 15 min | emissão + 24 h |
| `iat`, `jti` | sim | sim |
| `user_id` | id da conta | id da conta |

Assinatura HS256 com `DJANGO_SECRET_KEY`. Renovar devolve só um novo token de acesso; o token de
renovação é o mesmo até expirar.

## Registro de log (não persistido; `stdout`)

Estrutura em [contracts/logs.md](contracts/logs.md). Lista fechada de chaves: `timestamp`,
`level`, `logger`, `message`, `request_id`, `method`, `path`, `status`, `duration_ms`,
`exception` (`type`, `stack`, `causes`).

## Configuração de segurança (variáveis de ambiente)

Lista, padrões e validação em [contracts/configuracao.md](contracts/configuracao.md). Lida e
validada uma vez, na carga das settings; valor inválido impede a inicialização.

## Contador de limite (cache em memória do processo)

Chave por escopo e identidade (IP ou id da conta), lista de instantes das requisições na janela.
Perdido ao reiniciar o processo; não compartilhado entre workers ([contracts/limites.md](contracts/limites.md)).
