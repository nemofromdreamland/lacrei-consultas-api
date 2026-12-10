"""Registros em JSON, log de acesso e ausência de dados pessoais (FR-019 a FR-023)."""

import json
import logging
import re
import sys
from datetime import UTC, datetime

from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import RequestFactory, override_settings
from rest_framework.test import APITestCase

from apps.core.logging import JsonFormatter
from apps.core.middleware import AccessLogMiddleware
from apps.core.tests.utils import capturar_logs

LOGGERS_DA_REQUISICAO = ("api", "django", "django.request")


def _registro(
    mensagem: str = "Mensagem fixa.",
    *,
    nivel: int = logging.INFO,
    nome: str = "api.teste",
    exc_info=None,
    extra: dict | None = None,
) -> logging.LogRecord:
    registro = logging.LogRecord(nome, nivel, __file__, 10, mensagem, None, exc_info)
    for chave, valor in (extra or {}).items():
        setattr(registro, chave, valor)
    return registro


def _formatar(registro: logging.LogRecord) -> tuple[str, dict]:
    linha = JsonFormatter().format(registro)
    return linha, json.loads(linha)


def _exc_info_de(funcao):
    try:
        funcao()
    except Exception:
        return sys.exc_info()
    raise AssertionError("a função deveria levantar uma exceção")


class JsonFormatterTests(APITestCase):
    def test_formatter_gera_uma_linha_json_com_as_chaves_fixas(self):
        linha, dados = _formatar(_registro(nivel=logging.WARNING))
        self.assertNotIn("\n", linha)
        self.assertEqual(set(dados), {"timestamp", "level", "logger", "message", "request_id"})
        self.assertEqual(dados["level"], "WARNING")
        self.assertEqual(dados["logger"], "api.teste")
        self.assertEqual(dados["message"], "Mensagem fixa.")

    def test_formatter_timestamp_em_utc_com_milissegundos(self):
        registro = _registro()
        registro.created = datetime(2026, 12, 9, 14, 3, 12, 481000, tzinfo=UTC).timestamp()
        registro.msecs = 481.0
        _, dados = _formatar(registro)
        self.assertEqual(dados["timestamp"], "2026-12-09T14:03:12.481Z")
        self.assertRegex(
            _formatar(_registro())[1]["timestamp"],
            re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"),
        )

    def test_formatter_request_id_traco_fora_de_requisicao(self):
        _, dados = _formatar(_registro())
        self.assertEqual(dados["request_id"], "-")

    def test_formatter_inclui_extras_da_lista_permitida(self):
        extra = {"method": "GET", "path": "/api/v1/health/", "status": 200, "duration_ms": 12}
        _, dados = _formatar(_registro(extra=extra))
        for chave, valor in extra.items():
            self.assertEqual(dados[chave], valor)

    def test_formatter_descarta_extra_fora_da_lista(self):
        linha, dados = _formatar(_registro(extra={"username": "ana", "body": "x", "status": 1}))
        self.assertNotIn("username", dados)
        self.assertNotIn("body", dados)
        self.assertNotIn("ana", linha)
        self.assertEqual(dados["status"], 1)

    def test_formatter_preserva_acentos_sem_escapar(self):
        linha, dados = _formatar(_registro("Requisição atendida."))
        self.assertIn("Requisição atendida.", linha)
        self.assertEqual(dados["message"], "Requisição atendida.")

    def test_formatter_excecao_traz_tipo_pilha_e_causas(self):
        def falhar():
            try:
                raise KeyError("x")
            except KeyError as erro:
                raise ValueError("y") from erro

        _, dados = _formatar(_registro(nivel=logging.ERROR, exc_info=_exc_info_de(falhar)))
        excecao = dados["exception"]
        self.assertEqual(set(excecao), {"type", "stack", "causes"})
        self.assertEqual(excecao["type"], "builtins.ValueError")
        self.assertEqual(excecao["causes"], ["builtins.KeyError"])
        self.assertTrue(excecao["stack"])
        self.assertRegex(excecao["stack"][-1], r"^apps/core/tests/test_logs\.py:\d+ em falhar$")

    def test_formatter_excecao_nao_traz_mensagem_com_dado_pessoal(self):
        def falhar():
            try:
                raise ValueError("pessoa@exemplo.com")
            except ValueError:
                raise RuntimeError("cpf 123") from None

        def falhar_encadeado():
            try:
                raise ValueError("pessoa@exemplo.com")
            except ValueError as erro:
                raise RuntimeError("cpf 123") from erro

        for funcao in (falhar, falhar_encadeado):
            with self.subTest(funcao=funcao.__name__):
                linha, dados = _formatar(
                    _registro(nivel=logging.ERROR, exc_info=_exc_info_de(funcao))
                )
                self.assertEqual(dados["exception"]["type"], "builtins.RuntimeError")
                for proibido in ("pessoa@exemplo.com", "cpf 123", "raise ", "Traceback"):
                    self.assertNotIn(proibido, linha)

    def test_formatter_descarta_stack_info(self):
        registro = _registro()
        registro.stack_info = 'Stack (most recent call last):\n  File "x.py", line 1'
        registro.exc_text = "Traceback com pessoa@exemplo.com"
        linha, dados = _formatar(registro)
        self.assertNotIn("Stack", linha)
        self.assertNotIn("pessoa@exemplo.com", linha)
        self.assertNotIn("exception", dados)


