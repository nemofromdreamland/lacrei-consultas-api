"""DELETE /api/v1/consultas/<id>/ com cancelamento lógico (US5, FR-009, FR-010)."""

import uuid
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.consultas.models import Consulta
from apps.consultas.services import MENSAGEM_CONSULTA_CANCELADA, MENSAGEM_CONSULTA_INICIADA
from apps.consultas.tests.utils import (
    URL_LISTA,
    amanha_as,
    consulta_no_banco,
    dados_validos,
    url_detalhe,
)
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


class CancelarConsultaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()
        self.consulta = consulta_no_banco(profissional=self.profissional, inicio=amanha_as(10))
        self.url = url_detalhe(self.consulta.pk)

    def test_cancelar_retorna_204_sem_corpo(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.situacao, "cancelada")

    def test_cancelada_continua_na_busca_e_na_lista(self):
        self.client.delete(self.url)
        busca = self.client.get(self.url)
        self.assertEqual(busca.status_code, 200)
        self.assertEqual(busca.json()["situacao"], "cancelada")
        lista = self.client.get(URL_LISTA, {"situacao": "cancelada"}).json()
        self.assertEqual([item["id"] for item in lista["results"]], [str(self.consulta.pk)])
        self.assertEqual(Consulta.objects.count(), 1)

    def test_cancelar_libera_o_horario(self):
        self.client.delete(self.url)
        dados = dados_validos(self.profissional, inicio=amanha_as(10).isoformat())
        self.assertEqual(self.client.post(URL_LISTA, dados, format="json").status_code, 201)

    def test_cancelar_de_novo_retorna_409(self):
        self.client.delete(self.url)
        erro = self.assertEnvelope(self.client.delete(self.url), 409, "conflict")
        self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_CONSULTA_CANCELADA]})

    def test_cancelar_consulta_iniciada_retorna_409(self):
        iniciada = consulta_no_banco(
            profissional=self.profissional, inicio=timezone.now() - timedelta(minutes=10)
        )
        erro = self.assertEnvelope(self.client.delete(url_detalhe(iniciada.pk)), 409, "conflict")
        self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]})
        iniciada.refresh_from_db()
        self.assertEqual(iniciada.situacao, "agendada")

    def test_cancelar_inexistente_retorna_404(self):
        for identificador in (uuid.uuid4(), "abc"):
            with self.subTest(id=identificador):
                self.assertEnvelope(
                    self.client.delete(url_detalhe(identificador)), 404, "not_found"
                )

    def test_parametros_de_lista_sao_ignorados_no_cancelamento(self):
        response = self.client.delete(f"{self.url}?situacao=xyz&profissional=abc")
        self.assertEqual(response.status_code, 204)

    def test_cancelar_sem_credencial_retorna_401_e_nao_muda(self):
        self.sem_credencial()
        self.assertEnvelope(self.client.delete(self.url), 401, "not_authenticated")
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.situacao, "agendada")
