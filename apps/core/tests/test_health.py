"""Endpoint de saúde (FR-008 a FR-011, SC-002).

Casos de P2 que não se aplicam ao health (plan.md, Constitution Check; research.md R17):
- 400: N/A, o endpoint não recebe entrada (sem corpo nem parâmetros).
- 409: N/A, não há regra de negócio.
- 401: substituído por "sem credenciais responde 200", porque o endpoint é público por P3.
- 404: coberto pela rota sem barra final (abaixo) e pelos testes de rota inexistente em
  test_erros.py.
"""

import importlib
import os
import sys
import time
import uuid
from unittest import mock

from django.conf import settings
from django.db import OperationalError, connection
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.core.health import banco_disponivel
from apps.core.tests.utils import EnvelopeAssertionsMixin

URL = "/api/v1/health/"
CHAVES = {"status", "database", "environment", "version"}


class BancoDisponivelTests(APITestCase):
    def test_banco_disponivel_retorna_true_com_postgresql_no_ar(self):
        self.assertTrue(banco_disponivel())

    def test_banco_disponivel_retorna_false_quando_a_conexao_falha(self):
        with (
            mock.patch.object(connection, "ensure_connection", side_effect=OperationalError("x")),
            self.assertLogs("api.health", level="WARNING"),
        ):
            self.assertFalse(banco_disponivel())

    def test_banco_disponivel_retorna_false_quando_a_conexao_nao_e_utilizavel(self):
        with (
            mock.patch.object(connection, "is_usable", return_value=False),
            self.assertLogs("api.health", level="WARNING"),
        ):
            self.assertFalse(banco_disponivel())

    def test_banco_configurado_com_connect_timeout_de_3_segundos(self):
        self.assertEqual(settings.DATABASES["default"]["OPTIONS"]["connect_timeout"], 3)
        self.assertEqual(connection.settings_dict["OPTIONS"]["connect_timeout"], 3)


class HealthPontaAPontaTests(EnvelopeAssertionsMixin, APITestCase):
    def test_health_sem_credenciais_retorna_200_com_exatamente_as_quatro_chaves(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(set(corpo), CHAVES)
        self.assertEqual(corpo["status"], "ok")
        self.assertEqual(corpo["database"], "ok")

    def test_health_com_cabecalho_authorization_e_ignorado_e_retorna_200(self):
        response = self.client.get(URL, HTTP_AUTHORIZATION="Bearer token-qualquer")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), CHAVES)

    def test_health_com_banco_indisponivel_retorna_503_com_corpo_de_saude(self):
        with mock.patch("apps.core.views.banco_disponivel", return_value=False):
            response = self.client.get(URL)
        self.assertEqual(response.status_code, 503)
        corpo = response.json()
        self.assertEqual(set(corpo), CHAVES)
        self.assertEqual(corpo["status"], "unavailable")
        self.assertEqual(corpo["database"], "unavailable")

    def test_health_503_nao_expoe_detalhes_internos(self):
        erro = OperationalError('host "db-interno.exemplo" password=senha-falsa-789 falhou')
        with (
            mock.patch.object(connection, "ensure_connection", side_effect=erro),
            self.assertLogs("api.health", level="WARNING") as logs,
        ):
            response = self.client.get(URL)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(set(response.json()), CHAVES)
        texto = response.content.decode("utf-8") + " ".join(logs.output)
        for proibido in ("db-interno.exemplo", "senha-falsa-789", "falhou"):
            self.assertNotIn(proibido, texto)

    def test_health_version_vale_dev_sem_app_version(self):
        # Importa base.py de novo num ambiente sem APP_VERSION e devolve o módulo original depois.
        original = sys.modules.pop("config.settings.base")
        self.addCleanup(sys.modules.__setitem__, "config.settings.base", original)
        ambiente = {k: v for k, v in os.environ.items() if k != "APP_VERSION"}
        with mock.patch.dict(os.environ, ambiente, clear=True):
            versao_padrao = importlib.import_module("config.settings.base").APP_VERSION
        self.assertEqual(versao_padrao, "dev")
        with override_settings(APP_VERSION=versao_padrao):
            self.assertEqual(self.client.get(URL).json()["version"], "dev")

    @override_settings(APP_VERSION="4f1c2ab")
    def test_health_version_reflete_app_version(self):
        self.assertEqual(self.client.get(URL).json()["version"], "4f1c2ab")

    @override_settings(APP_ENV="staging")
    def test_health_environment_reflete_staging(self):
        self.assertEqual(self.client.get(URL).json()["environment"], "staging")

    def test_health_metodos_diferentes_de_get_retornam_405_com_allow_get(self):
        for metodo in ("post", "put", "patch", "delete", "head", "options"):
            with self.subTest(metodo=metodo):
                response = getattr(self.client, metodo)(URL)
                if metodo == "head":
                    self.assertEqual(response.status_code, 405)
                else:
                    self.assertEnvelope(response, 405, "method_not_allowed")
                self.assertEqual(response["Allow"], "GET")
                self.assertIn("X-Request-ID", response)

    def test_health_sem_barra_final_retorna_404_sem_redirecionamento(self):
        response = self.client.get("/api/v1/health")
        self.assertEnvelope(response, 404, "not_found")
        self.assertNotIn("Location", response)

    def test_health_traz_x_request_id_e_content_type_json(self):
        response = self.client.get(URL)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(uuid.UUID(response["X-Request-ID"]).version, 4)

    def test_health_responde_em_menos_de_1_segundo_com_banco_disponivel(self):
        inicio = time.perf_counter()
        response = self.client.get(URL)
        duracao = time.perf_counter() - inicio
        self.assertEqual(response.status_code, 200)
        self.assertLess(duracao, 1.0)


class FalhaProposital(APITestCase):
    def test_falha_proposital_para_reprovar_a_ci(self):
        self.assertEqual(1, 2)