class AccessLogMiddlewareTests(APITestCase):
    """Middleware chamado direto, com uma resposta falsa."""

    def _atender(self, request, status: int = 200) -> logging.LogRecord:
        middleware = AccessLogMiddleware(lambda _request: HttpResponse(status=status))
        with self.assertLogs("api.access", level="INFO") as captura:
            middleware(request)
        self.assertEqual(len(captura.records), 1)
        return captura.records[0]

    def test_access_log_registra_metodo_caminho_status_e_duracao(self):
        registro = self._atender(RequestFactory().post("/api/v1/health/"), status=201)
        self.assertEqual(registro.getMessage(), "Requisição atendida.")
        self.assertEqual(registro.method, "POST")
        self.assertEqual(registro.path, "/api/v1/health/")
        self.assertEqual(registro.status, 201)
        self.assertIsInstance(registro.duration_ms, int)
        self.assertGreaterEqual(registro.duration_ms, 0)

    def test_access_log_caminho_sem_query_string(self):
        request = RequestFactory().get("/api/v1/health/?email=pessoa@exemplo.com")
        registro = self._atender(request)
        self.assertEqual(registro.path, "/api/v1/health/")
        self.assertNotIn("pessoa@exemplo.com", JsonFormatter().format(registro))

    def test_access_log_corta_caminho_em_512_caracteres(self):
        caminho = "/" + "a" * 600
        registro = self._atender(RequestFactory().get(caminho))
        self.assertEqual(registro.path, caminho[:512])
        self.assertEqual(len(registro.path), 512)

    def test_access_log_nivel_conforme_status(self):
        esperados = {200: "INFO", 301: "INFO", 404: "WARNING", 429: "WARNING", 500: "ERROR"}
        for status, nivel in esperados.items():
            with self.subTest(status=status):
                registro = self._atender(RequestFactory().get("/x/"), status=status)
                self.assertEqual(registro.levelname, nivel)

    def test_access_log_nao_registra_usuario_nem_cabecalhos(self):
        request = RequestFactory().get(
            "/x/",
            HTTP_AUTHORIZATION="Bearer token-secreto",
            HTTP_COOKIE="sessionid=cookie-secreto",
            HTTP_USER_AGENT="navegador-da-pessoa",
        )
        request.user = type("Conta", (), {"username": "ana", "pk": 987654321})()
        linha = JsonFormatter().format(self._atender(request))
        dados = json.loads(linha)
        self.assertEqual(
            set(dados),
            {
                "timestamp",
                "level",
                "logger",
                "message",
                "request_id",
                "method",
                "path",
                "status",
                "duration_ms",
            },
        )
        for proibido in (
            "token-secreto",
            "cookie-secreto",
            "navegador-da-pessoa",
            "ana",
            "987654321",
        ):
            self.assertNotIn(proibido, linha)


