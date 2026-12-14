"""Envelope de erro para DRF e Django (FR-012 a FR-016, SC-003, SC-004)."""

import json
import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import SuspiciousOperation
from django.http import Http404
from django.test import override_settings
from rest_framework import exceptions, status
from rest_framework.test import APIRequestFactory, APITestCase

from apps.core.exceptions import (
    MENSAGENS,
    api_exception_handler,
    bad_request,
    csrf_failure,
    page_not_found,
    permission_denied,
    server_error,
)
from apps.core.logging import RequestIdFilter
from apps.core.tests.urls_falha import MENSAGEM_DA_ASAAS, MENSAGEM_INTERNA
from apps.core.tests.utils import EnvelopeAssertionsMixin

CHAVES_DO_ERRO = {"code", "message", "details", "request_id"}
FORMATO_DO_LOG = "%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s"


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

    def test_suspicious_operation_vira_bad_request_400_sem_log_de_erro(self):
        with self.assertNoLogs("api.errors", level="ERROR"):
            response = self._tratar(SuspiciousOperation("detalhe interno"))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["code"], "bad_request")
        self.assertEqual(response.data["error"]["message"], MENSAGENS["bad_request"])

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
        class ForaDaTabela(exceptions.APIException):
            status_code = status.HTTP_409_CONFLICT
            default_detail = "texto técnico"
            default_code = "codigo_fora_da_tabela"

        response = self._tratar(ForaDaTabela())
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["error"]["code"], "codigo_fora_da_tabela")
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

    def test_falha_de_csrf_responde_403_permission_denied_no_envelope(self):
        request = APIRequestFactory().post("/qualquer/")
        motivo = "CSRF cookie not set."
        response = csrf_failure(request, reason=motivo)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response["Content-Type"], "application/json")
        texto = response.content.decode("utf-8")
        corpo = json.loads(texto)
        self.assertEqual(set(corpo), {"error"})
        self.assertEqual(set(corpo["error"]), CHAVES_DO_ERRO)
        self.assertEqual(corpo["error"]["code"], "permission_denied")
        self.assertEqual(corpo["error"]["message"], MENSAGENS["permission_denied"])
        self.assertIsNone(corpo["error"]["details"])
        self.assertNotIn(motivo, texto)
        self.assertNotIn("CSRF", texto)

    def test_details_e_nulo_fora_de_validation_error(self):
        for exc in (exceptions.NotFound(), exceptions.ParseError(), RuntimeError("x")):
            with self.subTest(exc=type(exc).__name__):
                if isinstance(exc, RuntimeError):
                    with self.assertLogs("api.errors", level="ERROR"):
                        response = self._tratar(exc)
                else:
                    response = self._tratar(exc)
                self.assertIsNone(response.data["error"]["details"])


