# ADR 0002 — Configuração por variáveis de ambiente com leitor próprio de `.env`

- **Status:** aceita · **Data:** 2026-12-08 · **Spec:** 001-fundacao

## Contexto
Segredos e endereços (chave do Django, senha do banco, hosts) não podem ficar no código nem no
Git (constituição P3). O Django não lê arquivos `.env`, e os comandos locais (`runserver`, `test`,
`migrate`) precisam das mesmas variáveis que o contêiner recebe do compose. Em produção, a falta
de uma variável precisa impedir a inicialização (FR-005), listando todas de uma vez para evitar o
ciclo "corrige uma, descobre a próxima".

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `python-dotenv` | Biblioteca conhecida | Dependência só para ler um arquivo `CHAVE=valor` (P8) |
| `django-environ` | Helpers e URL de banco | Resolve mais do que precisamos; dependência nova |
| Padrões de banco escritos no código | Zero configuração | Senha no código (P3, regra S105 do Ruff) |
| **`config/env.py` próprio (cerca de 70 linhas, com testes)** | Sem dependência; comportamento sob nosso controle | Código a manter |

## Decisão
`config/env.py` oferece `load_env_file` (lê `CHAVE=valor`, ignora vazias e `#`, não sobrescreve
o ambiente e ignora `DJANGO_SETTINGS_MODULE` vinda do arquivo), `env_str`, `env_bool`, `env_int`,
`env_list` e `require_env`. Só o `manage.py` lê o `.env`; o contêiner recebe as variáveis do
compose ou da plataforma. `production.py` chama `require_env` com 7 variáveis antes de qualquer
outra validação, e a mensagem traz só os nomes, em ordem alfabética.

## Do que abrimos mão
- **Formato de `.env` simplificado:** sem aspas com escape, sem `export`, sem valores em várias
  linhas e sem interpolação `${VAR}`. Um valor com aspas é lido com as aspas. Mitigação: o
  `.env.example` só usa valores simples, e os testes cobrem o formato aceito.
- **Código próprio para manter:** cerca de 70 linhas e 9 testes. Mitigação: a superfície é
  pequena e não depende de versão de biblioteca.
- **`base.py` não exige o banco:** em development e test, faltar `POSTGRES_*` só aparece ao
  conectar. Preferimos isso a duplicar a validação de produção em todos os ambientes.

## Quando revisitar
Se precisarmos de valores em várias linhas (ex.: chave privada) ou de URL de banco única
(`DATABASE_URL`, comum em plataformas), avaliar `django-environ`.
