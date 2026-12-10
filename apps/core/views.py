from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.health import banco_disponivel


class HealthView(APIView):
    """GET /api/v1/health/: público (única exceção de P3 nesta spec), só GET.

    Com o banco indisponível responde 503 com o próprio corpo de saúde, não com o envelope de
    erro (exceção prevista em P4 desde a constituição 1.1.0).

    Sem autenticação (com o JWT global, um token inválido daria 401 aqui) e sem limite de
    requisições (FR-011), para o monitoramento nunca ser bloqueado.
    """

    authentication_classes = []
    throttle_classes = []
    permission_classes = [AllowAny]
    http_method_names = ["get"]

    def get(self, request: Request) -> Response:
        database = "ok" if banco_disponivel() else "unavailable"
        corpo = {
            "status": database,
            "database": database,
            "environment": settings.APP_ENV,
            "version": settings.APP_VERSION,
        }
        return Response(corpo, status=200 if database == "ok" else 503)
