"""Envelope de erro para DRF e Django (FR-012 a FR-016, SC-003, SC-004)."""

import json

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.test import APIRequestFactory, APITestCase

from apps.core.exceptions import (
    MENSAGENS,
    api_exception_handler,
    bad_request,
    page_not_found,
    permission_denied,
    server_error,
)

CHAVES_DO_ERRO = {"code", "message", "details", "request_id"}


class ExceptionHandlerTests(APITestCase):
    def _tratar(self, exc: Exception):
        return api_exception_handler(exc, {})

    def test_excecoes_do_drf_usam_default_code_e_mensagem_da_tabela(self):
        casos = [
            (exceptions.ParseError(), 400, "parse_error"),
            (exceptions.NotAuthenticated(), 401, "not_authenticated"),
            (exceptions.AuthenticationFailed(), 401, "authentication_failed"),
            (exceptions.PermissionDenied(), 403, "permission_denied"),
            (exceptions.NotFound(), 404, "not_found"),
            (exceptions.MethodNotAllowed("POST"), 405, "method_not_allowed"),
            (exceptions.NotAcceptable(), 406, "not_acceptable"),
            (exceptions.UnsupportedMediaType("text/plain"), 415, "unsupported_media_type"),
            (exceptions.Throttled(wait=10), 429, "throttled"),
        ]
        for exc, status_esperado, code in casos:
            with self.subTest(code=code):
                response = self._tratar(exc)
                self.assertEqual(response.status_code, status_esperado)
                self.assertEqual(set(response.data["error"]), CHAVES_DO_ERRO)
                self.assertEqual(response.data["error"]["code"], code)
                self.assertEqual(response.data["error"]["message"], MENSAGENS[code])

    def test_validation_error_vira_validation_error_com_erros_por_campo_em_details(self):
        response = self._tratar(exceptions.ValidationError({"nome": ["Campo obrigatório."]}))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["code"], "validation_error")
        self.assertEqual(response.data["error"]["details"], {"nome": ["Campo obrigatório."]})

    def test_http404_do_django_vira_not_found(self):
        response = self._tratar(Http404("detalhe interno"))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["error"]["code"], "not_found")

    def test_permission_denied_do_django_vira_permission_denied(self):
        response = self._tratar(DjangoPermissionDenied("detalhe interno"))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["error"]["code"], "permission_denied")

    def test_excecao_inesperada_vira_internal_error_500_e_registra_em_api_errors(self):
        with self.assertLogs("api.errors", level="ERROR") as logs:
            response = self._tratar(RuntimeError("falha interna"))
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.data["error"]["code"], "internal_error")
        self.assertEqual(len(logs.records), 1)
        self.assertIsNotNone(logs.records[0].exc_info)

    def test_mensagem_nao_usa_texto_da_excecao_original(self):
        response = self._tratar(exceptions.NotFound("SELECT * FROM segredo em /app/x.py"))
        corpo = json.dumps(response.data, ensure_ascii=False)
        self.assertNotIn("SELECT", corpo)
        self.assertNotIn("/app/x.py", corpo)
        self.assertEqual(response.data["error"]["message"], MENSAGENS["not_found"])

    def test_apiexception_fora_da_tabela_usa_default_code_e_mensagem_generica(self):
        class Conflito(exceptions.APIException):
            status_code = status.HTTP_409_CONFLICT
            default_detail = "texto técnico"
            default_code = "conflict"

        response = self._tratar(Conflito())
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["error"]["code"], "conflict")
        self.assertEqual(
            response.data["error"]["message"], "Não foi possível concluir a requisição."
        )

    def test_handlers_do_django_devolvem_envelope_json(self):
        request = APIRequestFactory().get("/qualquer/")
        casos = [
            (bad_request(request, Exception("x")), 400, "bad_request"),
            (permission_denied(request, Exception("x")), 403, "permission_denied"),
            (page_not_found(request, Exception("x")), 404, "not_found"),
            (server_error(request), 500, "internal_error"),
        ]
        for response, status_esperado, code in casos:
            with self.subTest(status=status_esperado):
                self.assertEqual(response.status_code, status_esperado)
                self.assertEqual(response["Content-Type"], "application/json")
                corpo = json.loads(response.content)
                self.assertEqual(set(corpo), {"error"})
                self.assertEqual(set(corpo["error"]), CHAVES_DO_ERRO)
                self.assertEqual(corpo["error"]["code"], code)
                self.assertEqual(corpo["error"]["message"], MENSAGENS[code])

    def test_details_e_nulo_fora_de_validation_error(self):
        for exc in (exceptions.NotFound(), exceptions.ParseError(), RuntimeError("x")):
            with self.subTest(exc=type(exc).__name__):
                if isinstance(exc, RuntimeError):
                    with self.assertLogs("api.errors", level="ERROR"):
                        response = self._tratar(exc)
                else:
                    response = self._tratar(exc)
                self.assertIsNone(response.data["error"]["details"])
