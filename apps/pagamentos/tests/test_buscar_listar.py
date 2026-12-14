"""GET /api/v1/cobrancas/<id>/ e métodos recusados (US1, US3; contracts/cobrancas.md)."""

import uuid

from rest_framework.test import APITestCase

from apps.consultas.tests.utils import amanha_as, consulta_no_banco
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.pagamentos.tests.utils import (
    URL_COBRANCAS,
    ClienteAutenticadoMixin,
    cobranca_no_banco,
    conta_no_banco,
    dados_cobranca,
    url_cobranca,
)
from apps.profissionais.tests.utils import criar_no_banco


class BuscarCobrancaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def test_busca_200_com_os_mesmos_dados_da_criacao(self):
        profissional = criar_no_banco()
        conta_no_banco(profissional)
        consulta = consulta_no_banco(profissional=profissional, inicio=amanha_as(10, dias=10))
        criada = self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")
        self.assertEqual(criada.status_code, 201)
        response = self.client.get(url_cobranca(criada.json()["id"]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), criada.json())

    def test_busca_cobranca_cancelada_200(self):
        cobranca = cobranca_no_banco(situacao="cancelada")
        response = self.client.get(url_cobranca(cobranca.pk))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["situacao"], "cancelada")

    def test_busca_inexistente_ou_id_fora_do_formato_404(self):
        for identificador in (uuid.uuid4(), "abc", "123"):
            with self.subTest(id=identificador):
                self.assertEnvelope(self.client.get(url_cobranca(identificador)), 404, "not_found")

    def test_busca_sem_token_401(self):
        cobranca = cobranca_no_banco()
        self.sem_credencial()
        self.assertEnvelope(self.client.get(url_cobranca(cobranca.pk)), 401, "not_authenticated")

    def test_put_e_patch_405(self):
        cobranca = cobranca_no_banco()
        for metodo in ("put", "patch"):
            with self.subTest(metodo=metodo):
                response = getattr(self.client, metodo)(
                    url_cobranca(cobranca.pk), {"valor": "200.00"}, format="json"
                )
                self.assertEnvelope(response, 405, "method_not_allowed")
        cobranca.refresh_from_db()
        self.assertEqual(str(cobranca.valor), "150.00")
