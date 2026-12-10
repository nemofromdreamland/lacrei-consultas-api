"""405, credencial em todas as rotas e logs sem dados da consulta (FR-002, FR-017, FR-018).

SC-002, SC-003 e SC-006.
"""

import uuid

from rest_framework.test import APITestCase

from apps.consultas.tests.utils import (
    URL_LISTA,
    amanha_as,
    consulta_no_banco,
    dados_validos,
    url_detalhe,
)
from apps.core.tests.utils import EnvelopeAssertionsMixin, capturar_logs
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


class TransversalConsultasTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def test_metodos_nao_previstos_retornam_405(self):
        detalhe = url_detalhe(consulta_no_banco().pk)
        casos = {
            "PUT lista": lambda: self.client.put(URL_LISTA, {}, format="json"),
            "PATCH lista": lambda: self.client.patch(URL_LISTA, {}, format="json"),
            "DELETE lista": lambda: self.client.delete(URL_LISTA),
            "POST detalhe": lambda: self.client.post(detalhe, {}, format="json"),
        }
        for nome, requisitar in casos.items():
            with self.subTest(caso=nome):
                self.assertEnvelope(requisitar(), 405, "method_not_allowed")

    def test_todas_as_rotas_exigem_credencial(self):
        profissional = criar_no_banco()
        detalhe = url_detalhe(uuid.uuid4())
        self.sem_credencial()
        casos = {
            "GET lista": lambda: self.client.get(URL_LISTA),
            "POST lista": lambda: self.client.post(
                URL_LISTA, dados_validos(profissional), format="json"
            ),
            "GET detalhe": lambda: self.client.get(detalhe),
            "PUT detalhe": lambda: self.client.put(
                detalhe, dados_validos(profissional), format="json"
            ),
            "PATCH detalhe": lambda: self.client.patch(detalhe, {}, format="json"),
            "DELETE detalhe": lambda: self.client.delete(detalhe),
        }
        for nome, requisitar in casos.items():
            with self.subTest(caso=nome):
                erro = self.assertEnvelope(requisitar(), 401, "not_authenticated")
                self.assertIsNone(erro["details"])

    def test_ciclo_completo_nao_registra_dados_da_consulta_nos_logs(self):
        profissional = criar_no_banco(nome_social="Profissional Rastreavel")
        consulta_no_banco(profissional=profissional, inicio=amanha_as(16))
        corpo = dados_validos(
            profissional,
            inicio=amanha_as(10).isoformat(),
            nome_social_pessoa_atendida="Pessoa Rastreavel",
        )
        captura = capturar_logs(self, "api", "django", "django.request")

        criada = self.client.post(URL_LISTA, corpo, format="json")
        self.assertEqual(criada.status_code, 201)
        detalhe = url_detalhe(criada.json()["id"])
        dia = amanha_as(0).date().isoformat()
        respostas = [
            criada,
            self.client.get(detalhe),
            self.client.get(
                URL_LISTA,
                {"profissional": str(profissional.pk), "inicio_de": dia, "situacao": "agendada"},
            ),
            self.client.patch(detalhe, {"inicio": amanha_as(14).isoformat()}, format="json"),
            self.client.patch(detalhe, {"inicio": amanha_as(16, 20).isoformat()}, format="json"),
            self.client.post(
                URL_LISTA,
                {**corpo, "nome_social_pessoa_atendida": "<b>Pessoa Rastreavel</b>"},
                format="json",
            ),
            self.client.delete(detalhe),
        ]
        self.assertEqual([r.status_code for r in respostas], [201, 200, 200, 200, 409, 400, 204])

        for proibido in (
            "Rastreavel",
            amanha_as(10).isoformat(),
            amanha_as(14).isoformat(),
            amanha_as(16, 20).isoformat(),
        ):
            self.assertNotIn(proibido, captura.texto)
        self.assertEqual(len(captura.do_logger("api.access")), len(respostas))
