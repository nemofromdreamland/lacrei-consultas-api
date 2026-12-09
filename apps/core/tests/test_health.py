"""Endpoint de saúde (FR-008 a FR-011, SC-002)."""

from unittest import mock

from django.conf import settings
from django.db import OperationalError, connection
from rest_framework.test import APITestCase

from apps.core.health import banco_disponivel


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
