"""409 de unicidade de registro e e-mail pela API (US5, FR-008, SC-003)."""

from unittest import mock

from rest_framework.test import APITestCase

from apps.core.exceptions import MENSAGENS
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.models import Profissional
from apps.profissionais.services import MENSAGEM_EMAIL_EM_USO, MENSAGEM_REGISTRO_EM_USO
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco, dados_validos

URL_LISTA = "/api/v1/profissionais/"


class UnicidadeTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.primeiro = criar_no_banco(
            nome_social="Primeira Pessoa",
            registro_profissional="CRP 06/12345",
            email="ana@exemplo.org",
        )

    def criar(self, **sobrescritos):
        return self.client.post(URL_LISTA, dados_validos(**sobrescritos), format="json")

    def test_criar_com_registro_de_outro_em_outra_grafia_retorna_409(self):
        erro = self.assertEnvelope(self.criar(registro_profissional="crp06/12345"), 409, "conflict")
        self.assertEqual(erro["message"], MENSAGENS["conflict"])
        self.assertEqual(erro["details"], {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]})
        self.assertEqual(Profissional.objects.count(), 1)

    def test_criar_com_email_de_outro_em_maiusculas_retorna_409(self):
        erro = self.assertEnvelope(self.criar(email="ANA@exemplo.org"), 409, "conflict")
        self.assertEqual(erro["details"], {"email": [MENSAGEM_EMAIL_EM_USO]})
        self.assertEqual(Profissional.objects.count(), 1)

    def test_criar_com_os_dois_em_uso_traz_os_dois_campos(self):
        response = self.criar(registro_profissional="CRP06/12345", email="Ana@Exemplo.org")
        erro = self.assertEnvelope(response, 409, "conflict")
        self.assertEqual(
            erro["details"],
            {
                "registro_profissional": [MENSAGEM_REGISTRO_EM_USO],
                "email": [MENSAGEM_EMAIL_EM_USO],
            },
        )

    def test_atualizar_com_registro_de_outro_retorna_409_e_nao_muda(self):
        segundo = criar_no_banco(registro_profissional="CRM 1", email="b@exemplo.org")
        url = f"{URL_LISTA}{segundo.pk}/"
        casos = {
            "put": lambda: self.client.put(
                url,
                dados_validos(registro_profissional="crp 06/12345", email="b@exemplo.org"),
                format="json",
            ),
            "patch": lambda: self.client.patch(
                url, {"registro_profissional": "CRP 06/12345"}, format="json"
            ),
        }
        for metodo, requisitar in casos.items():
            with self.subTest(metodo=metodo):
                erro = self.assertEnvelope(requisitar(), 409, "conflict")
                self.assertEqual(list(erro["details"]), ["registro_profissional"])
                segundo.refresh_from_db()
                self.assertEqual(segundo.registro_profissional, "CRM 1")

    def test_atualizar_mantendo_os_proprios_valores_retorna_200(self):
        url = f"{URL_LISTA}{self.primeiro.pk}/"
        dados = dados_validos(registro_profissional="CRP 06/12345", email="ana@exemplo.org")
        self.assertEqual(self.client.put(url, dados, format="json").status_code, 200)
        response = self.client.patch(url, {"email": "ANA@exemplo.org"}, format="json")
        self.assertEqual(response.status_code, 200)

    def test_409_nao_revela_id_nem_dados_do_outro_cadastro(self):
        response = self.criar(registro_profissional="crp06/12345", email="ANA@exemplo.org")
        texto = response.content.decode()
        self.assertEqual(response.status_code, 409)
        self.assertNotIn(str(self.primeiro.pk), texto)
        self.assertNotIn("Primeira Pessoa", texto)
        self.assertNotIn("profissional_registro_unico_ativo", texto)

    def test_corrida_simulada_retorna_409_e_um_so_cadastro(self):
        with mock.patch("apps.profissionais.services.conflitos_de_unicidade", return_value={}):
            response = self.criar(registro_profissional="CRP 06/12345")
        erro = self.assertEnvelope(response, 409, "conflict")
        self.assertEqual(erro["details"], {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]})
        self.assertEqual(Profissional.objects.count(), 1)
