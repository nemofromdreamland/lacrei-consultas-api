"""405, credencial em todas as rotas e logs sem dados do cadastro (FR-002, FR-014, FR-015)."""

import uuid

from rest_framework.test import APITestCase

from apps.core.tests.utils import EnvelopeAssertionsMixin, capturar_logs
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco, dados_validos

URL_LISTA = "/api/v1/profissionais/"


class TransversalTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def test_metodos_nao_previstos_retornam_405(self):
        url_detalhe = f"{URL_LISTA}{criar_no_banco().pk}/"
        casos = {
            "PUT lista": lambda: self.client.put(URL_LISTA, {}, format="json"),
            "PATCH lista": lambda: self.client.patch(URL_LISTA, {}, format="json"),
            "DELETE lista": lambda: self.client.delete(URL_LISTA),
            "POST detalhe": lambda: self.client.post(url_detalhe, {}, format="json"),
        }
        for nome, requisitar in casos.items():
            with self.subTest(caso=nome):
                self.assertEnvelope(requisitar(), 405, "method_not_allowed")

    def test_todas_as_rotas_exigem_credencial(self):
        url_detalhe = f"{URL_LISTA}{uuid.uuid4()}/"
        self.sem_credencial()
        casos = {
            "GET lista": lambda: self.client.get(URL_LISTA),
            "POST lista": lambda: self.client.post(URL_LISTA, dados_validos(), format="json"),
            "GET detalhe": lambda: self.client.get(url_detalhe),
            "PUT detalhe": lambda: self.client.put(url_detalhe, dados_validos(), format="json"),
            "PATCH detalhe": lambda: self.client.patch(url_detalhe, {}, format="json"),
            "DELETE detalhe": lambda: self.client.delete(url_detalhe),
        }
        for nome, requisitar in casos.items():
            with self.subTest(caso=nome):
                erro = self.assertEnvelope(requisitar(), 401, "not_authenticated")
                self.assertIsNone(erro["details"])

    def test_ciclo_completo_nao_registra_dados_do_cadastro_nos_logs(self):
        primeiro = dados_validos(
            nome_social="Nome Rastreavel",
            registro_profissional="CRX 77/55555",
            email="rastreavel@exemplo.org",
            telefone="21988887777",
            logradouro="Travessa Rastreavel",
            cidade="Cidade Rastreavel",
        )
        captura = capturar_logs(self, "api", "django", "django.request")

        criado = self.client.post(URL_LISTA, primeiro, format="json")
        self.assertEqual(criado.status_code, 201)
        url_detalhe = f"{URL_LISTA}{criado.json()['id']}/"
        respostas = [
            criado,
            self.client.get(url_detalhe),
            self.client.get(URL_LISTA, {"q": "Rastreavel", "cidade": "Cidade Rastreavel"}),
            self.client.patch(url_detalhe, {"telefone": "21977776666"}, format="json"),
            self.client.post(
                URL_LISTA,
                dados_validos(registro_profissional="crx77/55555", email="rastreavel@exemplo.org"),
                format="json",
            ),
            self.client.post(
                URL_LISTA, dados_validos(nome_social="<b>Nome Rastreavel</b>"), format="json"
            ),
            self.client.delete(url_detalhe),
        ]
        self.assertEqual([r.status_code for r in respostas], [201, 200, 200, 200, 409, 400, 204])

        for proibido in (
            "Rastreavel",
            "rastreavel@exemplo.org",
            "21988887777",
            "21977776666",
            "CRX 77/55555",
            "crx77/55555",
        ):
            self.assertNotIn(proibido, captura.texto)
        self.assertEqual(len(captura.do_logger("api.access")), len(respostas))
