"""GET /api/v1/profissionais/<id>/ (US1, FR-001, FR-002, FR-012)."""

import uuid

from rest_framework.test import APITestCase

from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


def url_detalhe(identificador) -> str:
    return f"/api/v1/profissionais/{identificador}/"


class BuscarProfissionalTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def test_busca_existente_retorna_200_com_os_dados(self):
        profissional = criar_no_banco()
        response = self.client.get(url_detalhe(profissional.pk))
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(corpo["id"], str(profissional.pk))
        self.assertEqual(corpo["nome_social"], profissional.nome_social)
        self.assertEqual(corpo["email"], profissional.email)
        self.assertNotIn("ativo", corpo)

    def test_busca_id_inexistente_retorna_404_not_found(self):
        self.assertEnvelope(self.client.get(url_detalhe(uuid.uuid4())), 404, "not_found")

    def test_busca_id_que_nao_e_uuid_retorna_404(self):
        self.assertEnvelope(self.client.get(url_detalhe("abc")), 404, "not_found")

    def test_busca_cadastro_inativo_retorna_404(self):
        inativo = criar_no_banco(ativo=False)
        self.assertEnvelope(self.client.get(url_detalhe(inativo.pk)), 404, "not_found")

    def test_busca_sem_credencial_retorna_401(self):
        profissional = criar_no_banco()
        self.sem_credencial()
        self.assertEnvelope(self.client.get(url_detalhe(profissional.pk)), 401, "not_authenticated")

    def test_rota_sem_barra_final_retorna_404(self):
        profissional = criar_no_banco()
        response = self.client.get(f"/api/v1/profissionais/{profissional.pk}")
        self.assertEnvelope(response, 404, "not_found")
