"""POST /api/v1/webhooks/asaas/ (US2; contracts/webhook-asaas.md; research.md R9).

Token fictício de config/settings/test.py; nenhum teste chama a rede.
"""

import json
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.pagamentos.models import Cobranca
from apps.pagamentos.tests.utils import (
    SENHA_DE_TESTE,
    TOKEN_WEBHOOK_TESTE,
    URL_COBRANCAS,
    URL_WEBHOOK,
    ClienteAutenticadoMixin,
    cobranca_no_banco,
    evento,
    url_cobranca,
)

TOKEN_ERRADO = "token-errado-do-webhook-" + "y" * 24
TAXAS_BAIXAS = {"anon": "2/min", "user": "2/min", "auth_token": "2/min"}

User = get_user_model()


class WebhookMixin(EnvelopeAssertionsMixin):
    def postar(
        self, corpo, token: str | None = TOKEN_WEBHOOK_TESTE, url: str = URL_WEBHOOK, **extra
    ):
        if token is not None:
            extra["HTTP_ASAAS_ACCESS_TOKEN"] = token
        return self.client.post(url, corpo, format="json", **extra)

    def assertRecebido(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"recebido": True})

    def assertIntacta(self, cobranca: Cobranca):
        """A cobrança no banco continua exatamente como estava (situação, data e hora)."""
        atual = Cobranca.objects.get(pk=cobranca.pk)
        self.assertEqual(atual.situacao, cobranca.situacao)
        self.assertEqual(atual.data_pagamento, cobranca.data_pagamento)
        self.assertEqual(atual.atualizado_em, cobranca.atualizado_em)

    def assert401(self, response):
        self.assertEnvelope(response, 401, "authentication_failed")
        self.assertEqual(response["WWW-Authenticate"], 'Token realm="webhook"')


def ontem() -> str:
    return (timezone.localdate() - timedelta(days=1)).isoformat()


