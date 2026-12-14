"""TokenWebhookAsaas: só o cabeçalho `asaas-access-token`, em tempo constante (FR-013, R9)."""

import hmac
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase, override_settings
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from apps.pagamentos.autenticacao import TokenWebhookAsaas
from apps.pagamentos.tests.utils import TOKEN_WEBHOOK_TESTE, URL_WEBHOOK

TOKEN_ERRADO = "token-errado-do-webhook-" + "y" * 24


def pedido(token: str | None = None, **extra) -> Request:
    cabecalhos = {} if token is None else {"HTTP_ASAAS_ACCESS_TOKEN": token}
    cabecalhos.update(extra)
    return Request(
        APIRequestFactory().post(URL_WEBHOOK, {"event": "PAYMENT_RECEIVED"}, **cabecalhos)
    )


class TokenWebhookAsaasTests(SimpleTestCase):
    def setUp(self):
        self.autenticacao = TokenWebhookAsaas()

    def test_token_correto_autentica(self):
        usuario, credencial = self.autenticacao.authenticate(pedido(TOKEN_WEBHOOK_TESTE))
        self.assertIsInstance(usuario, AnonymousUser)
        self.assertIsNone(credencial)

    def test_sem_cabecalho_token_errado_ou_sem_token_configurado_falham(self):
        casos = {
            "sem cabeçalho": (pedido(), TOKEN_WEBHOOK_TESTE),
            "cabeçalho vazio": (pedido(""), TOKEN_WEBHOOK_TESTE),
            "token errado": (pedido(TOKEN_ERRADO), TOKEN_WEBHOOK_TESTE),
            "token com um caractere a mais": (
                pedido(TOKEN_WEBHOOK_TESTE + "x"),
                TOKEN_WEBHOOK_TESTE,
            ),
            "sem token configurado": (pedido(TOKEN_WEBHOOK_TESTE), ""),
            "sem token configurado nem cabeçalho": (pedido(), ""),
        }
        for nome, (requisicao, configurado) in casos.items():
            with self.subTest(caso=nome), override_settings(ASAAS_WEBHOOK_TOKEN=configurado):
                with self.assertRaises(AuthenticationFailed) as contexto:
                    self.autenticacao.authenticate(requisicao)
                self.assertEqual(contexto.exception.get_codes(), "authentication_failed")

    def test_usa_comparacao_em_tempo_constante(self):
        with mock.patch(
            "apps.pagamentos.autenticacao.hmac.compare_digest", wraps=hmac.compare_digest
        ) as comparar:
            self.autenticacao.authenticate(pedido(TOKEN_WEBHOOK_TESTE))
        comparar.assert_called_once_with(
            TOKEN_WEBHOOK_TESTE.encode("utf-8"), TOKEN_WEBHOOK_TESTE.encode("utf-8")
        )

    def test_nao_le_authorization_corpo_nem_query_string(self):
        casos = {
            "Authorization": pedido(HTTP_AUTHORIZATION=TOKEN_WEBHOOK_TESTE),
            "Authorization com Bearer": pedido(HTTP_AUTHORIZATION=f"Bearer {TOKEN_WEBHOOK_TESTE}"),
            "corpo": Request(
                APIRequestFactory().post(
                    URL_WEBHOOK, {"asaas-access-token": TOKEN_WEBHOOK_TESTE}, format="json"
                )
            ),
            "query string": Request(
                APIRequestFactory().post(
                    f"{URL_WEBHOOK}?asaas-access-token={TOKEN_WEBHOOK_TESTE}", {}, format="json"
                )
            ),
        }
        for nome, requisicao in casos.items():
            with self.subTest(onde=nome), self.assertRaises(AuthenticationFailed):
                self.autenticacao.authenticate(requisicao)

    def test_authenticate_header_definido(self):
        # Sem ele o DRF troca o 401 por 403 (armadilha 1); texto fixo, sem nada do pedido.
        desafio = self.autenticacao.authenticate_header(pedido(TOKEN_ERRADO))
        self.assertEqual(desafio, 'Token realm="webhook"')
