"""URLconf só de teste: provoca 500, 403, 405, 409 e 502 para conferir o envelope de erro.

Ao trocar ROOT_URLCONF, o Django procura os handlers de erro neste módulo, por isso eles são
reexportados de config.urls.
"""

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.urls import path
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import ConflictError, GatewayError
from config.urls import handler400, handler403, handler404, handler500

__all__ = ["handler400", "handler403", "handler404", "handler500", "urlpatterns"]

MENSAGEM_INTERNA = "SELECT * FROM segredo WHERE caminho = '/app/apps/core/x.py'"
MENSAGEM_COM_DADO_PESSOAL = "contato: pessoa@exemplo.com"
MENSAGEM_DA_ASAAS = "HTTP 400 em https://api-sandbox.asaas.com/v3/payments: walletId inválido"


class SemPermissaoSoParaTeste(APIView):
    """Isola o comportamento testado da autenticação e da permissão padrão.

    Sem isso, o Authorization enviado por alguns testes seria validado pelo JWT global e a view
    responderia 401 antes de chegar ao erro testado. Nunca usado fora desta URLconf.
    """

    authentication_classes = []

    def check_permissions(self, request):
        return None


def falha_django(request: HttpRequest):
    raise RuntimeError(MENSAGEM_INTERNA)


def permissao_negada(request: HttpRequest):
    raise PermissionDenied("detalhe interno da permissão")


class FalhaDRF(SemPermissaoSoParaTeste):
    def get(self, request):
        raise RuntimeError(MENSAGEM_INTERNA)

    def post(self, request):
        raise RuntimeError(MENSAGEM_INTERNA)


def falha_com_dado_pessoal(request: HttpRequest):
    raise ValueError(MENSAGEM_COM_DADO_PESSOAL)


class FalhaDRFComDadoPessoal(SemPermissaoSoParaTeste):
    def get(self, request):
        raise ValueError(MENSAGEM_COM_DADO_PESSOAL)


class SoGet(SemPermissaoSoParaTeste):
    http_method_names = ["get"]

    def get(self, request):
        return Response({"ok": True})


class Conflito(SemPermissaoSoParaTeste):
    def get(self, request):
        raise ConflictError({"campo": ["Mensagem."]})


class ConflitoSemDetalhes(SemPermissaoSoParaTeste):
    def get(self, request):
        raise ConflictError()


class FalhaGateway(SemPermissaoSoParaTeste):
    def get(self, request):
        raise GatewayError()


class FalhaGatewayComMensagem(SemPermissaoSoParaTeste):
    def get(self, request):
        raise GatewayError(MENSAGEM_DA_ASAAS)


urlpatterns = [
    path("falha-django/", falha_django),
    path("falha-drf/", FalhaDRF.as_view()),
    path("so-get/", SoGet.as_view()),
    path("proibido/", permissao_negada),
    path("falha-com-dado-pessoal/", falha_com_dado_pessoal),
    path("falha-drf-com-dado-pessoal/", FalhaDRFComDadoPessoal.as_view()),
    path("conflito/", Conflito.as_view()),
    path("conflito-sem-detalhes/", ConflitoSemDetalhes.as_view()),
    path("falha-gateway/", FalhaGateway.as_view()),
    path("falha-gateway-com-mensagem/", FalhaGatewayComMensagem.as_view()),
]