class EventosDoWebhookTests(WebhookMixin, APITestCase):
    def test_pagamento_recebido_ou_confirmado_marca_paga_com_data(self):
        for tipo, origem in (("PAYMENT_RECEIVED", "pendente"), ("PAYMENT_CONFIRMED", "vencida")):
            with self.subTest(tipo=tipo, origem=origem):
                cobranca = cobranca_no_banco(situacao=origem)
                corpo = evento(tipo, cobranca.asaas_id, clientPaymentDate=None, paymentDate=ontem())
                self.assertRecebido(self.postar(corpo))
                cobranca.refresh_from_db()
                self.assertEqual(cobranca.situacao, "paga")
                self.assertEqual(cobranca.data_pagamento.isoformat(), ontem())

    def test_vencimento_e_estorno_aplicam_a_transicao(self):
        casos = (
            ("PAYMENT_OVERDUE", "pendente", "vencida"),
            ("PAYMENT_REFUNDED", "paga", "estornada"),
        )
        for tipo, origem, destino in casos:
            with self.subTest(tipo=tipo):
                cobranca = cobranca_no_banco(situacao=origem)
                self.assertRecebido(self.postar(evento(tipo, cobranca.asaas_id)))
                cobranca.refresh_from_db()
                self.assertEqual(cobranca.situacao, destino)

    def test_remocao_cancela_pendente_e_vencida(self):
        for origem in ("pendente", "vencida"):
            with self.subTest(origem=origem):
                cobranca = cobranca_no_banco(situacao=origem)
                self.assertRecebido(self.postar(evento("PAYMENT_DELETED", cobranca.asaas_id)))
                cobranca.refresh_from_db()
                self.assertEqual(cobranca.situacao, "cancelada")

    def test_mesmo_evento_cinco_vezes_uma_mudanca(self):
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_RECEIVED", cobranca.asaas_id, paymentDate=ontem())
        with self.assertLogs("api.pagamentos", "INFO") as logs:
            self.assertRecebido(self.postar(corpo))
            depois_da_primeira = Cobranca.objects.get(pk=cobranca.pk)
            for _ in range(4):
                self.assertRecebido(self.postar(corpo))
        self.assertEqual(depois_da_primeira.situacao, "paga")
        self.assertIntacta(depois_da_primeira)
        resultados = [linha.rsplit("resultado=", 1)[1] for linha in logs.output]
        self.assertEqual(resultados, ["aplicado"] + ["ignorado"] * 4)

    def test_fora_de_ordem_200_sem_mudanca(self):
        casos = (
            ("PAYMENT_RECEIVED", "cancelada"),
            ("PAYMENT_RECEIVED", "estornada"),
            ("PAYMENT_OVERDUE", "paga"),
            ("PAYMENT_OVERDUE", "vencida"),
            ("PAYMENT_DELETED", "paga"),
            ("PAYMENT_REFUNDED", "pendente"),
        )
        for tipo, situacao in casos:
            with self.subTest(tipo=tipo, situacao=situacao):
                cobranca = cobranca_no_banco(situacao=situacao)
                self.assertRecebido(self.postar(evento(tipo, cobranca.asaas_id)))
                self.assertIntacta(cobranca)

    def test_cobranca_desconhecida_ou_tipo_nao_tratado_200_sem_mudanca(self):
        cobranca = cobranca_no_banco()
        with self.subTest(caso="cobrança desconhecida"):
            corpo = evento("PAYMENT_RECEIVED", "pay_inexistente", referencia="ref-inexistente")
            with self.assertLogs("api.pagamentos", "INFO") as logs:
                self.assertRecebido(self.postar(corpo))
            self.assertIn("cobranca=desconhecida", logs.output[0])
            self.assertIntacta(cobranca)
        with self.subTest(caso="tipo não tratado"):
            corpo = evento("PAYMENT_CREATED", cobranca.asaas_id)
            with self.assertLogs("api.pagamentos", "INFO") as logs:
                self.assertRecebido(self.postar(corpo))
            self.assertEqual(len(logs.output), 1)
            self.assertIn("tipo=PAYMENT_CREATED", logs.output[0])
            self.assertIn("resultado=ignorado", logs.output[0])
            self.assertNotIn(str(cobranca.pk), logs.output[0])
            self.assertIntacta(cobranca)

    def test_vencida_paga_com_outra_cobranca_ativa_200_sem_mudanca(self):
        # E-030: antes, a restrição de uma cobrança ativa por consulta virava 500.
        vencida = cobranca_no_banco(situacao="vencida")
        ativa = cobranca_no_banco(vencida.consulta)
        with self.assertLogs("api.pagamentos", "WARNING"):
            self.assertRecebido(self.postar(evento("PAYMENT_RECEIVED", vencida.asaas_id)))
        self.assertIntacta(vencida)
        self.assertIntacta(ativa)

    def test_campos_desconhecidos_sao_ignorados(self):
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_RECEIVED", cobranca.asaas_id, campoNovoDaAsaas={"x": 1})
        corpo["outroCampoNovo"] = "qualquer coisa"
        self.assertRecebido(self.postar(corpo))
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "paga")


class WebhookDepoisDasRotasDasSpecsAnterioresTests(
    ClienteAutenticadoMixin, WebhookMixin, APITestCase
):
    """Casos de borda da spec: a consulta e a pessoa profissional mudam pelas rotas da 003 e da 004
    e a cobrança continua sendo atualizada pelo webhook."""

    def test_webhook_registra_paga_na_cobranca_de_consulta_cancelada(self):
        cobranca = cobranca_no_banco()
        cancelada = self.client.delete(reverse("consulta-detail", args=[cobranca.consulta_id]))
        self.assertEqual(cancelada.status_code, 204)

        self.assertRecebido(self.postar(evento("PAYMENT_RECEIVED", cobranca.asaas_id)))

        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "paga")
        self.assertEqual(cobranca.consulta.situacao, "cancelada")

    def test_cobranca_de_profissional_excluido_continua_visivel_e_atualizada(self):
        cobranca = cobranca_no_banco()
        profissional_id = cobranca.consulta.profissional_id
        self.client.delete(reverse("consulta-detail", args=[cobranca.consulta_id]))
        excluido = self.client.delete(reverse("profissional-detail", args=[profissional_id]))
        self.assertEqual(excluido.status_code, 204)

        busca = self.client.get(url_cobranca(cobranca.pk))
        self.assertEqual(busca.status_code, 200)
        self.assertEqual(busca.json()["situacao"], "pendente")
        lista = self.client.get(URL_COBRANCAS)
        self.assertIn(str(cobranca.pk), [item["id"] for item in lista.json()["results"]])

        self.assertRecebido(self.postar(evento("PAYMENT_RECEIVED", cobranca.asaas_id)))
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "paga")
        self.assertFalse(cobranca.consulta.profissional.ativo)


