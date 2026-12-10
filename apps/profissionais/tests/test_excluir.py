"""DELETE /api/v1/profissionais/<id>/ com exclusão lógica (US4, FR-012)."""

import uuid

from rest_framework.test import APITestCase

from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco, dados_validos

URL_LISTA = "/api/v1/profissionais/"


def url_detalhe(identificador) -> str:
    return f"{URL_LISTA}{identificador}/"


class ExcluirProfissionalTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()
        self.url = url_detalhe(self.profissional.pk)

    def test_excluir_retorna_204_sem_corpo(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")

    def test_excluido_continua_no_banco_como_inativo(self):
        self.client.delete(self.url)
        guardado = Profissional.objects.get(pk=self.profissional.pk)
        self.assertFalse(guardado.ativo)
        self.assertEqual(guardado.nome_social, self.profissional.nome_social)

    def test_excluido_some_da_busca_da_lista_e_da_atualizacao(self):
        self.client.delete(self.url)
        self.assertEnvelope(self.client.get(self.url), 404, "not_found")
        self.assertEnvelope(
            self.client.patch(self.url, {"cidade": "Recife"}, format="json"), 404, "not_found"
        )
        self.assertEqual(self.client.get(URL_LISTA).json()["count"], 0)

    def test_excluir_de_novo_retorna_404(self):
        self.client.delete(self.url)
        self.assertEnvelope(self.client.delete(self.url), 404, "not_found")

    def test_excluir_inexistente_retorna_404(self):
        for identificador in (uuid.uuid4(), "abc"):
            with self.subTest(id=identificador):
                self.assertEnvelope(
                    self.client.delete(url_detalhe(identificador)), 404, "not_found"
                )

    def test_recadastro_com_mesmo_registro_e_email_retorna_201_com_outro_id(self):
        self.client.delete(self.url)
        dados = dados_validos(
            registro_profissional=self.profissional.registro_profissional,
            email=self.profissional.email,
        )
        response = self.client.post(URL_LISTA, dados, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.json()["id"], str(self.profissional.pk))

    def test_excluir_sem_credencial_retorna_401_e_nao_muda(self):
        self.sem_credencial()
        self.assertEnvelope(self.client.delete(self.url), 401, "not_authenticated")
        self.profissional.refresh_from_db()
        self.assertTrue(self.profissional.ativo)
