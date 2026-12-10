"""DELETE /api/v1/profissionais/<id>/ com consultas ligadas (US6, FR-007, FR-015, FR-017)."""

from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.consultas.models import Consulta
from apps.consultas.services import MENSAGEM_EXCLUSAO_COM_CONSULTA, MENSAGEM_PROFISSIONAL_INVALIDO
from apps.consultas.tests.utils import (
    URL_LISTA,
    amanha_as,
    consulta_no_banco,
    dados_validos,
    url_detalhe,
)
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco

URL_PROFISSIONAIS = "/api/v1/profissionais/"


class ExclusaoProfissionalComConsultasTests(
    ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase
):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco(nome_social="Ana Souza")
        self.url_profissional = f"{URL_PROFISSIONAIS}{self.profissional.pk}/"

    def excluir(self):
        return self.client.delete(self.url_profissional)

    def assertContinuaAtivo(self):
        self.profissional.refresh_from_db()
        self.assertTrue(self.profissional.ativo)

    def test_excluir_profissional_com_consulta_futura_retorna_409_e_continua_ativo(self):
        consulta_no_banco(profissional=self.profissional, inicio=amanha_as(10))
        erro = self.assertEnvelope(self.excluir(), 409, "conflict")
        self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_EXCLUSAO_COM_CONSULTA]})
        self.assertContinuaAtivo()
        self.assertEqual(self.client.get(self.url_profissional).status_code, 200)

    def test_excluir_profissional_com_consulta_em_andamento_retorna_409(self):
        consulta_no_banco(
            profissional=self.profissional, inicio=timezone.now() - timedelta(minutes=10)
        )
        erro = self.assertEnvelope(self.excluir(), 409, "conflict")
        # E-020: a mensagem não pode mandar cancelar uma consulta que já começou (daria 409).
        self.assertIn("aguarde o término", erro["details"]["non_field_errors"][0])
        self.assertContinuaAtivo()

    def test_excluir_profissional_so_com_consultas_passadas_ou_canceladas_retorna_204(self):
        casos = {
            "passada": (timezone.now() - timedelta(days=2), "agendada"),
            "cancelada": (amanha_as(10), "cancelada"),
        }
        for nome, (inicio, situacao) in casos.items():
            with self.subTest(caso=nome):
                profissional = criar_no_banco()
                consulta_no_banco(profissional=profissional, inicio=inicio, situacao=situacao)
                response = self.client.delete(f"{URL_PROFISSIONAIS}{profissional.pk}/")
                self.assertEqual(response.status_code, 204)
                profissional.refresh_from_db()
                self.assertFalse(profissional.ativo)

    def test_cancelar_a_consulta_destrava_a_exclusao(self):
        consulta = consulta_no_banco(profissional=self.profissional, inicio=amanha_as(10))
        self.assertEnvelope(self.excluir(), 409, "conflict")
        self.assertEqual(self.client.delete(url_detalhe(consulta.pk)).status_code, 204)
        self.assertEqual(self.excluir().status_code, 204)

    def test_consultas_continuam_disponiveis_depois_da_exclusao(self):
        passada = consulta_no_banco(
            profissional=self.profissional, inicio=timezone.now() - timedelta(days=3)
        )
        cancelada = consulta_no_banco(
            profissional=self.profissional, inicio=amanha_as(10), situacao="cancelada"
        )
        self.assertEqual(self.excluir().status_code, 204)

        busca = self.client.get(url_detalhe(passada.pk))
        self.assertEqual(busca.status_code, 200)
        self.assertEqual(busca.json()["profissional_nome_social"], "Ana Souza")
        lista = self.client.get(URL_LISTA, {"profissional": str(self.profissional.pk)}).json()
        self.assertEqual(
            [item["id"] for item in lista["results"]], [str(passada.pk), str(cancelada.pk)]
        )
        self.assertTrue(
            all(item["profissional_nome_social"] == "Ana Souza" for item in lista["results"])
        )

    def test_agendar_depois_da_exclusao_retorna_400(self):
        self.assertEqual(self.excluir().status_code, 204)
        erro = self.assertEnvelope(
            self.client.post(URL_LISTA, dados_validos(self.profissional), format="json"),
            400,
            "validation_error",
        )
        self.assertEqual(erro["details"], {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]})
        self.assertEqual(Consulta.objects.count(), 0)