class CorpoDoWebhookTests(WebhookMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.cobranca = cobranca_no_banco()

    def test_corpo_sem_campos_minimos_400(self):
        sem_identificador = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id)
        sem_identificador["payment"].update(id=None, externalReference="")
        sem_evento = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id)
        del sem_evento["event"]
        sem_pagamento = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id)
        del sem_pagamento["payment"]
        casos = {
            "corpo vazio": ({}, {"event", "payment"}),
            "sem event": (sem_evento, {"event"}),
            "sem payment": (sem_pagamento, {"payment"}),
            "sem payment.id nem externalReference": (sem_identificador, {"payment"}),
            "corpo que é uma lista": ([sem_identificador], {"non_field_errors"}),
        }
        for nome, (corpo, campos) in casos.items():
            with self.subTest(caso=nome):
                erro = self.assertEnvelope(self.postar(corpo), 400, "validation_error")
                self.assertEqual(set(erro["details"]), campos)
        detalhes = self.postar(sem_identificador).json()["error"]["details"]
        self.assertEqual(
            detalhes,
            {"payment": {"non_field_errors": ["Informe payment.id ou payment.externalReference."]}},
        )
        self.assertIntacta(self.cobranca)

    def test_corpo_que_nao_e_json_400_parse_error(self):
        response = self.client.post(
            URL_WEBHOOK,
            '{"event": "PAYMENT_RECEIVED",',
            content_type="application/json",
            HTTP_ASAAS_ACCESS_TOKEN=TOKEN_WEBHOOK_TESTE,
        )
        self.assertEnvelope(response, 400, "parse_error")
        self.assertIntacta(self.cobranca)

    def test_data_fora_do_formato_400(self):
        for campo in ("clientPaymentDate", "paymentDate", "confirmedDate"):
            for valor in ("14/12/2026", "2026-12-14T10:00:00", "2026-13-01"):
                with self.subTest(campo=campo, valor=valor):
                    corpo = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id, **{campo: valor})
                    erro = self.assertEnvelope(self.postar(corpo), 400, "validation_error")
                    self.assertEqual(set(erro["details"]["payment"]), {campo})
        self.assertIntacta(self.cobranca)

    def test_texto_com_html_ou_controle_400(self):
        casos = {
            "event com HTML": ({"event": "<b>PAYMENT_RECEIVED</b>"}, "event"),
            "event com controle": ({"event": "PAYMENT_RECEIVED\x07"}, "event"),
            "id do evento com HTML": ({"id": "<script>evt</script>"}, "id"),
            "event acima de 100": ({"event": "P" * 101}, "event"),
        }
        for nome, (troca, campo) in casos.items():
            with self.subTest(caso=nome):
                corpo = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id)
                corpo.update(troca)
                erro = self.assertEnvelope(self.postar(corpo), 400, "validation_error")
                self.assertEqual(set(erro["details"]), {campo})
        with self.subTest(caso="payment.id com controle"):
            corpo = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id + "\x00")
            erro = self.assertEnvelope(self.postar(corpo), 400, "validation_error")
            self.assertEqual(set(erro["details"]["payment"]), {"id"})
        self.assertIntacta(self.cobranca)

    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=1024)
    def test_corpo_acima_do_limite_400_bad_request_sem_processar(self):
        corpo = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id, description="x" * 2048)
        self.assertGreater(len(json.dumps(corpo)), 2048)
        with mock.patch("apps.pagamentos.views.aplicar_evento") as aplicar:
            self.assertEnvelope(self.postar(corpo), 400, "bad_request")
        aplicar.assert_not_called()
        self.assertIntacta(self.cobranca)

    def test_get_405(self):
        response = self.client.get(URL_WEBHOOK, HTTP_ASAAS_ACCESS_TOKEN=TOKEN_WEBHOOK_TESTE)
        self.assertEnvelope(response, 405, "method_not_allowed")

    def test_content_type_nao_json_415(self):
        response = self.client.post(
            URL_WEBHOOK,
            "event=PAYMENT_RECEIVED",
            content_type="application/x-www-form-urlencoded",
            HTTP_ASAAS_ACCESS_TOKEN=TOKEN_WEBHOOK_TESTE,
        )
        self.assertEnvelope(response, 415, "unsupported_media_type")
        self.assertIntacta(self.cobranca)


