"""DELETE /api/v1/cobrancas/<id>/ (US3; contracts/cobrancas.md "Cancelamento"; research.md R6).

A porta é o GatewayMock fixo dos testes; falhas da Asaas com `mock.patch.object`, sem rede.
"""

import uuid
from unittest import mock

from rest_framework.test import APITestCase

from apps.consultas.models import Consulta
from apps.consultas.tests.utils import amanha_as, consulta_no_banco, url_detalhe
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.pagamentos.gateway.mock import GatewayMock
from apps.pagamentos.gateway.porta import (
    CobrancaRemotaInexistente,
    GatewayIndisponivel,
    GatewayRecusou,
    GatewayTempoEsgotado,
)
from apps.pagamentos.models import Cobranca
from apps.pagamentos.services import MENSAGEM_CANCELAR_PAGA, MENSAGEM_JA_CANCELADA
from apps.pagamentos.tests.utils import (
    TOKEN_WEBHOOK_TESTE,
    URL_COBRANCAS,
    URL_WEBHOOK,
    ClienteAutenticadoMixin,
    cobranca_no_banco,
    conta_no_banco,
    dados_cobranca,
    evento,
    url_cobranca,
)
from apps.profissionais.tests.utils import criar_no_banco


class CancelarCobrancaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def cancelar(self, identificador):
        return self.client.delete(url_cobranca(identificador))

    def assertCancelada(self, response, cobranca: Cobranca):
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "cancelada")

    def assertIntacta(self, cobranca: Cobranca):
        atual = Cobranca.objects.get(pk=cobranca.pk)
        self.assertEqual(atual.situacao, cobranca.situacao)
        self.assertEqual(atual.atualizado_em, cobranca.atualizado_em)

    def test_cancela_pendente_204_e_busca_mostra_cancelada(self):
        cobranca = cobranca_no_banco()
        with mock.patch.object(
            GatewayMock, "cancelar_cobranca", autospec=True, return_value=None
        ) as cancelar:
            self.assertCancelada(self.cancelar(cobranca.pk), cobranca)
        cancelar.assert_called_once_with(mock.ANY, cobranca.asaas_id)
        busca = self.client.get(url_cobranca(cobranca.pk))
        self.assertEqual(busca.status_code, 200)
        self.assertEqual(busca.json()["situacao"], "cancelada")

    def test_cancela_vencida_204(self):
        cobranca = cobranca_no_banco(situacao="vencida")
        self.assertCancelada(self.cancelar(cobranca.pk), cobranca)

    def test_asaas_ja_removida_204(self):
        cobranca = cobranca_no_banco()
        with mock.patch.object(
            GatewayMock, "cancelar_cobranca", side_effect=CobrancaRemotaInexistente()
        ):
            self.assertCancelada(self.cancelar(cobranca.pk), cobranca)

    def test_paga_409_sem_chamar_a_porta(self):
        cobranca = cobranca_no_banco(situacao="paga")
        with mock.patch.object(GatewayMock, "cancelar_cobranca") as cancelar:
            erro = self.assertEnvelope(self.cancelar(cobranca.pk), 409, "conflict")
        self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_CANCELAR_PAGA]})
        cancelar.assert_not_called()
        self.assertIntacta(cobranca)

    def test_cancelada_ou_estornada_409_sem_chamar_a_porta(self):
        for situacao in ("cancelada", "estornada"):
            with self.subTest(situacao=situacao):
                cobranca = cobranca_no_banco(situacao=situacao)
                with mock.patch.object(GatewayMock, "cancelar_cobranca") as cancelar:
                    erro = self.assertEnvelope(self.cancelar(cobranca.pk), 409, "conflict")
                self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_JA_CANCELADA]})
                cancelar.assert_not_called()
                self.assertIntacta(cobranca)

    def test_falha_da_porta_502_e_nada_muda(self):
        falhas = (GatewayIndisponivel(), GatewayTempoEsgotado(), GatewayRecusou(400))
        for falha in falhas:
            with self.subTest(falha=type(falha).__name__):
                cobranca = cobranca_no_banco()
                with mock.patch.object(GatewayMock, "cancelar_cobranca", side_effect=falha):
                    response = self.cancelar(cobranca.pk)
                erro = self.assertEnvelope(response, 502, "payment_gateway_error")
                self.assertIsNone(erro["details"])
                self.assertIntacta(cobranca)

    def test_inexistente_404(self):
        for identificador in (uuid.uuid4(), "abc", "123"):
            with self.subTest(id=identificador):
                self.assertEnvelope(self.cancelar(identificador), 404, "not_found")

    def test_sem_token_401(self):
        cobranca = cobranca_no_banco()
        self.sem_credencial()
        self.assertEnvelope(self.cancelar(cobranca.pk), 401, "not_authenticated")
        self.assertIntacta(cobranca)

    def test_nova_cobranca_aceita_depois_de_cancelar(self):
        profissional = criar_no_banco()
        conta_no_banco(profissional)
        consulta = consulta_no_banco(profissional=profissional, inicio=amanha_as(10, dias=10))
        primeira = self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")
        self.assertEqual(primeira.status_code, 201)
        repetida = self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")
        self.assertEnvelope(repetida, 409, "conflict")
        self.assertEqual(self.cancelar(primeira.json()["id"]).status_code, 204)
        segunda = self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")
        self.assertEqual(segunda.status_code, 201)
        self.assertNotEqual(segunda.json()["id"], primeira.json()["id"])

    def test_cancelar_a_cobranca_nao_toca_a_consulta(self):
        consulta = consulta_no_banco()
        antes = Consulta.objects.get(pk=consulta.pk)
        cobranca = cobranca_no_banco(consulta)
        self.assertCancelada(self.cancelar(cobranca.pk), cobranca)
        depois = Consulta.objects.get(pk=consulta.pk)
        self.assertEqual(depois.situacao, antes.situacao)
        self.assertEqual(depois.atualizado_em, antes.atualizado_em)

    def test_delete_da_consulta_da_004_continua_igual_e_nao_toca_a_cobranca(self):
        consulta = consulta_no_banco()
        cobranca = cobranca_no_banco(consulta)
        with mock.patch.object(GatewayMock, "cancelar_cobranca") as cancelar:
            response = self.client.delete(url_detalhe(consulta.pk))
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        consulta.refresh_from_db()
        self.assertEqual(consulta.situacao, "cancelada")
        cancelar.assert_not_called()
        self.assertIntacta(cobranca)

    def test_webhook_deleted_depois_do_cancelamento_e_ignorado(self):
        cobranca = cobranca_no_banco()
        self.assertCancelada(self.cancelar(cobranca.pk), cobranca)
        with self.assertLogs("api.pagamentos", "INFO") as logs:
            response = self.client.post(
                URL_WEBHOOK,
                evento("PAYMENT_DELETED", cobranca.asaas_id),
                format="json",
                HTTP_ASAAS_ACCESS_TOKEN=TOKEN_WEBHOOK_TESTE,
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"recebido": True})
        self.assertIn("resultado=ignorado", logs.output[-1])
        self.assertIntacta(cobranca)
