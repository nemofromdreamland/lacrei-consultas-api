"""URLconf só de teste: provoca 500, 403 e 405 para conferir o envelope de erro.

Ao trocar ROOT_URLCONF, o Django procura os handlers de erro neste módulo, por isso eles são
reexportados de config.urls.
"""

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.urls import path
from rest_framework.response import Response
from rest_framework.views import APIView

from config.urls import handler400, handler403, handler404, handler500

__all__ = ["handler400", "handler403", "handler404", "handler500", "urlpatterns"]

MENSAGEM_INTERNA = "SELECT * FROM segredo WHERE caminho = '/app/apps/core/x.py'"


class SemPermissaoSoParaTeste(APIView):
    """Isola o comportamento testado da permissão padrão. Nunca usado fora desta URLconf."""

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


class SoGet(SemPermissaoSoParaTeste):
    http_method_names = ["get"]

    def get(self, request):
        return Response({"ok": True})


urlpatterns = [
    path("falha-django/", falha_django),
    path("falha-drf/", FalhaDRF.as_view()),
    path("so-get/", SoGet.as_view()),
    path("proibido/", permissao_negada),
]
