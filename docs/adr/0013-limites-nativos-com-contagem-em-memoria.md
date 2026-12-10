# ADR 0013 — Limites nativos do DRF com contagem em memória e proxies declarados

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 002-seguranca-auth-logs

## Contexto
O pedido de token é onde acontece força bruta (tentar senhas em sequência), e qualquer rota pode
ser sobrecarregada. A spec pede limites distintos por janela de tempo, 429 no envelope com
`Retry-After` e o health sem limite (orquestradores o chamam a cada poucos segundos). Ainda há uma
única instância e nenhum serviço de cache. Dois fatos medidos pesaram: o DRF lê as taxas na
importação das classes (`override_settings` não as muda nos testes) e, sem `NUM_PROXIES`, usa o
`X-Forwarded-For` inteiro como identidade, o que deixa qualquer cliente burlar o limite trocando
o cabeçalho.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `django-ratelimit` | Decorators por view | Dependência nova para o que o DRF já faz (P8) |
| Redis como cache compartilhado | Contagem única entre workers e instâncias | Serviço novo no compose e na produção, para uma instância só |
| **Classes nativas do DRF + `LocMemCache` por processo** | Sem dependência nem serviço; 429 já sai no envelope desde a 001 | Contagem por worker e perdida ao reiniciar |

## Decisão
Padrão global `AnonRateThrottle` (por IP) e `UserRateThrottle` (por conta). `ObterTokenView` usa
só `ScopedRateThrottle` com escopo `auth_token` (por IP), checado antes da senha: tentativas
erradas contam. Health com `throttle_classes = []`. Padrões: `auth_token` 5/min, `anon`
60/hora, `user` 1000/hora, em `THROTTLE_RATE_TOKEN`, `THROTTLE_RATE_ANON` e
`THROTTLE_RATE_USER`, validadas na carga por `env_rate()` (sem isso, um valor inválido só
falharia na primeira requisição, com 500). `NUM_PROXIES` vem de `THROTTLE_NUM_PROXIES` (padrão
`0`, que usa o IP da conexão e ignora o cabeçalho). `CACHES` com `LocMemCache` em `base.py`.
Nos testes, `config/settings/test.py` usa `DummyCache` (o limite nunca dispara; senão a contagem
anônima se acumularia entre os 183 testes e passaria de 60/hora) e só `test_limites.py` liga o
`LocMemCache` com `override_settings(CACHES=...)`, trocando as taxas com
`mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", ...)` e limpando o cache no `setUp`.

## Do que abrimos mão
- **Limite multiplicado pelo número de workers:** cada worker do gunicorn conta sozinho; com
  `WEB_CONCURRENCY=2`, alguém pode fazer até 10 pedidos de token por minuto em vez de 5.
  Mitigação: o pedido de token custa um hash PBKDF2 de 1.000.000 de iterações, o que também
  freia a força bruta.
- **Contagem zerada ao reiniciar:** um deploy ou reinício libera quem estava bloqueado.
  Mitigação: janelas curtas (1 min no token) tornam o ganho pequeno.
- **IP real depende de configuração:** atrás de um proxy, `THROTTLE_NUM_PROXIES=0` faria todos
  os clientes contarem como o IP do proxy. Mitigação: a spec 005 define o valor da plataforma
  (provavelmente `1`); o padrão `0` é o seguro sem proxy.
- **Testes não exercitam o limite global fora de `test_limites.py`:** com `DummyCache`, um erro de
  configuração só apareceria nesse arquivo. Mitigação: `test_limites.py` cobre token, anônimo,
  autenticado, `Retry-After`, fim da janela e health sem limite.

## Quando revisitar
Quando houver mais de uma instância ou um proxy na frente (spec 005): cache compartilhado
(Redis ou o cache do banco) e `THROTTLE_NUM_PROXIES` da plataforma.

**Nota de encerramento (2026-12-10, spec 005):** em produção, a contagem passou para o cache em banco (`DatabaseCache`, tabela `cache_limites`), compartilhada entre processos e preservada no deploy, e `THROTTLE_NUM_PROXIES` é medido no Render (valor a medir no primeiro deploy pela main). Ver ADR 0028.
