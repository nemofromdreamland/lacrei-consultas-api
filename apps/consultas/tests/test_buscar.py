"""GET /api/v1/consultas/<id>/ (US1, FR-001, FR-014)."""

import uuid

from rest_framework.test import APITestCase

from apps.consultas.tests.utils import URL_LISTA, consulta_no_banco, url_detalhe
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


class BuscarConsultaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco(nome_social="Ana Souza")
        self.consulta = consulta_no_banco(profissional=self.profissional)
        self.url = url_detalhe(self.consulta.pk)

    def test_buscar_retorna_200_com_a_consulta(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(corpo["id"], str(self.consulta.pk))
        self.assertEqual(corpo["profissional"], str(self.profissional.pk))
        self.assertEqual(corpo["nome_social_pessoa_atendida"], "Bruno Lima")
        self.assertEqual(corpo["duracao_minutos"], 50)
        self.assertEqual(corpo["situacao"], "agendada")

    def test_buscar_consulta_cancelada_retorna_200_com_situacao_cancelada(self):
        cancelada = consulta_no_banco(profissional=self.profissional, situacao="cancelada")
        response = self.client.get(url_detalhe(cancelada.pk))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["situacao"], "cancelada")

    def test_buscar_consulta_de_profissional_inativo_retorna_nome_social_dele(self):
        self.profissional.ativo = False
        self.profissional.save()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["profissional_nome_social"], "Ana Souza")

    def test_buscar_inexistente_ou_fora_do_formato_retorna_404(self):
        for identificador in (uuid.uuid4(), "abc"):
            with self.subTest(id=identificador):
                self.assertEnvelope(self.client.get(url_detalhe(identificador)), 404, "not_found")

    def test_rota_sem_barra_final_retorna_404(self):
        self.assertEnvelope(self.client.get(f"{URL_LISTA}{self.consulta.pk}"), 404, "not_found")

    def test_buscar_sem_credencial_retorna_401(self):
        self.sem_credencial()
        self.assertEnvelope(self.client.get(self.url), 401, "not_authenticated")

    def test_parametros_de_lista_sao_ignorados_na_busca(self):
        response = self.client.get(self.url, {"situacao": "xyz", "profissional": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], str(self.consulta.pk))