@override_settings(ROOT_URLCONF="apps.core.tests.urls_falha")
class LogsPontaAPontaTests(APITestCase):
    """Requisições reais pela pilha de middlewares, com o formatter do console."""

    def setUp(self):
        self.client.raise_request_exception = False

    def test_cada_requisicao_gera_exatamente_um_registro_de_acesso(self):
        casos = (
            ("health", "config.urls", lambda: self.client.get("/api/v1/health/"), 200),
            ("404", None, lambda: self.client.get("/api/v1/nao-existe/"), 404),
            ("405", None, lambda: self.client.post("/so-get/"), 405),
            ("500 django", None, lambda: self.client.get("/falha-django/"), 500),
            ("500 drf", None, lambda: self.client.get("/falha-drf/"), 500),
            (
                "host inválido",
                None,
                lambda: self.client.get("/so-get/", HTTP_HOST="invalido.exemplo"),
                400,
            ),
        )
        for nome, urlconf, requisitar, status in casos:
            with self.subTest(caso=nome):
                captura = capturar_logs(self, *LOGGERS_DA_REQUISICAO)
                if urlconf:
                    with override_settings(ROOT_URLCONF=urlconf):
                        response = requisitar()
                else:
                    response = requisitar()
                self.assertEqual(response.status_code, status)
                acessos = captura.do_logger("api.access")
                self.assertEqual(len(acessos), 1)
                self.assertEqual(acessos[0]["status"], status)

    def test_registro_de_acesso_tem_request_id_igual_ao_da_resposta(self):
        captura = capturar_logs(self, "api")
        response = self.client.get("/so-get/")
        acesso = captura.do_logger("api.access")[0]
        self.assertEqual(acesso["request_id"], response["X-Request-ID"])
        self.assertEqual(acesso["method"], "GET")
        self.assertEqual(acesso["path"], "/so-get/")

    @override_settings(ROOT_URLCONF="config.urls")
    def test_registro_de_acesso_omite_query_string(self):
        captura = capturar_logs(self, *LOGGERS_DA_REQUISICAO)
        self.client.get("/api/v1/health/?email=pessoa@exemplo.com")
        self.assertEqual(captura.do_logger("api.access")[0]["path"], "/api/v1/health/")
        self.assertNotIn("pessoa@exemplo.com", captura.texto)
        self.assertNotIn("email=", captura.texto)

    def test_registros_nao_contem_corpo_nem_authorization_nem_cookie(self):
        captura = capturar_logs(self, *LOGGERS_DA_REQUISICAO)
        self.client.post(
            "/falha-django/",
            data={"senha": "corpo-secreto-123"},
            format="json",
            HTTP_AUTHORIZATION="Bearer token-secreto-456",
            HTTP_COOKIE="sessionid=cookie-secreto-789",
        )
        self.assertTrue(captura.linhas)
        for proibido in (
            "corpo-secreto-123",
            "token-secreto-456",
            "cookie-secreto-789",
            "Authorization",
            "Bearer",
        ):
            self.assertNotIn(proibido, captura.texto)

    def test_falha_inesperada_com_dado_pessoal_nao_vaza_no_log(self):
        for url, nome_do_logger in (
            ("/falha-com-dado-pessoal/", "django.request"),
            ("/falha-drf-com-dado-pessoal/", "api.errors"),
        ):
            with self.subTest(url=url):
                captura = capturar_logs(self, *LOGGERS_DA_REQUISICAO)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 500)
                erros = [r for r in captura.do_logger(nome_do_logger) if "exception" in r]
                self.assertEqual(len(erros), 1)
                erro = erros[0]
                self.assertEqual(erro["exception"]["type"], "builtins.ValueError")
                self.assertTrue(erro["exception"]["stack"])
                self.assertEqual(erro["request_id"], response["X-Request-ID"])
                self.assertNotIn("pessoa@exemplo.com", captura.texto)
                self.assertNotIn("contato:", captura.texto)


@override_settings(ROOT_URLCONF="apps.core.tests.urls_protegidas")
class LogsDeAutenticacaoTests(APITestCase):
    """Pedido de token e uso do token não deixam credenciais nos registros (US2-AS2, AS3)."""

    USUARIO = "conta-dos-logs"
    SENHA = "senha-que-nao-pode-vazar-987"

    def setUp(self):
        get_user_model().objects.create_user(username=self.USUARIO, password=self.SENHA)

    def _obter_tokens(self) -> dict:
        response = self.client.post(
            "/api/v1/auth/token/",
            {"username": self.USUARIO, "password": self.SENHA},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_pedido_de_token_nao_registra_senha_usuario_tokens_nem_corpo(self):
        captura = capturar_logs(self, *LOGGERS_DA_REQUISICAO)
        tokens = self._obter_tokens()
        self.client.post(
            "/api/v1/auth/token/",
            {"username": self.USUARIO, "password": "senha-errada-que-nao-pode-vazar"},
            format="json",
        )
        renovado = self.client.post(
            "/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(renovado.status_code, 200)
        self.assertEqual(len(captura.do_logger("api.access")), 3)
        proibidos = (
            self.USUARIO,
            self.SENHA,
            "senha-errada-que-nao-pode-vazar",
            tokens["access"],
            tokens["refresh"],
            renovado.json()["access"],
            '"username"',
            '"password"',
            "refresh",
        )
        for proibido in proibidos:
            self.assertNotIn(proibido, captura.texto.replace("/auth/token/refresh/", ""))

    def test_authorization_nao_aparece_em_nenhum_registro(self):
        access = self._obter_tokens()["access"]
        captura = capturar_logs(self, *LOGGERS_DA_REQUISICAO)
        for autorizacao in (f"Bearer {access}", "Bearer token-invalido-que-nao-pode-vazar"):
            self.client.get("/api/v1/protegida/", HTTP_AUTHORIZATION=autorizacao)
        self.assertEqual(len(captura.do_logger("api.access")), 2)
        self.assertEqual(len(captura.do_logger("api.auth")), 1)
        for proibido in (access, "token-invalido-que-nao-pode-vazar", "Bearer", "Authorization"):
            self.assertNotIn(proibido, captura.texto)
        for parte in access.split("."):
            self.assertNotIn(parte, captura.texto)
