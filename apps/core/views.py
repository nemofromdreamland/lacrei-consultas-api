from typing import Any

from django.conf import settings
from django.http import HttpRequest
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from drf_spectacular.views import SpectacularJSONAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.health import banco_disponivel
from apps.core.schema import SaudeSerializer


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

    @extend_schema(
        summary="Saúde da API e do banco",
        description=(
            "Responde sem token e sem limite de requisições, para monitoramento. Com o banco "
            "indisponível, responde 503 com o mesmo corpo de saúde, sem o envelope de erro "
            "(única exceção da P4). `version` é o commit publicado."
        ),
        auth=[],
        responses={
            200: SaudeSerializer,
            503: OpenApiResponse(
                SaudeSerializer,
                description="Banco indisponível: mesmo corpo de saúde, sem o envelope (P4).",
                examples=[
                    OpenApiExample(
                        "Banco indisponível",
                        value={
                            "status": "unavailable",
                            "database": "unavailable",
                            "environment": "production",
                            "version": "3f2a9c1d",
                        },
                        response_only=True,
                        status_codes=["503"],
                    )
                ],
            ),
        },
    )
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


class SemParametrosLangEVersionMixin(APIView):
    """Descarta `?lang=` e `?version=` antes de o drf-spectacular lê-los (P3, achado C1).

    As views do drf-spectacular leem os dois direto da query string, sem serializer: o `version`
    voltava no `info.version` do schema e no cabeçalho `Content-Disposition` (com quebra de
    linha no valor, o Django recusa o cabeçalho e a rota respondia 500), e os dois iam para o
    endereço do schema na página. A API tem uma versão só (`v1`) e textos só em pt-BR.
    """

    PARAMETROS_DESCARTADOS = ("lang", "version")

    def initialize_request(self, request: HttpRequest, *args: Any, **kwargs: Any) -> Request:
        if any(nome in request.GET for nome in self.PARAMETROS_DESCARTADOS):
            consulta = request.GET.copy()
            for nome in self.PARAMETROS_DESCARTADOS:
                consulta.pop(nome, None)
            request.GET = consulta
        return super().initialize_request(request, *args, **kwargs)


class SchemaView(ErrosEmJsonMixin, SemParametrosLangEVersionMixin, SpectacularJSONAPIView):
    """GET /api/v1/schema/: schema OpenAPI 3.0 em JSON, gerado do código a cada chamada.

    Público pela exceção "documentação da API" da P3: permissão e autenticação vêm de
    `SERVE_PERMISSIONS` (`AllowAny`) e `SERVE_AUTHENTICATION` (nenhuma, então um token inválido no
    cabeçalho é ignorado). O limite anônimo continua valendo.
    """

    http_method_names = ["get"]


class DocumentacaoView(ErrosEmJsonMixin, SemParametrosLangEVersionMixin, SpectacularSwaggerView):
    """GET /api/v1/docs/: página da Swagger UI (HTML) que lê o schema de /api/v1/schema/.

    Pública pela exceção "documentação da API" da P3, como a `SchemaView`. Só a resposta 200 é
    HTML (interpretação da P4 confirmada para a spec 005); erros saem no envelope JSON.
    """

    http_method_names = ["get"]
