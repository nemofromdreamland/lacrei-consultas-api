import logging
import time
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from apps.core.request_id import HEADER, META_KEY, current_request_id, resolve_request_id


class RequestIdMiddleware:
    """Primeiro middleware: define o identificador e o escreve em toda resposta."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = resolve_request_id(request.META.get(META_KEY))
        request.request_id = request_id
        token = current_request_id.set(request_id)
        try:
            response = self.get_response(request)
            response[HEADER] = request_id
            return response
        finally:
            current_request_id.reset(token)


access_logger = logging.getLogger("api.access")

TAMANHO_MAXIMO_DO_CAMINHO = 512


def nivel_do_status(status: int) -> int:
    """INFO abaixo de 400, WARNING de 400 a 499 e ERROR a partir de 500."""
    if status >= 500:
        return logging.ERROR
    if status >= 400:
        return logging.WARNING
    return logging.INFO


class AccessLogMiddleware:
    """Um registro em api.access por requisição atendida (ADR 0014).

    Só método, caminho sem query string, status e duração: nada de corpo, cabeçalhos ou conta.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        inicio = time.perf_counter()
        response = self.get_response(request)
        duracao_ms = int((time.perf_counter() - inicio) * 1000)
        access_logger.log(
            nivel_do_status(response.status_code),
            "Requisição atendida.",
            extra={
                "method": request.method,
                "path": request.path[:TAMANHO_MAXIMO_DO_CAMINHO],
                "status": response.status_code,
                "duration_ms": duracao_ms,
            },
        )
        return response
