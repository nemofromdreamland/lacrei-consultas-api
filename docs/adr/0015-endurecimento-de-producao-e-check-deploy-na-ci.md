# ADR 0015 — Endurecimento de produção e `check --deploy` sem alertas na CI

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 002-seguranca-auth-logs

## Contexto
A seção Vigência da constituição torna obrigatório, a partir desta spec, que
`manage.py check --deploy` (a checagem de segurança de implantação do Django) rode sem alertas
com as settings de produção; o FR-006 da 001 pedia HSTS, HTTPS e cookies seguros. Medido antes de
mudar: 4 alertas (`security.W002`, `W003`, `W004`, `W008`), e definir HSTS faz surgir `W005` e
`W021`. Sem `--fail-level WARNING`, o comando sai com código 0 mesmo com alertas. O serviço vai
ficar atrás de um proxy que termina o HTTPS (005), e o health é chamado por HTTP interno.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Silenciar W002, W003 e W021 em `SILENCED_SYSTEM_CHECKS` | Menos configuração | A constituição pede "sem alertas"; esconde o problema |
| HSTS curto (1 h) no início | Erro de HTTPS se desfaz rápido | Exige trocar o valor na 005 |
| Job separado na CI | Isolado | Mais um ambiente Poetry a instalar, sem ganho |
| **Corrigir todos os alertas + passo no job `lint`** | Nada silenciado; reprova qualquer alerta novo | HSTS longo é difícil de desfazer |

## Decisão
`config/settings/production.py` (vale para `staging` e `production`):
`SECURE_SSL_REDIRECT = True` com `SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]` (o health
responde por HTTP e HTTPS); `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, sem o
qual o redirecionamento entraria em loop atrás do proxy; `SECURE_HSTS_SECONDS` de
`DJANGO_SECURE_HSTS_SECONDS` (padrão 31536000, 1 ano), com `INCLUDE_SUBDOMAINS` e `PRELOAD`;
`SESSION_COOKIE_SECURE` e `CSRF_COOKIE_SECURE`. Em `base.py`: `CsrfViewMiddleware`,
`XFrameOptionsMiddleware` (`X-Frame-Options: DENY`) e `CSRF_FAILURE_VIEW` respondendo 403
`permission_denied` no envelope. O 301 para HTTPS não tem corpo (exceção do contrato `erros.md`,
testada). Nenhum alerta em `SILENCED_SYSTEM_CHECKS`. Na CI, o job `lint` roda
`check --deploy --fail-level WARNING` com as settings de produção, hosts e `POSTGRES_*` fictícios
e uma `DJANGO_SECRET_KEY` aleatória gerada no passo. Prova de reprovação feita localmente: sem
`SECURE_SSL_REDIRECT`, o mesmo comando sai com código 1 (`security.W008`).

## Do que abrimos mão
- **HSTS de 1 ano é difícil de desfazer:** um navegador que recebeu o cabeçalho só aceita HTTPS
  no domínio (e subdomínios) por 1 ano. Mitigação: só vale em produção; o valor pode ser
  reduzido por `DJANGO_SECURE_HSTS_SECONDS`; o `preload` só autoriza a inclusão na lista dos
  navegadores, que exige um envio manual que não será feito.
- **Exceção do health no redirecionamento:** o health responde por HTTP puro. Mitigação: não
  traz dado sensível; a spec 005 confere a plataforma e pode retirar a exceção.
- **Confiança no `X-Forwarded-Proto`:** sem um proxy que sempre define ou sobrescreve o
  cabeçalho, um cliente poderia se passar por HTTPS. Mitigação: confirmado na 005, na plataforma.
- **Middlewares sem uso hoje:** CSRF e X-Frame-Options não mudam nenhuma resposta atual (as
  views do DRF são isentas de CSRF). Mitigação: custo de microssegundos por requisição; ficam
  prontos para qualquer view do Django.
- **CI depende de `--fail-level WARNING`:** se alguém remover a opção, o passo fica verde com
  alertas. Mitigação: comentário no YAML e no README.

## Quando revisitar
Na spec 005, ao conhecer o proxy da plataforma (retirar a exceção do health, confirmar o
`X-Forwarded-Proto`) ou se alguma versão nova do Django trouxer alertas novos.

**Nota de encerramento (2026-12-10, spec 005):** a exceção do health no redirecionamento HTTPS foi mantida, porque a verificação de saúde do Render conta 3xx como saudável. Ver ADR 0029.
