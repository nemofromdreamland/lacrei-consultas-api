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
