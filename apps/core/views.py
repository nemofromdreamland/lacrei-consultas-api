from django.conf import settings
from drf_spectacular.views import SpectacularJSONAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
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


class ErrosEmJsonMixin(APIView):
    """Faz qualquer erro das rotas de documentação sair no envelope JSON (P4, FR-020).

    As views do drf-spectacular só têm renderizadores próprios: a página usa o
    `TemplateHTMLRenderer`, que numa exceção (405, 429) procura um template `405.html` e, sem
    ele, devolve o texto do status em HTML; o schema usa o `OpenApiJsonRenderer`, que mandaria o
    envelope com o tipo de conteúdo do OpenAPI. O handler de exceções do projeto já monta o
    envelope; aqui só se troca o renderizador da resposta de erro pelo `JSONRenderer`.
    """

    def handle_exception(self, exc: Exception) -> Response:
        response = super().handle_exception(exc)
        self.request.accepted_renderer = JSONRenderer()
        self.request.accepted_media_type = "application/json"
        return response


class SchemaView(ErrosEmJsonMixin, SpectacularJSONAPIView):
    """GET /api/v1/schema/: schema OpenAPI 3.0 em JSON, gerado do código a cada chamada.

    Público pela exceção "documentação da API" da P3: permissão e autenticação vêm de
    `SERVE_PERMISSIONS` (`AllowAny`) e `SERVE_AUTHENTICATION` (nenhuma, então um token inválido no
    cabeçalho é ignorado). O limite anônimo continua valendo.
    """

    http_method_names = ["get"]


class DocumentacaoView(ErrosEmJsonMixin, SpectacularSwaggerView):
    """GET /api/v1/docs/: página da Swagger UI (HTML) que lê o schema de /api/v1/schema/.

    Pública pela exceção "documentação da API" da P3, como a `SchemaView`. Só a resposta 200 é
    HTML (interpretação da P4 confirmada para a spec 005); erros saem no envelope JSON.
    """

    http_method_names = ["get"]
