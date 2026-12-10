"""Rotas de documentação da API: schema OpenAPI e Swagger UI (spec 005, FR-020, FR-029).

Públicas pela exceção "documentação da API" da P3; só a resposta 200 da página é HTML, e
qualquer erro sai no envelope JSON (contracts/openapi.md da spec 005).
"""

from unittest import mock

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

from apps.core.tests.utils import EnvelopeAssertionsMixin

URL_SCHEMA = "/api/v1/schema/"
URL_DOCS = "/api/v1/docs/"
ROTAS = (URL_SCHEMA, URL_DOCS)
SCRIPT = "<script>alert(1)</script>"


class DocumentacaoTests(EnvelopeAssertionsMixin, APITestCase):
    def test_schema_responde_200_em_openapi_json_sem_token(self):
        response = self.client.get(URL_SCHEMA)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/vnd.oai.openapi+json"))
        corpo = response.json()
        self.assertTrue(corpo["openapi"].startswith("3.0"))
        self.assertIn("/api/v1/health/", corpo["paths"])

    def test_documentacao_responde_200_em_html_sem_token(self):
        response = self.client.get(URL_DOCS)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/html"))
        html = response.content.decode("utf-8")
        self.assertIn("swagger-ui-dist@5.33.1", html)
        self.assertIn(URL_SCHEMA, html)

    def test_token_invalido_no_cabecalho_e_ignorado_nas_rotas_de_documentacao(self):
        for rota in ROTAS:
            with self.subTest(rota=rota):
                response = self.client.get(rota, HTTP_AUTHORIZATION="Bearer invalido")
                self.assertEqual(response.status_code, 200)

    def test_outros_metodos_retornam_405_no_envelope_json(self):
        for rota in ROTAS:
            for metodo in ("post", "put", "patch", "delete"):
                with self.subTest(rota=rota, metodo=metodo):
                    response = getattr(self.client, metodo)(rota)
                    self.assertEnvelope(response, 405, "method_not_allowed")

    def test_rotas_de_documentacao_sem_barra_final_retornam_404_no_envelope(self):
        for rota in ROTAS:
            with self.subTest(rota=rota):
                self.assertEnvelope(self.client.get(rota.rstrip("/")), 404, "not_found")

    def test_documentacao_nao_guarda_o_token_no_navegador(self):
        html = self.client.get(URL_DOCS).content.decode("utf-8")
        self.assertIn('"persistAuthorization": false', html)
        self.assertNotIn('"persistAuthorization": true', html)

    def test_documentacao_nao_libera_origem_no_cors(self):
        for rota in ROTAS:
            with self.subTest(rota=rota):
                response = self.client.get(rota, HTTP_ORIGIN="https://outra.exemplo.org")
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("Access-Control-Allow-Origin", response)

    def test_rotas_de_dados_continuam_exigindo_token(self):
        for rota in ("/api/v1/profissionais/", "/api/v1/consultas/"):
            with self.subTest(rota=rota):
                self.assertEnvelope(self.client.get(rota), 401, "not_authenticated")

    def test_parametros_lang_e_version_nao_sao_refletidos_sem_escape(self):
        for rota in ROTAS:
            for parametro in ("lang", "version"):
                for valor in (SCRIPT, "v1\r\nX-Injetado: 1"):
                    with self.subTest(rota=rota, parametro=parametro, valor=valor):
                        response = self.client.get(rota, {parametro: valor})
                        self.assertEqual(response.status_code, 200)
                        self.assertNotIn("X-Injetado", response)
                        self.assertNotIn(SCRIPT, response.content.decode("utf-8"))
                        for cabecalho, conteudo in response.items():
                            self.assertNotIn("<script>", conteudo, cabecalho)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "testes-limites-documentacao",
        }
    },
)
class LimiteDaDocumentacaoTests(EnvelopeAssertionsMixin, APITestCase):
    """Armadilha 3 do tasks.md: taxas trocadas por mock.patch.object e cache em memória só aqui."""

    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        taxas = mock.patch.object(
            SimpleRateThrottle, "THROTTLE_RATES", {"anon": "2/min", "user": "2/min"}
        )
        taxas.start()
        self.addCleanup(taxas.stop)

    def test_limite_anonimo_nas_rotas_de_documentacao_responde_429_no_envelope_json(self):
        for rota in ROTAS:
            with self.subTest(rota=rota):
                cache.clear()
                for _ in range(2):
                    self.assertEqual(self.client.get(rota).status_code, 200)
                response = self.client.get(rota)
                self.assertEnvelope(response, 429, "throttled")
                self.assertGreater(int(response["Retry-After"]), 0)
