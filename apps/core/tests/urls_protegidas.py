"""URLconf só de teste: as rotas reais da API mais uma rota protegida (research R5).

A rota protegida usa a autenticação e a permissão padrão, como as rotas de domínio das specs
003 e 004 vão usar. Ao trocar ROOT_URLCONF, o Django procura os handlers de erro neste módulo,
por isso eles são reexportados de config.urls.
"""

from django.urls import include, path
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from config.urls import handler400, handler403, handler404, handler500

__all__ = ["handler400", "handler403", "handler404", "handler500", "urlpatterns"]


class RotaProtegida(APIView):
    """Exige JWT válido (padrão do projeto). Nunca usada fora dos testes."""

    def get(self, request: Request) -> Response:
        return Response({"ok": True})

    def post(self, request: Request) -> Response:
        return Response({"ok": True})


urlpatterns = [
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/protegida/", RotaProtegida.as_view()),
]
