"""Autenticação do webhook da Asaas por token próprio (FR-013, research.md R9).

A Asaas manda o token cadastrado no painel no cabeçalho `asaas-access-token`. Só esse cabeçalho é
lido: token no corpo, na query string ou no `Authorization` não conta, e um JWT da spec 002 não
abre o webhook. Sem token configurado (`ASAAS_WEBHOOK_TOKEN` vazio), tudo é recusado.

Armadilhas (tasks.md, 1 e 2): `authenticate` nunca devolve `None` (com a permissão aberta do
webhook, `None` deixaria o pedido seguir sem token) e `authenticate_header` existe (sem ele o DRF
troca o 401 por 403). O valor recebido nunca vai para log nem para mensagem; o handler de erros
da spec 002 registra só o código do envelope.
"""

import hmac

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

# Cabeçalho `asaas-access-token`, como o Django o põe no META.
CABECALHO_DO_WEBHOOK = "HTTP_ASAAS_ACCESS_TOKEN"

# Valor do `WWW-Authenticate` no 401: texto fixo, sem nada do pedido.
DESAFIO_WEBHOOK = 'Token realm="webhook"'


class TokenWebhookAsaas(BaseAuthentication):
    """Confere o cabeçalho `asaas-access-token` com `ASAAS_WEBHOOK_TOKEN` em tempo constante."""

    def authenticate(self, request: Request) -> tuple[AnonymousUser, None]:
        # Lido a cada pedido (não na importação), para o override_settings dos testes valer.
        esperado = settings.ASAAS_WEBHOOK_TOKEN or ""
        recebido = request.META.get(CABECALHO_DO_WEBHOOK) or ""
        # Os dois lados sempre passam pelo compare_digest, mesmo vazios, e só depois se decide.
        iguais = hmac.compare_digest(recebido.encode("utf-8"), esperado.encode("utf-8"))
        if not esperado or not recebido or not iguais:
            raise AuthenticationFailed()
        return AnonymousUser(), None

    def authenticate_header(self, request: Request) -> str:
        return DESAFIO_WEBHOOK
