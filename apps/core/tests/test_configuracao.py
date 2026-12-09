"""Leitura de ambiente, variáveis obrigatórias e settings por ambiente (FR-005, FR-006, FR-010)."""

import importlib
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from rest_framework.test import APITestCase

from config.env import env_bool, env_int, env_list, env_str, load_env_file, require_env

SETTINGS_MODULES = ("config.settings.production", "config.settings.base")

PRODUCAO_COMPLETA = {
    "DJANGO_SECRET_KEY": "chave-de-teste",
    "DJANGO_ALLOWED_HOSTS": "api.exemplo",
    "APP_ENV": "production",
    "POSTGRES_DB": "banco",
    "POSTGRES_USER": "usuario",
    "POSTGRES_PASSWORD": "senha-secreta-de-teste",
    "POSTGRES_HOST": "host-do-banco",
}


class EnvFileTests(APITestCase):
    def _arquivo(self, conteudo: str) -> Path:
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        caminho = Path(pasta.name) / ".env"
        caminho.write_text(conteudo, encoding="utf-8")
        return caminho

    def test_load_env_file_le_chave_valor_e_ignora_comentarios_e_linhas_vazias(self):
        caminho = self._arquivo("# comentário\n\nCHAVE_A=valor-a\nCHAVE_B = valor b \n")
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(caminho)
            self.assertEqual(os.environ["CHAVE_A"], "valor-a")
            self.assertEqual(os.environ["CHAVE_B"], "valor b")
            self.assertEqual(len(os.environ), 2)

    def test_load_env_file_nao_sobrescreve_variavel_ja_definida(self):
        caminho = self._arquivo("CHAVE_A=do-arquivo\n")
        with mock.patch.dict(os.environ, {"CHAVE_A": "do-ambiente"}, clear=True):
            load_env_file(caminho)
            self.assertEqual(os.environ["CHAVE_A"], "do-ambiente")

    def test_load_env_file_sem_arquivo_nao_falha(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(Path(tempfile.gettempdir()) / "nao-existe" / ".env")
            self.assertEqual(len(os.environ), 0)

    def test_django_settings_module_no_env_file_e_ignorado(self):
        caminho = self._arquivo("DJANGO_SETTINGS_MODULE=config.settings.production\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(caminho)
            self.assertNotIn("DJANGO_SETTINGS_MODULE", os.environ)


class EnvHelpersTests(APITestCase):
    def test_env_helpers_usam_padrao_quando_variavel_ausente(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(env_str("X", "padrao"), "padrao")
            self.assertTrue(env_bool("X", True))
            self.assertEqual(env_int("X", 7), 7)
            self.assertEqual(env_list("X", ["a"]), ["a"])

    def test_env_bool_int_e_list_convertem_valores(self):
        valores = {"B1": "True", "B2": "false", "I": "42", "L": "a, b,,c"}
        with mock.patch.dict(os.environ, valores, clear=True):
            self.assertTrue(env_bool("B1"))
            self.assertFalse(env_bool("B2", True))
            self.assertEqual(env_int("I", 0), 42)
            self.assertEqual(env_list("L"), ["a", "b", "c"])

    def test_require_env_lista_todos_os_nomes_ausentes_em_ordem_alfabetica(self):
        with (
            mock.patch.dict(os.environ, {"B": "1"}, clear=True),
            self.assertRaises(ImproperlyConfigured) as ctx,
        ):
            require_env("C", "B", "A")
        self.assertEqual(str(ctx.exception), "Variáveis de ambiente obrigatórias ausentes: A, C")

    def test_require_env_nao_expoe_valores_de_variaveis(self):
        with (
            mock.patch.dict(os.environ, {"PRESENTE": "valor-secreto"}, clear=True),
            self.assertRaises(ImproperlyConfigured) as ctx,
        ):
            require_env("PRESENTE", "AUSENTE")
        self.assertNotIn("valor-secreto", str(ctx.exception))
        self.assertNotIn("PRESENTE", str(ctx.exception))

    def test_require_env_trata_variavel_vazia_como_ausente(self):
        with (
            mock.patch.dict(os.environ, {"VAZIA": "", "ESPACOS": "  "}, clear=True),
            self.assertRaises(ImproperlyConfigured) as ctx,
        ):
            require_env("VAZIA", "ESPACOS")
        self.assertIn("ESPACOS, VAZIA", str(ctx.exception))


class SettingsPorAmbienteTests(APITestCase):
    """Importa os módulos de settings no próprio processo, com ambiente controlado."""

    def _importar(self, modulo: str, ambiente: dict[str, str]):
        originais = {nome: sys.modules.get(nome) for nome in SETTINGS_MODULES}

        def restaurar() -> None:
            for nome, original in originais.items():
                if original is None:
                    sys.modules.pop(nome, None)
                else:
                    sys.modules[nome] = original

        self.addCleanup(restaurar)
        for nome in SETTINGS_MODULES:
            sys.modules.pop(nome, None)
        with mock.patch.dict(os.environ, ambiente, clear=True):
            return importlib.import_module(modulo)

    def test_app_env_invalido_falha_listando_valores_aceitos(self):
        with self.assertRaises(ImproperlyConfigured) as ctx:
            self._importar("config.settings.base", {"APP_ENV": "homologacao"})
        mensagem = str(ctx.exception)
        for valor in ("development", "staging", "production"):
            self.assertIn(valor, mensagem)

    def test_db_wait_timeout_invalido_falha_na_inicializacao(self):
        for valor in ("abc", "0", "-5"):
            with self.subTest(valor=valor), self.assertRaises(ImproperlyConfigured):
                self._importar("config.settings.base", {"DB_WAIT_TIMEOUT": valor})

    def test_settings_de_producao_sem_variaveis_obrigatorias_falham_so_com_nomes(self):
        with self.assertRaises(ImproperlyConfigured) as ctx:
            self._importar("config.settings.production", {})
        self.assertEqual(
            str(ctx.exception),
            "Variáveis de ambiente obrigatórias ausentes: APP_ENV, DJANGO_ALLOWED_HOSTS, "
            "DJANGO_SECRET_KEY, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_USER",
        )

    def test_settings_de_producao_validam_variaveis_antes_de_app_env(self):
        ambiente = {**PRODUCAO_COMPLETA, "APP_ENV": "development"}
        del ambiente["DJANGO_SECRET_KEY"]
        with self.assertRaises(ImproperlyConfigured) as ctx:
            self._importar("config.settings.production", ambiente)
        self.assertEqual(
            str(ctx.exception), "Variáveis de ambiente obrigatórias ausentes: DJANGO_SECRET_KEY"
        )

    def test_settings_de_producao_aceitam_apenas_staging_ou_production(self):
        for valor in ("staging", "production"):
            with self.subTest(valor=valor):
                modulo = self._importar(
                    "config.settings.production", {**PRODUCAO_COMPLETA, "APP_ENV": valor}
                )
                self.assertEqual(modulo.APP_ENV, valor)
        with self.assertRaises(ImproperlyConfigured) as ctx:
            self._importar(
                "config.settings.production", {**PRODUCAO_COMPLETA, "APP_ENV": "development"}
            )
        self.assertIn("staging, production", str(ctx.exception))

    def test_settings_de_producao_fixam_debug_desligado(self):
        modulo = self._importar(
            "config.settings.production", {**PRODUCAO_COMPLETA, "DJANGO_DEBUG": "True"}
        )
        self.assertFalse(modulo.DEBUG)
        self.assertEqual(modulo.ALLOWED_HOSTS, ["api.exemplo"])


class BancoETestesTests(APITestCase):
    def test_banco_configurado_e_postgresql(self):
        self.assertEqual(settings.DATABASES["default"]["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(connection.vendor, "postgresql")

    def test_testes_rodam_com_settings_de_teste(self):
        self.assertEqual(settings.SETTINGS_MODULE, "config.settings.test")