class CapturaComRequestId(logging.Handler):
    """Handler de captura que passa pelo RequestIdFilter, como o handler de console real.

    O assertLogs instala um handler próprio sem o filtro, então não serve para conferir o
    request_id do registro.
    """

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.addFilter(RequestIdFilter())
        self.setFormatter(logging.Formatter(FORMATO_DO_LOG))
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@override_settings(ROOT_URLCONF="apps.core.tests.urls_falha")
class ErrosPontaAPontaTests(EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        self.client.raise_request_exception = False

    def _capturar(self, nome_do_logger: str) -> CapturaComRequestId:
        handler = CapturaComRequestId()
        logger = logging.getLogger(nome_do_logger)
        logger.addHandler(handler)
        self.addCleanup(logger.removeHandler, handler)
        return handler

    def test_rota_inexistente_sem_credenciais_retorna_404_not_found_no_envelope(self):
        response = self.client.get("/api/v1/nao-existe/")
        self.assertEnvelope(response, 404, "not_found")

    def test_metodo_nao_permitido_retorna_405_method_not_allowed_no_envelope(self):
        response = self.client.post("/so-get/")
        self.assertEnvelope(response, 405, "method_not_allowed")
        self.assertEqual(response["Allow"], "GET")

    def test_falha_interna_fora_do_drf_retorna_500_internal_error_no_envelope(self):
        self._capturar("django.request")
        response = self.client.get("/falha-django/")
        self.assertEnvelope(response, 500, "internal_error")

    def test_falha_interna_dentro_do_drf_retorna_500_internal_error_no_envelope(self):
        self._capturar("api.errors")
        response = self.client.get("/falha-drf/")
        self.assertEnvelope(response, 500, "internal_error")

    def test_resposta_500_nao_contem_stack_trace_sql_nem_caminhos(self):
        self._capturar("django.request")
        self._capturar("api.errors")
        for url in ("/falha-django/", "/falha-drf/"):
            with self.subTest(url=url):
                texto = self.client.get(url).content.decode("utf-8")
                for proibido in ("Traceback", 'File "', "SELECT", "/app", "apps/core"):
                    self.assertNotIn(proibido, texto)
                self.assertNotIn(MENSAGEM_INTERNA, texto)

    def test_falha_interna_registra_log_error_com_o_mesmo_request_id(self):
        for url, nome_do_logger in (
            ("/falha-django/", "django.request"),
            ("/falha-drf/", "api.errors"),
        ):
            with self.subTest(url=url):
                captura = self._capturar(nome_do_logger)
                response = self.client.get(url)
                self.assertEqual(len(captura.records), 1)
                registro = captura.records[0]
                self.assertEqual(registro.levelno, logging.ERROR)
                self.assertIsNotNone(registro.exc_info)
                self.assertEqual(registro.request_id, response["X-Request-ID"])
                self.assertEqual(registro.request_id, response.json()["error"]["request_id"])

    def test_log_da_falha_nao_contem_corpo_nem_authorization(self):
        for url, nome_do_logger in (
            ("/falha-django/", "django.request"),
            ("/falha-drf/", "api.errors"),
        ):
            with self.subTest(url=url):
                captura = self._capturar(nome_do_logger)
                self.client.post(
                    url,
                    data={"senha": "corpo-secreto-123"},
                    format="json",
                    HTTP_AUTHORIZATION="Bearer token-secreto-456",
                )
                texto = "\n".join(captura.format(r) for r in captura.records)
                self.assertTrue(texto)
                self.assertNotIn("corpo-secreto-123", texto)
                self.assertNotIn("token-secreto-456", texto)
                self.assertNotIn("Authorization", texto)

    def test_host_nao_permitido_retorna_400_bad_request_no_envelope(self):
        response = self.client.get("/api/v1/nao-existe/", HTTP_HOST="invalido.exemplo")
        self.assertEnvelope(response, 400, "bad_request")

    def test_host_nao_permitido_traz_x_request_id_no_cabecalho_e_no_corpo(self):
        response = self.client.get(
            "/api/v1/nao-existe/", HTTP_HOST="invalido.exemplo", HTTP_X_REQUEST_ID="host-001"
        )
        erro = self.assertEnvelope(response, 400, "bad_request")
        self.assertEqual(response["X-Request-ID"], "host-001")
        self.assertEqual(erro["request_id"], "host-001")

    @override_settings(DATA_UPLOAD_MAX_NUMBER_FIELDS=2)
    def test_parametros_demais_na_url_retornam_400_bad_request_no_envelope(self):
        response = self.client.get("/so-get/?a=1&b=2&c=3")
        self.assertEnvelope(response, 400, "bad_request")

    def test_permissao_negada_retorna_403_permission_denied_no_envelope(self):
        response = self.client.get("/proibido/")
        self.assertEnvelope(response, 403, "permission_denied")

    def test_request_id_enviado_volta_no_cabecalho_e_no_corpo_do_erro(self):
        response = self.client.get("/api/v1/nao-existe/", HTTP_X_REQUEST_ID="avaliacao-001")
        erro = self.assertEnvelope(response, 404, "not_found")
        self.assertEqual(response["X-Request-ID"], "avaliacao-001")
        self.assertEqual(erro["request_id"], "avaliacao-001")

    def test_conflict_error_responde_409_no_envelope_com_details(self):
        response = self.client.get("/conflito/")
        erro = self.assertEnvelope(response, 409, "conflict")
        self.assertEqual(erro["message"], MENSAGENS["conflict"])
        self.assertEqual(erro["details"], {"campo": ["Mensagem."]})

    def test_conflict_error_sem_details_responde_details_nulo(self):
        response = self.client.get("/conflito-sem-detalhes/")
        erro = self.assertEnvelope(response, 409, "conflict")
        self.assertIsNone(erro["details"])

    def test_gateway_error_responde_502_no_envelope_com_payment_gateway_error(self):
        response = self.client.get("/falha-gateway/")
        erro = self.assertEnvelope(response, 502, "payment_gateway_error")
        self.assertEqual(erro["message"], MENSAGENS["payment_gateway_error"])

    def test_gateway_error_tem_details_nulo(self):
        response = self.client.get("/falha-gateway/")
        erro = self.assertEnvelope(response, 502, "payment_gateway_error")
        self.assertIsNone(erro["details"])

    def test_gateway_error_nao_repete_mensagem_passada_ao_construtor(self):
        response = self.client.get("/falha-gateway-com-mensagem/")
        erro = self.assertEnvelope(response, 502, "payment_gateway_error")
        self.assertEqual(erro["message"], MENSAGENS["payment_gateway_error"])
        texto = response.content.decode("utf-8")
        self.assertNotIn(MENSAGEM_DA_ASAAS, texto)
        self.assertNotIn("walletId", texto)

    def test_respostas_de_erro_sao_application_json(self):
        self._capturar("django.request")
        casos = [
            (lambda: self.client.get("/x/", HTTP_HOST="invalido.exemplo"), 400, "bad_request"),
            (lambda: self.client.get("/proibido/"), 403, "permission_denied"),
            (lambda: self.client.get("/nao-existe/"), 404, "not_found"),
            (lambda: self.client.post("/so-get/"), 405, "method_not_allowed"),
            (lambda: self.client.get("/falha-django/"), 500, "internal_error"),
        ]
        for requisitar, status_esperado, code in casos:
            with self.subTest(status=status_esperado):
                self.assertEnvelope(requisitar(), status_esperado, code)
