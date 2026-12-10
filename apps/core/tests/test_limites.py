"""Limites de requisição com 429 no envelope (FR-008 a FR-011, SC-005).

Armadilhas (ADR 0013): as taxas do DRF são lidas na importação, por isso são trocadas com
mock.patch.object e nunca com override_settings; e só esta classe liga o LocMemCache, porque
config/settings/test.py usa DummyCache para a contagem não se acumular entre os testes.
"""

from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.tests.utils import EnvelopeAssertionsMixin

URL_OBTER = "/api/v1/auth/token/"
URL_RENOVAR = "/api/v1/auth/token/refresh/"
URL_PROTEGIDA = "/api/v1/protegida/"
URL_HEALTH = "/api/v1/health/"
SENHA = "senha-de-teste-1234"
TAXAS_DE_TESTE = {"anon": "3/min", "user": "3/min", "auth_token": "2/min"}

User = get_user_model()


@override_settings(
    ROOT_URLCONF="apps.core.tests.urls_protegidas",
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "testes-limites",
        }
    },
)
class LimitesTests(EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        taxas = mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", TAXAS_DE_TESTE)
        taxas.start()
        self.addCleanup(taxas.stop)
        self.conta = User.objects.create_user(username="equipe-lacrei", password=SENHA)

    def pedir_token(self, senha: str = SENHA, **cabecalhos):
        return self.client.post(
            URL_OBTER,
            {"username": "equipe-lacrei", "password": senha},
            format="json",
            **cabecalhos,
        )

    def chamar_protegida(self, conta):
        access = str(RefreshToken.for_user(conta).access_token)
        return self.client.get(URL_PROTEGIDA, HTTP_AUTHORIZATION=f"Bearer {access}")

    def assertLimitado(self, response):
        self.assertEnvelope(response, 429, "throttled")
        self.assertGreater(int(response["Retry-After"]), 0)

    def test_pedido_de_token_acima_do_limite_retorna_429_throttled_com_retry_after(self):
        for _ in range(2):
            self.pedir_token()
        response = self.pedir_token()
        self.assertLimitado(response)
        self.assertEqual(response["Retry-After"], str(int(response["Retry-After"])))

    def test_limite_do_token_vale_mesmo_com_credenciais_corretas(self):
        for _ in range(2):
            self.assertEqual(self.pedir_token().status_code, 200)
        self.assertLimitado(self.pedir_token())

    def test_credenciais_erradas_contam_no_limite_do_token(self):
        for _ in range(2):
            self.assertEqual(self.pedir_token(senha="senha-errada").status_code, 401)
        self.assertLimitado(self.pedir_token())

    def test_renovacao_usa_limite_anonimo(self):
        for _ in range(3):
            self.assertEqual(self.client.post(URL_RENOVAR, {}, format="json").status_code, 400)
        self.assertLimitado(self.client.post(URL_RENOVAR, {}, format="json"))

    def test_pessoa_autenticada_acima_do_limite_recebe_429(self):
        for _ in range(3):
            self.assertEqual(self.chamar_protegida(self.conta).status_code, 200)
        self.assertLimitado(self.chamar_protegida(self.conta))

    def test_limite_autenticado_e_por_conta_e_nao_por_ip(self):
        outra_conta = User.objects.create_user(username="outra-conta", password=SENHA)
        for _ in range(3):
            self.chamar_protegida(self.conta)
        self.assertLimitado(self.chamar_protegida(self.conta))
        self.assertEqual(self.chamar_protegida(outra_conta).status_code, 200)

    def test_limite_libera_depois_da_janela(self):
        relogio = [1_000_000.0]
        tempo = mock.patch.object(
            SimpleRateThrottle, "timer", mock.Mock(side_effect=lambda: relogio[0])
        )
        tempo.start()
        self.addCleanup(tempo.stop)
        for _ in range(2):
            self.pedir_token()
        self.assertLimitado(self.pedir_token())
        relogio[0] += 61
        self.assertEqual(self.pedir_token().status_code, 200)

    def test_health_nunca_e_limitado(self):
        for _ in range(50):
            self.assertEqual(self.client.get(URL_HEALTH).status_code, 200)

    def test_rota_protegida_sem_credencial_responde_401_e_nao_conta_no_limite(self):
        for _ in range(5):
            self.assertEnvelope(self.client.get(URL_PROTEGIDA), 401, "not_authenticated")
        # O limite anônimo (3/min) continua inteiro para a renovação, do mesmo IP.
        for _ in range(3):
            self.assertEqual(self.client.post(URL_RENOVAR, {}, format="json").status_code, 400)

    def test_trocar_x_forwarded_for_nao_burla_o_limite(self):
        for numero in range(2):
            self.pedir_token(HTTP_X_FORWARDED_FOR=f"198.51.100.{numero}")
        self.assertLimitado(self.pedir_token(HTTP_X_FORWARDED_FOR="198.51.100.99"))

    def test_com_um_proxy_usa_o_ultimo_endereco_do_x_forwarded_for(self):
        with self.settings(REST_FRAMEWORK={**settings.REST_FRAMEWORK, "NUM_PROXIES": 1}):
            for numero in range(2):
                self.pedir_token(HTTP_X_FORWARDED_FOR=f"198.51.100.{numero}, 203.0.113.5")
            # Trocar o começo do cabeçalho não muda a identidade: vale o endereço do proxy.
            self.assertLimitado(self.pedir_token(HTTP_X_FORWARDED_FOR="192.0.2.1, 203.0.113.5"))
            outro_ip = self.pedir_token(HTTP_X_FORWARDED_FOR="198.51.100.0, 203.0.113.6")
            self.assertEqual(outro_ip.status_code, 200)
