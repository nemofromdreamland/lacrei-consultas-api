"""Origens de navegador autorizadas (FR-012 a FR-015, SC-007)."""

from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.core.tests.utils import capturar_logs, importar_settings

ORIGEM_LISTADA = "http://localhost:3000"
ORIGEM_NAO_LISTADA = "https://site-desconhecido.exemplo"
URL_HEALTH = "/api/v1/health/"
URL_PROTEGIDA = "/api/v1/protegida/"


def cabecalhos_cors(response) -> dict[str, str]:
    return {
        nome.lower(): valor
        for nome, valor in response.headers.items()
        if nome.lower().startswith("access-control-")
    }


@override_settings(
    ROOT_URLCONF="apps.core.tests.urls_protegidas",
    CORS_ALLOWED_ORIGINS=[ORIGEM_LISTADA],
)
class CorsTests(APITestCase):
    def preflight(self, origem: str, url: str = URL_PROTEGIDA):
        return self.client.options(
            url,
            HTTP_ORIGIN=origem,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization, content-type, x-request-id",
        )

    def test_origem_listada_recebe_allow_origin_e_expose_request_id(self):
        response = self.client.get(URL_HEALTH, HTTP_ORIGIN=ORIGEM_LISTADA)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], ORIGEM_LISTADA)
        self.assertEqual(response["Access-Control-Expose-Headers"], "X-Request-ID")
        self.assertIn("origin", response["Vary"].lower())

    def test_origem_nao_listada_nao_recebe_cabecalhos_cors_e_status_nao_muda(self):
        for url, status in ((URL_HEALTH, 200), (URL_PROTEGIDA, 401)):
            with self.subTest(url=url):
                sem_origem = self.client.get(url)
                response = self.client.get(url, HTTP_ORIGIN=ORIGEM_NAO_LISTADA)
                self.assertEqual(sem_origem.status_code, status)
                self.assertEqual(response.status_code, status)
                self.assertEqual(cabecalhos_cors(response), {})

    def test_preflight_de_origem_listada_em_rota_protegida_sem_credencial_responde_200(self):
        response = self.preflight(ORIGEM_LISTADA)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], ORIGEM_LISTADA)
        self.assertIn("POST", response["Access-Control-Allow-Methods"])
        permitidos = {
            nome.strip() for nome in response["Access-Control-Allow-Headers"].lower().split(",")
        }
        self.assertTrue({"authorization", "content-type", "x-request-id"} <= permitidos)
        self.assertGreater(int(response["Access-Control-Max-Age"]), 0)

    def test_preflight_de_origem_nao_listada_nao_autoriza(self):
        response = self.preflight(ORIGEM_NAO_LISTADA)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Access-Control-Allow-Origin", response)

    def test_preflight_responde_sem_corpo(self):
        for origem in (ORIGEM_LISTADA, ORIGEM_NAO_LISTADA):
            with self.subTest(origem=origem):
                self.assertEqual(self.preflight(origem).content, b"")

    def test_nunca_envia_allow_origin_asterisco_nem_allow_credentials(self):
        respostas = (
            self.client.get(URL_HEALTH, HTTP_ORIGIN=ORIGEM_LISTADA),
            self.client.get(URL_PROTEGIDA, HTTP_ORIGIN=ORIGEM_LISTADA),
            self.preflight(ORIGEM_LISTADA),
            self.preflight(ORIGEM_NAO_LISTADA),
        )
        for response in respostas:
            with self.subTest(metodo=response.request["REQUEST_METHOD"]):
                self.assertNotEqual(response.headers.get("Access-Control-Allow-Origin"), "*")
                self.assertNotIn("Access-Control-Allow-Credentials", response)

    @override_settings(CORS_ALLOWED_ORIGINS=[])
    def test_lista_vazia_nao_autoriza_nenhuma_origem(self):
        for response in (
            self.client.get(URL_HEALTH, HTTP_ORIGIN=ORIGEM_LISTADA),
            self.preflight(ORIGEM_LISTADA),
        ):
            with self.subTest(metodo=response.request["REQUEST_METHOD"]):
                self.assertNotIn("Access-Control-Allow-Origin", response)

    def test_preflight_gera_registro_de_acesso(self):
        captura = capturar_logs(self, "api.access")
        response = self.preflight(ORIGEM_LISTADA)
        registros = captura.do_logger("api.access")
        self.assertEqual(len(registros), 1)
        self.assertEqual(registros[0]["method"], "OPTIONS")
        self.assertEqual(registros[0]["path"], URL_PROTEGIDA)
        self.assertEqual(registros[0]["status"], 200)
        self.assertEqual(registros[0]["request_id"], response["X-Request-ID"])

    def test_settings_com_asterisco_impedem_inicializacao(self):
        for valor in ("*", f"{ORIGEM_LISTADA},*"):
            with self.subTest(valor=valor), self.assertRaises(ImproperlyConfigured) as ctx:
                importar_settings(self, "config.settings.base", {"CORS_ALLOWED_ORIGINS": valor})
            self.assertEqual(
                str(ctx.exception), "CORS_ALLOWED_ORIGINS não aceita '*'. Liste as origens."
            )
