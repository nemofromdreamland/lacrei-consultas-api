"""Leitura da DATABASE_URL e exigência de TLS (spec 005: research.md R5, configuracao.md).

As URLs são fictícias; a senha `senha-secreta` nunca pode aparecer numa mensagem de erro.
"""

import os
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APITestCase

from apps.core.tests.utils import importar_settings
from config.env import env_database_url

MENSAGEM_URL_INVALIDA = "DATABASE_URL inválida. Use postgres://usuario:senha@host:porta/banco."
MENSAGEM_SEM_TLS = "DATABASE_URL precisa de sslmode=require, verify-ca ou verify-full em produção."
URL_BASE = "postgres://usuario:senha-secreta@db.exemplo.org:6543/banco"
POSTGRES_LOCAL = {
    "POSTGRES_DB": "banco-local",
    "POSTGRES_USER": "usuario-local",
    "POSTGRES_PASSWORD": "senha-local",
    "POSTGRES_HOST": "host-local",
}
PRODUCAO_SEM_BANCO = {
    "DJANGO_SECRET_KEY": "chave-de-teste",
    "DJANGO_ALLOWED_HOSTS": "api.exemplo.org",
    "APP_ENV": "production",
}


def ler(url: str, **kwargs) -> dict | None:
    with mock.patch.dict(os.environ, {"DATABASE_URL": url}):
        return env_database_url(**kwargs)


class LeituraDaDatabaseUrlTests(APITestCase):
    def test_sem_database_url_devolve_none(self):
        with self.subTest("ausente"), mock.patch.dict(os.environ, clear=True):
            self.assertIsNone(env_database_url())
        for valor in ("", "   "):
            with self.subTest("vazia", valor=valor):
                self.assertIsNone(ler(valor))

    def test_le_usuario_senha_host_porta_e_banco(self):
        dados = ler("postgres://usuario:senha%40secreta@db.exemplo.org:6543/banco")
        self.assertEqual(dados["USER"], "usuario")
        self.assertEqual(dados["PASSWORD"], "senha@secreta")
        self.assertEqual(dados["HOST"], "db.exemplo.org")
        self.assertEqual(dados["PORT"], 6543)
        self.assertEqual(dados["NAME"], "banco")

    def test_porta_padrao_e_5432(self):
        self.assertEqual(ler("postgres://usuario:senha@db.exemplo.org/banco")["PORT"], 5432)

    def test_aceita_esquemas_postgres_e_postgresql(self):
        for esquema in ("postgres", "postgresql"):
            with self.subTest(esquema=esquema):
                dados = ler(f"{esquema}://usuario:senha@db.exemplo.org/banco")
                self.assertEqual(dados["HOST"], "db.exemplo.org")

    def test_url_invalida_falha_sem_repetir_o_valor(self):
        casos = {
            "esquema mysql": "mysql://usuario:senha-secreta@db.exemplo.org/banco",
            "sem host": "postgres://usuario:senha-secreta@/banco",
            "sem banco": "postgres://usuario:senha-secreta@db.exemplo.org",
            "banco só com barra": "postgres://usuario:senha-secreta@db.exemplo.org/",
            "porta abc": "postgres://usuario:senha-secreta@db.exemplo.org:abc/banco",
        }
        for nome, url in casos.items():
            with self.subTest(nome), self.assertRaises(ImproperlyConfigured) as contexto:
                ler(url)
            self.assertEqual(str(contexto.exception), MENSAGEM_URL_INVALIDA)
            self.assertNotIn("senha-secreta", str(contexto.exception))
            self.assertIsNone(contexto.exception.__cause__)

    def test_so_sslmode_e_channel_binding_vao_para_options(self):
        dados = ler(f"{URL_BASE}?sslmode=require&channel_binding=require&application_name=x")
        self.assertEqual(
            dados["OPTIONS"],
            {"sslmode": "require", "channel_binding": "require", "connect_timeout": 3},
        )

    def test_connect_timeout_continua_3_mesmo_com_valor_na_url(self):
        dados = ler(f"{URL_BASE}?connect_timeout=60")
        self.assertEqual(dados["OPTIONS"], {"connect_timeout": 3})

    def test_exigir_tls_recusa_sslmode_ausente_ou_fraco(self):
        casos = {
            "ausente": URL_BASE,
            "disable": f"{URL_BASE}?sslmode=disable",
            "allow": f"{URL_BASE}?sslmode=allow",
            "prefer": f"{URL_BASE}?sslmode=prefer",
        }
        for nome, url in casos.items():
            with self.subTest(nome), self.assertRaises(ImproperlyConfigured) as contexto:
                ler(url, exigir_tls=True)
            self.assertEqual(str(contexto.exception), MENSAGEM_SEM_TLS)
            self.assertNotIn("senha-secreta", str(contexto.exception))

    def test_exigir_tls_aceita_require_verify_ca_e_verify_full(self):
        for sslmode in ("require", "verify-ca", "verify-full"):
            with self.subTest(sslmode=sslmode):
                dados = ler(f"{URL_BASE}?sslmode={sslmode}", exigir_tls=True)
                self.assertEqual(dados["OPTIONS"]["sslmode"], sslmode)


class DatabaseUrlNasSettingsTests(APITestCase):
    def _banco(self, modulo: str, ambiente: dict[str, str]) -> dict:
        return importar_settings(self, modulo, ambiente).DATABASES["default"]

    def test_database_url_prevalece_sobre_postgres(self):
        banco = self._banco("config.settings.base", {**POSTGRES_LOCAL, "DATABASE_URL": URL_BASE})
        self.assertEqual(banco["HOST"], "db.exemplo.org")
        self.assertEqual(banco["NAME"], "banco")
        self.assertEqual(banco["USER"], "usuario")
        self.assertEqual(banco["PORT"], 6543)

    def test_sem_database_url_valem_as_postgres(self):
        banco = self._banco("config.settings.base", POSTGRES_LOCAL)
        self.assertEqual(banco["HOST"], "host-local")
        self.assertEqual(banco["NAME"], "banco-local")
        self.assertEqual(banco["USER"], "usuario-local")
        self.assertEqual(banco["PORT"], 5432)
        self.assertEqual(banco["OPTIONS"], {"connect_timeout": 3})

    def test_producao_exige_database_url(self):
        with self.assertRaises(ImproperlyConfigured) as contexto:
            self._banco("config.settings.production", {**PRODUCAO_SEM_BANCO, **POSTGRES_LOCAL})
        self.assertEqual(
            str(contexto.exception), "Variáveis de ambiente obrigatórias ausentes: DATABASE_URL"
        )

    def test_producao_recusa_database_url_sem_tls(self):
        with self.assertRaises(ImproperlyConfigured) as contexto:
            self._banco(
                "config.settings.production",
                {**PRODUCAO_SEM_BANCO, "DATABASE_URL": f"{URL_BASE}?sslmode=prefer"},
            )
        self.assertEqual(str(contexto.exception), MENSAGEM_SEM_TLS)
        self.assertNotIn("senha-secreta", str(contexto.exception))

    def test_producao_com_tls_mantem_connect_timeout_e_conn_max_age_zero(self):
        banco = self._banco(
            "config.settings.production",
            {**PRODUCAO_SEM_BANCO, "DATABASE_URL": f"{URL_BASE}?sslmode=verify-full"},
        )
        self.assertEqual(banco["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(banco["CONN_MAX_AGE"], 0)
        self.assertEqual(banco["OPTIONS"], {"sslmode": "verify-full", "connect_timeout": 3})
        self.assertEqual(banco["HOST"], "db.exemplo.org")
