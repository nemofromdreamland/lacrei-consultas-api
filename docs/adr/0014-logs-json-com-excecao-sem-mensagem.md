# ADR 0014 — Logs em JSON com formatter próprio e exceções sem mensagem

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 002-seguranca-auth-logs

## Contexto
A API vai tratar dados de saúde a partir da 003, e a constituição (P3) proíbe dados pessoais,
corpo, senhas e tokens em log. A 001 deixou pendente a M-006: o traceback do log de erro inclui a
mensagem da exceção, que pode trazer valores do banco (ex.: `IntegrityError` com um e-mail). A
spec pede um registro de acesso por requisição, legível por máquina, com o identificador da
requisição, e o gunicorn foi configurado sem log de acesso na 001 (ADR 0008). As Clarifications
decidiram que nenhum registro identifica a conta, nem por id interno.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `python-json-logger` | Pronto | Dependência nova; serializa qualquer `extra` e o traceback inteiro, com a mensagem |
| `structlog` | Logs estruturados completos | Troca a forma de logar no projeto inteiro (P8) |
| Manter o traceback e mascarar e-mails com expressão regular | Pouca mudança | Não cobre outros dados pessoais |
| Log de acesso do gunicorn (`--access-logfile`) | Sem código | Texto, sem `request_id` |
| **`JsonFormatter` próprio + `AccessLogMiddleware`** | Biblioteca padrão, cerca de 60 linhas testáveis; a regra vira propriedade do formatter | Código próprio a manter |

## Decisão
`apps/core/logging.py`: `JsonFormatter` gera uma linha JSON por registro com chaves fixas
(`timestamp` em UTC com milissegundos, `level`, `logger`, `message`, `request_id`) e extras de
uma **lista fechada** (`method`, `path`, `status`, `duration_ms`); qualquer outro `extra` é
descartado. Exceção vira `{"type", "stack", "causes"}`: nome qualificado da classe, lista de
`arquivo:linha em função` (sem o texto da linha nem variáveis) e tipos das causas encadeadas;
**a mensagem nunca sai**, e `exc_text` e `stack_info` são descartados. Vale para todo logger
configurado (`api`, `django`, `django.request`). `AccessLogMiddleware`, logo depois do
`RequestIdMiddleware`, registra em `api.access` "Requisição atendida." com método, caminho sem
query string (até 512 caracteres), status e duração; nível `INFO` < 400, `WARNING` 400–499,
`ERROR` ≥ 500. Cobre 404 de roteamento, 301 de HTTPS, preflight e 500. Toda resposta 401 gera um
aviso em `api.auth` só com o código. Mensagens dos loggers do próprio Django passam como o Django
as escreve: `django.security.DisallowedHost`, por exemplo, cita o cabeçalho `Host` recusado (valor
técnico, nunca credencial, corpo ou dado pessoal).

## Do que abrimos mão
- **Mensagem da exceção ajudaria a depurar:** quem investiga um 500 vê só o tipo, a pilha e o
  `request_id`, não o texto do erro. Mitigação: pilha com arquivo, linha e função; reproduzir
  localmente com o mesmo `request_id` e os dados do chamado.
- **Linhas do gunicorn em texto:** as linhas de início e parada dos workers não saem em JSON.
  Mitigação: não trazem dados de requisição; mudar exigiria configurar o logging do gunicorn,
  fora do escopo.
- **Sem identificação da conta:** não dá para filtrar os registros de uma pessoa. Mitigação: o
  `request_id` da resposta liga a reclamação ao registro exato (minimização, LGPD).
- **Mensagens do Django fora do nosso controle:** um logger do Django pode citar um valor técnico
  da requisição. Mitigação: nenhum deles registra corpo, credencial ou cabeçalho `Authorization`;
  revisar ao atualizar o Django.
- **Campo extra novo exige mudar o formatter:** quem quiser registrar outro dado precisa
  acrescentá-lo à lista fechada. Mitigação: é a intenção; obriga uma decisão explícita.

## Quando revisitar
Se a plataforma de logs da 005 exigir outro formato, se o volume pedir amostragem do log de
acesso, ou se surgir necessidade de correlacionar por conta (exigiria nova decisão de LGPD).
