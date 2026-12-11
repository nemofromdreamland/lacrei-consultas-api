"""Envelope de erro único para o DRF e para o Django (ADR 0004).

Formato: {"error": {"code", "message", "details", "request_id"}}. A mensagem vem sempre da
tabela abaixo, nunca do texto da exceção original, para não vazar detalhe técnico.
"""

import logging
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import SuspiciousOperation
from django.http import Http404, HttpRequest, JsonResponse
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import set_rollback

from apps.core.request_id import get_request_id

logger = logging.getLogger("api.errors")
auth_logger = logging.getLogger("api.auth")

MENSAGENS: dict[str, str] = {
    "bad_request": "Requisição inválida.",
    "validation_error": "Dados inválidos. Confira os campos informados.",
    "parse_error": "Não foi possível ler o corpo da requisição.",
    "not_authenticated": "Autenticação necessária.",
    "authentication_failed": "Não foi possível autenticar com as credenciais informadas.",
    "token_not_valid": "Token inválido ou expirado.",
    "permission_denied": "Você não tem permissão para esta ação.",
    "not_found": "Recurso não encontrado.",
    "method_not_allowed": "Método não permitido para este endereço.",
    "conflict": "Os dados informados conflitam com um cadastro existente.",
    "payment_gateway_error": (
        "Não foi possível falar com o serviço de pagamentos. Tente novamente em alguns minutos."
    ),
    "not_acceptable": "Formato de resposta não suportado.",
    "unsupported_media_type": "Tipo de conteúdo não suportado.",
    "throttled": "Muitas requisições. Tente novamente mais tarde.",
    "internal_error": "Ocorreu um erro interno. Tente novamente mais tarde.",
}

MENSAGEM_GENERICA_CLIENTE = "Não foi possível concluir a requisição."


class ConflictError(exceptions.APIException):
    """Conflito com uma regra de negócio (409 `conflict`), levantado pelos serviços.

    `details` (campo → lista de mensagens) é escrito pelo serviço e vai para o envelope; nunca
    deve ser copiado de uma exceção do banco (nome de restrição, SQL ou valor de outro registro).
    """

    status_code = 409
    default_code = "conflict"
    default_detail = "Conflito."

    def __init__(self, details: dict[str, list[str]] | None = None) -> None:
        super().__init__()
        self.details = details


class GatewayError(exceptions.APIException):
    """Falha ao falar com a Asaas (502 `payment_gateway_error`; spec 006, research.md R15).

    Levantada pelos serviços de pagamento quando a Asaas não responde no prazo, responde 5xx,
    recusa com 4xx ou devolve algo ilegível. O envelope leva a mensagem da tabela e `details`
    nulo: o texto recebido no construtor é descartado, porque poderia trazer endereço, corpo ou
    mensagem da Asaas.
    """

    status_code = 502
    default_code = "payment_gateway_error"
    default_detail = "Falha no serviço de pagamentos."

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__()


def mensagem_para(code: str, status_code: int) -> str:
    """Mensagem da tabela; fora dela, mensagem genérica pela faixa do status HTTP."""
    if code in MENSAGENS:
        return MENSAGENS[code]
    if status_code >= 500:
        return MENSAGENS["internal_error"]
    return MENSAGEM_GENERICA_CLIENTE


def montar_envelope(code: str, status_code: int, details: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": mensagem_para(code, status_code),
            "details": details,
            "request_id": get_request_id(),
        }
    }


def _detalhes_de_validacao(detail: Any) -> Any:
    if isinstance(detail, list):
        return {"non_field_errors": detail}
    return detail


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    """EXCEPTION_HANDLER do DRF: toda exceção vira o envelope, sem depender de DEBUG."""
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()
    elif isinstance(exc, SuspiciousOperation):
        # Requisição malformada (ex.: parâmetros demais): 400, como o Django faria fora do DRF.
        # O log leva só o tipo, porque a mensagem pode trazer dados enviados pela pessoa cliente.
        logger.warning("Requisição suspeita recusada: %s.", type(exc).__name__)
        set_rollback()
        return Response(montar_envelope("bad_request", 400), status=400)

    if not isinstance(exc, exceptions.APIException):
        logger.error("Erro inesperado ao processar a requisição.", exc_info=exc)
        set_rollback()
        return Response(montar_envelope("internal_error", 500), status=500)

    headers: dict[str, str] = {}
    auth_header = getattr(exc, "auth_header", None)
    if auth_header:
        headers["WWW-Authenticate"] = auth_header
    wait = getattr(exc, "wait", None)
    if wait:
        headers["Retry-After"] = str(int(wait))

    if isinstance(exc, exceptions.ValidationError):
        corpo = montar_envelope(
            "validation_error", exc.status_code, _detalhes_de_validacao(exc.detail)
        )
    elif isinstance(exc, ConflictError):
        corpo = montar_envelope(str(exc.default_code), exc.status_code, exc.details)
    else:
        corpo = montar_envelope(str(exc.default_code), exc.status_code)

    if exc.status_code == 401:
        # Só o código do envelope: nada de usuário, senha, token ou cabeçalho (FR-023).
        auth_logger.warning("Falha de autenticação. código=%s", corpo["error"]["code"])

    set_rollback()
    return Response(corpo, status=exc.status_code, headers=headers)


def _resposta_django(code: str, status_code: int) -> JsonResponse:
    return JsonResponse(
        montar_envelope(code, status_code),
        status=status_code,
        json_dumps_params={"ensure_ascii": False},
    )


def bad_request(request: HttpRequest, exception: Exception) -> JsonResponse:
    return _resposta_django("bad_request", 400)


def permission_denied(request: HttpRequest, exception: Exception) -> JsonResponse:
    return _resposta_django("permission_denied", 403)


def csrf_failure(request: HttpRequest, reason: str = "") -> JsonResponse:
    """CSRF_FAILURE_VIEW: 403 no envelope em vez da página HTML do Django; `reason` não sai."""
    return _resposta_django("permission_denied", 403)


def page_not_found(request: HttpRequest, exception: Exception) -> JsonResponse:
    return _resposta_django("not_found", 404)


def server_error(request: HttpRequest) -> JsonResponse:
    return _resposta_django("internal_error", 500)
