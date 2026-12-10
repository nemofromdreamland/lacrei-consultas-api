"""Produção endurecida e desenvolvimento por HTTP (FR-024, FR-026, FR-027)."""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from apps.core.tests.utils import EnvelopeAssertionsMixin, capturar_logs, importar_settings

PRODUCAO_COMPLETA = {
    "DJANGO_SECRET_KEY": "chave-de-teste",
    "DJANGO_ALLOWED_HOSTS": "api.exemplo",
    "APP_ENV": "production",
    "POSTGRES_DB": "banco",
    "POSTGRES_USER": "usuario",
    "POSTGRES_PASSWORD": "senha-secreta-de-teste",
    "POSTGRES_HOST": "host-do-banco",
}
OPCOES_DE_HTTPS = (
    "SECURE_SSL_REDIRECT",
    "SECURE_REDIRECT_EXEMPT",
    "SECURE_PROXY_SSL_HEADER",
    "SECURE_HSTS_SECONDS",
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    "SECURE_HSTS_PRELOAD",
)
UM_ANO = 31536000
HSTS_ESPERADO = f"max-age={UM_ANO}; includeSubDomains; preload"
URL_HEALTH = "/api/v1/health/"
URL_OBTER = "/api/v1/auth/token/"


def importar_producao(testcase, **extras: str):
    return importar_settings(
        testcase, "config.settings.production", {**PRODUCAO_COMPLETA, **extras}
    )


class SettingsDeProducaoTests(APITestCase):
    def test_producao_define_redirect_hsts_proxy_e_cookies_seguros(self):
        producao = importar_producao(self)
        self.assertIs(producao.SECURE_SSL_REDIRECT, True)
        self.assertEqual(producao.SECURE_REDIRECT_EXEMPT, [r"^api/v1/health/$"])
        self.assertEqual(producao.SECURE_PROXY_SSL_HEADER, ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertIs(producao.SECURE_HSTS_INCLUDE_SUBDOMAINS, True)
        self.assertIs(producao.SECURE_HSTS_PRELOAD, True)
        self.assertIs(producao.SESSION_COOKIE_SECURE, True)
        self.assertIs(producao.CSRF_COOKIE_SECURE, True)
        self.assertFalse(hasattr(producao, "SILENCED_SYSTEM_CHECKS"))

    def test_producao_hsts_padrao_de_um_ano(self):
        self.assertEqual(importar_producao(self).SECURE_HSTS_SECONDS, UM_ANO)

    def test_producao_hsts_pela_variavel(self):
        producao = importar_producao(self, DJANGO_SECURE_HSTS_SECONDS="3600")
        self.assertEqual(producao.SECURE_HSTS_SECONDS, 3600)

    def test_producao_recusa_hsts_zero_ou_invalido(self):
        for valor in ("0", "abc"):
            with self.subTest(valor=valor), self.assertRaises(ImproperlyConfigured) as ctx:
                importar_producao(self, DJANGO_SECURE_HSTS_SECONDS=valor)
            self.assertIn("DJANGO_SECURE_HSTS_SECONDS", str(ctx.exception))
            self.assertNotIn(f"'{valor}'", str(ctx.exception))


class RedirecionamentoHttpsTests(APITestCase):
    """Liga, nas settings de teste, as opções de HTTPS lidas do próprio production.py."""

    def setUp(self):
        super().setUp()
        producao = importar_producao(self)
        opcoes = self.settings(**{nome: getattr(producao, nome) for nome in OPCOES_DE_HTTPS})
        opcoes.enable()
        self.addCleanup(opcoes.disable)

    def test_http_redireciona_301_para_https_no_mesmo_caminho(self):
        response = self.client.get(f"{URL_OBTER}?pagina=2")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], f"https://testserver{URL_OBTER}?pagina=2")
        self.assertEqual(response.content, b"")

    def test_health_por_http_nao_redireciona(self):
        response = self.client.get(URL_HEALTH)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Strict-Transport-Security", response)

    def test_https_via_proxy_nao_redireciona_e_envia_hsts(self):
        for url, status in ((URL_HEALTH, 200), (URL_OBTER, 405)):
            with self.subTest(url=url):
                response = self.client.get(url, HTTP_X_FORWARDED_PROTO="https")
                self.assertEqual(response.status_code, status)
                self.assertEqual(response["Strict-Transport-Security"], HSTS_ESPERADO)

    def test_redirecionamento_gera_registro_de_acesso(self):
        captura = capturar_logs(self, "api.access")
        response = self.client.get(URL_OBTER)
        registros = captura.do_logger("api.access")
        self.assertEqual(len(registros), 1)
        self.assertEqual(registros[0]["status"], 301)
        self.assertEqual(registros[0]["path"], URL_OBTER)
        self.assertEqual(registros[0]["request_id"], response["X-Request-ID"])


class DesenvolvimentoETodosOsAmbientesTests(EnvelopeAssertionsMixin, APITestCase):
    def test_desenvolvimento_atende_http_sem_redirecionar_nem_hsts(self):
        self.assertFalse(settings.SECURE_SSL_REDIRECT)
        self.assertEqual(settings.SECURE_HSTS_SECONDS, 0)
        response = self.client.get(URL_HEALTH)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Strict-Transport-Security", response)

    def test_respostas_trazem_x_frame_options_deny(self):
        for url in (URL_HEALTH, "/api/v1/nao-existe/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url)["X-Frame-Options"], "DENY")

    @override_settings(ROOT_URLCONF="apps.core.tests.urls_falha")
    def test_falha_de_csrf_ponta_a_ponta_responde_no_envelope(self):
        cliente = APIClient(enforce_csrf_checks=True)
        response = cliente.post("/falha-django/", {"campo": "valor"}, format="json")
        self.assertEnvelope(response, 403, "permission_denied")
        self.assertIsNone(response.json()["error"]["details"])