class TokenDoWebhookTests(WebhookMixin, APITestCase):
    """Os 5 casos de SC-003: 401 `authentication_failed` no envelope e a cobrança intacta."""

    def setUp(self):
        super().setUp()
        self.cobranca = cobranca_no_banco()
        self.corpo = evento("PAYMENT_RECEIVED", self.cobranca.asaas_id)

    def test_sem_cabecalho_401(self):
        self.assert401(self.postar(self.corpo, token=None))
        self.assertIntacta(self.cobranca)

    def test_token_errado_401(self):
        for token in (TOKEN_ERRADO, "", TOKEN_WEBHOOK_TESTE[:-1], TOKEN_WEBHOOK_TESTE.upper()):
            with self.subTest(tamanho=len(token)):
                self.assert401(self.postar(self.corpo, token=token))
        self.assertIntacta(self.cobranca)

    def test_token_no_corpo_ou_na_query_string_401(self):
        no_corpo = {**self.corpo, "asaas-access-token": TOKEN_WEBHOOK_TESTE}
        with self.subTest(onde="corpo"):
            self.assert401(self.postar(no_corpo, token=None))
        with self.subTest(onde="query string"):
            url = f"{URL_WEBHOOK}?asaas-access-token={TOKEN_WEBHOOK_TESTE}"
            self.assert401(self.postar(self.corpo, token=None, url=url))
        with self.subTest(onde="Authorization"):
            self.assert401(
                self.postar(self.corpo, token=None, HTTP_AUTHORIZATION=TOKEN_WEBHOOK_TESTE)
            )
        self.assertIntacta(self.cobranca)

    def test_so_jwt_valido_401(self):
        conta = User.objects.create_user(username="equipe-pagamentos", password=SENHA_DE_TESTE)
        access = str(RefreshToken.for_user(conta).access_token)
        self.assert401(self.postar(self.corpo, token=None, HTTP_AUTHORIZATION=f"Bearer {access}"))
        self.assertIntacta(self.cobranca)

    @override_settings(ASAAS_WEBHOOK_TOKEN="")
    def test_sem_token_configurado_401(self):
        for token in (TOKEN_WEBHOOK_TESTE, "", None):
            with self.subTest(enviado=token is not None):
                self.assert401(self.postar(self.corpo, token=token))
        self.assertIntacta(self.cobranca)

    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=1024)
    def test_corpo_grande_sem_token_401(self):
        corpo = {**self.corpo, "descricao": "x" * 2048}
        self.assert401(self.postar(corpo, token=None))
        self.assertIntacta(self.cobranca)

    def test_log_sem_token_corpo_nem_link(self):
        corpo = evento(
            "PAYMENT_RECEIVED",
            self.cobranca.asaas_id,
            description="texto-do-corpo-que-nao-vai-para-o-log",
            invoiceUrl=self.cobranca.link_pagamento,
        )
        with self.assertLogs("api", "DEBUG") as logs:
            self.assert401(self.postar(corpo, token=TOKEN_ERRADO))
            self.assertRecebido(self.postar(corpo))
        texto = "\n".join(logs.output)
        self.assertIn("resultado=aplicado", texto)
        for proibido in (
            TOKEN_WEBHOOK_TESTE,
            TOKEN_ERRADO,
            self.cobranca.link_pagamento,
            "texto-do-corpo-que-nao-vai-para-o-log",
        ):
            with self.subTest(proibido=proibido[:12]):
                self.assertNotIn(proibido, texto)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "testes-webhook",
        }
    }
)
class LimiteDoWebhookTests(WebhookMixin, APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        taxas = mock.patch.object(SimpleRateThrottle, "THROTTLE_RATES", TAXAS_BAIXAS)
        taxas.start()
        self.addCleanup(taxas.stop)

    def test_nao_conta_no_limite_anonimo(self):
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_RECEIVED", cobranca.asaas_id)
        for _ in range(5):
            self.assertRecebido(self.postar(corpo))
