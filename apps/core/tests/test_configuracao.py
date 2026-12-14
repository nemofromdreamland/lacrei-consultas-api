"""Leitura de ambiente, variáveis obrigatórias e settings por ambiente (FR-005, FR-006, FR-010)."""

import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import caches
from django.core.cache.backends.db import DatabaseCache
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.db import connection
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

from apps.core.tests.utils import EnvelopeAssertionsMixin, importar_settings
from config.env import (
    env_bool,
    env_int,
    env_int_faixa,
    env_list,
    env_origins,
    env_positive_int,
    env_rate,
    env_str,
    load_env_file,
    require_env,
)

PRODUCAO_COMPLETA = {
    "DJANGO_SECRET_KEY": "chave-de-teste",
    "DJANGO_ALLOWED_HOSTS": "api.exemplo",
    "APP_ENV": "production",
    "DATABASE_URL": "postgres://usuario:senha-secreta-de-teste@host-do-banco/banco?sslmode=require",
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

    def test_load_env_file_tira_um_par_de_aspas_simples_e_mantem_cifrao(self):
        caminho = self._arquivo("CHAVE='$aact_ficticia_123'\nOUTRA = ' com espaço '\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(caminho)
            self.assertEqual(os.environ["CHAVE"], "$aact_ficticia_123")
            self.assertEqual(os.environ["OUTRA"], " com espaço ")

    def test_load_env_file_mantem_aspas_simples_no_meio_ou_de_um_lado(self):
        caminho = self._arquivo("MEIO=abc'def'\nINICIO='abc\nFIM=abc'\nUMA='\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(caminho)
            self.assertEqual(os.environ["MEIO"], "abc'def'")
            self.assertEqual(os.environ["INICIO"], "'abc")
            self.assertEqual(os.environ["FIM"], "abc'")
            self.assertEqual(os.environ["UMA"], "'")

    def test_load_env_file_nao_muda_aspas_duplas(self):
        caminho = self._arquivo('CHAVE="$aact_ficticia_123"\n')
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(caminho)
            self.assertEqual(os.environ["CHAVE"], '"$aact_ficticia_123"')

    def test_load_env_file_valor_so_com_duas_aspas_simples_fica_vazio(self):
        caminho = self._arquivo("CHAVE=''\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            load_env_file(caminho)
            self.assertEqual(os.environ["CHAVE"], "")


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


class EnvHelpersSpec002Tests(APITestCase):
    """Validação das variáveis novas da spec 002 (FR-010, FR-013)."""

    def test_env_positive_int_usa_padrao_quando_ausente(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(env_positive_int("X", 15), 15)

    def test_env_positive_int_recusa_zero_e_negativo(self):
        for valor in ("0", "-3"):
            with (
                self.subTest(valor=valor),
                mock.patch.dict(os.environ, {"X": valor}, clear=True),
                self.assertRaises(ImproperlyConfigured) as ctx,
            ):
                env_positive_int("X", 15)
            self.assertEqual(str(ctx.exception), "X deve ser um número inteiro maior ou igual a 1.")

    def test_env_positive_int_aceita_zero_com_minimo_zero(self):
        with mock.patch.dict(os.environ, {"X": "0"}, clear=True):
            self.assertEqual(env_positive_int("X", 5, minimo=0), 0)

    def test_env_positive_int_recusa_texto(self):
        with (
            mock.patch.dict(os.environ, {"X": "abc"}, clear=True),
            self.assertRaises(ImproperlyConfigured),
        ):
            env_positive_int("X", 15)

    def test_env_rate_aceita_unidades_do_contrato(self):
        for valor in ("5/min", "60/hour", "1000/day", "10/s", "3/m", "2/h", "1/d", "7/sec"):
            with self.subTest(valor=valor), mock.patch.dict(os.environ, {"T": valor}, clear=True):
                self.assertEqual(env_rate("T", "5/min"), valor)

    def test_env_rate_usa_padrao_quando_ausente(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(env_rate("T", "60/hour"), "60/hour")

    def test_env_rate_recusa_formato_invalido(self):
        for valor in ("5", "5/minuto", "0/min", "-1/min", "abc/min", "5/min/x", "5 /min"):
            with (
                self.subTest(valor=valor),
                mock.patch.dict(os.environ, {"THROTTLE_RATE_TOKEN": valor}, clear=True),
                self.assertRaises(ImproperlyConfigured) as ctx,
            ):
                env_rate("THROTTLE_RATE_TOKEN", "5/min")
            mensagem = str(ctx.exception)
            self.assertIn("THROTTLE_RATE_TOKEN", mensagem)
            self.assertNotIn(valor, mensagem)

    def test_env_origins_vazio_retorna_lista_vazia(self):
        for ambiente in ({}, {"CORS_ALLOWED_ORIGINS": ""}, {"CORS_ALLOWED_ORIGINS": " , "}):
            with self.subTest(ambiente=ambiente), mock.patch.dict(os.environ, ambiente, clear=True):
                self.assertEqual(env_origins(), [])

    def test_env_origins_aceita_lista_valida(self):
        valor = "https://app.lacrei.org,http://localhost:3000"
        with mock.patch.dict(os.environ, {"CORS_ALLOWED_ORIGINS": valor}, clear=True):
            self.assertEqual(env_origins(), ["https://app.lacrei.org", "http://localhost:3000"])

    def test_env_origins_recusa_asterisco_sozinho_ou_na_lista(self):
        for valor in ("*", "https://app.lacrei.org,*", "https://*.lacrei.org"):
            with (
                self.subTest(valor=valor),
                mock.patch.dict(os.environ, {"CORS_ALLOWED_ORIGINS": valor}, clear=True),
                self.assertRaises(ImproperlyConfigured) as ctx,
            ):
                env_origins()
            self.assertEqual(
                str(ctx.exception), "CORS_ALLOWED_ORIGINS não aceita '*'. Liste as origens."
            )

    def test_env_origins_recusa_sem_esquema_com_barra_final_com_caminho_query_ou_fragmento(self):
        invalidas = (
            "app.lacrei.org",
            "ftp://app.lacrei.org",
            "https://app.lacrei.org/",
            "https://app.lacrei.org/app",
            "https://app.lacrei.org?x=1",
            "https://app.lacrei.org?",
            "https://app.lacrei.org#topo",
            "https://pessoa@app.lacrei.org",
            "https://",
        )
        for valor in invalidas:
            with (
                self.subTest(valor=valor),
                mock.patch.dict(os.environ, {"CORS_ALLOWED_ORIGINS": valor}, clear=True),
                self.assertRaises(ImproperlyConfigured) as ctx,
            ):
                env_origins()
            self.assertIn(f"origem inválida: '{valor}'", str(ctx.exception))


class EnvIntFaixaTests(APITestCase):
    """Inteiro em faixa fechada (spec 006, R4: percentual da divisão)."""

    def test_env_int_faixa_usa_padrao_quando_ausente_ou_vazio(self):
        for ambiente in ({}, {"X": ""}, {"X": "   "}):
            with self.subTest(ambiente=ambiente), mock.patch.dict(os.environ, ambiente, clear=True):
                self.assertEqual(env_int_faixa("X", 80, minimo=1, maximo=99), 80)

    def test_env_int_faixa_aceita_os_limites(self):
        for valor, esperado in (("1", 1), ("99", 99), (" 50 ", 50)):
            with self.subTest(valor=valor), mock.patch.dict(os.environ, {"X": valor}, clear=True):
                self.assertEqual(env_int_faixa("X", 80, minimo=1, maximo=99), esperado)

    def test_env_int_faixa_recusa_fora_da_faixa_e_texto_sem_repetir_valor(self):
        for valor in ("0", "100", "-7", "abc", "12.5"):
            with (
                self.subTest(valor=valor),
                mock.patch.dict(os.environ, {"X": valor}, clear=True),
                self.assertRaises(ImproperlyConfigured) as ctx,
            ):
                env_int_faixa("X", 80, minimo=1, maximo=99)
            self.assertEqual(str(ctx.exception), "X deve ser um número inteiro de 1 a 99.")


class SettingsPorAmbienteTests(APITestCase):
    """Importa os módulos de settings no próprio processo, com ambiente controlado."""

    def _importar(self, modulo: str, ambiente: dict[str, str]):
        return importar_settings(self, modulo, ambiente)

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
            "Variáveis de ambiente obrigatórias ausentes: APP_ENV, DATABASE_URL, "
            "DJANGO_ALLOWED_HOSTS, DJANGO_SECRET_KEY",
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


class VersaoTests(APITestCase):
    """Ordem do `version` do health (spec 005, R8): APP_VERSION, RENDER_GIT_COMMIT, dev."""

    def _versao(self, ambiente: dict[str, str]) -> str:
        return importar_settings(self, "config.settings.base", ambiente).APP_VERSION

    def test_versao_usa_app_version_quando_definida(self):
        versao = self._versao({"APP_VERSION": "sha-da-ci", "RENDER_GIT_COMMIT": "sha-do-render"})
        self.assertEqual(versao, "sha-da-ci")

    def test_versao_usa_render_git_commit_sem_app_version(self):
        casos = {"ausente": {}, "vazia": {"APP_VERSION": ""}}
        for nome, ambiente in casos.items():
            with self.subTest(nome):
                versao = self._versao({**ambiente, "RENDER_GIT_COMMIT": "sha-do-render"})
                self.assertEqual(versao, "sha-do-render")

    def test_versao_e_dev_sem_app_version_nem_render_git_commit(self):
        self.assertEqual(self._versao({}), "dev")
        self.assertEqual(self._versao({"APP_VERSION": "", "RENDER_GIT_COMMIT": ""}), "dev")

    def test_dockerfile_nao_fixa_versao_dev(self):
        dockerfile = Path(settings.BASE_DIR) / "Dockerfile"
        linhas = [linha.strip() for linha in dockerfile.read_text(encoding="utf-8").splitlines()]
        self.assertIn("ARG APP_VERSION=", linhas)
        self.assertNotIn("ARG APP_VERSION=dev", linhas)


TABELA_DE_CACHE_DO_TESTE = "cache_limites_teste"
SENHA_CERTA = "senha-certa-1234"
CHAVE_DO_LIMITE_DE_ACESSO = "throttle_auth_token_127.0.0.1"


class CacheDeProducaoTests(EnvelopeAssertionsMixin, APITestCase):
    """Limites contados no PostgreSQL em produção (spec 005: FR-007, M-007, R6)."""

    def test_producao_usa_cache_em_banco_com_10000_entradas(self):
        modulo = importar_settings(self, "config.settings.production", PRODUCAO_COMPLETA)
        self.assertEqual(
            modulo.CACHES,
            {
                "default": {
                    "BACKEND": "django.core.cache.backends.db.DatabaseCache",
                    "LOCATION": "cache_limites",
                    "OPTIONS": {"MAX_ENTRIES": 10000, "CULL_FREQUENCY": 3},
                }
            },
        )

    def test_desenvolvimento_continua_com_cache_em_memoria(self):
        # importar_settings só recarrega base e production; development sai do cache de módulos
        # aqui para ser executado de novo com o ambiente do teste.
        original = sys.modules.pop("config.settings.development", None)
        self.addCleanup(sys.modules.pop, "config.settings.development", None)
        if original is not None:
            self.addCleanup(sys.modules.__setitem__, "config.settings.development", original)
        modulo = importar_settings(self, "config.settings.development", {})
        self.assertEqual(
            modulo.CACHES["default"]["BACKEND"], "django.core.cache.backends.locmem.LocMemCache"
        )


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": TABELA_DE_CACHE_DO_TESTE,
        }
    }
)
class LimitesNoCacheEmBancoTests(EnvelopeAssertionsMixin, APITestCase):
    """O banco de teste não tem a tabela de cache: cada teste a cria (armadilha 10 da 005)."""

    def setUp(self):
        super().setUp()
        call_command("createcachetable", verbosity=0)
        taxas = mock.patch.object(
            SimpleRateThrottle,
            "THROTTLE_RATES",
            {"anon": "100/min", "user": "100/min", "auth_token": "5/min"},
        )
        taxas.start()
        self.addCleanup(taxas.stop)
        get_user_model().objects.create_user(username="equipe-lacrei", password=SENHA_CERTA)

    def pedir_token_com_senha_errada(self):
        return self.client.post(
            "/api/v1/auth/token/",
            {"username": "equipe-lacrei", "password": "senha-errada-1234"},
            format="json",
        )

    def test_limite_de_token_conta_no_cache_em_banco(self):
        self.assertIsInstance(caches["default"], DatabaseCache)
        for _ in range(5):
            self.assertEqual(self.pedir_token_com_senha_errada().status_code, 401)
        self.assertEnvelope(self.pedir_token_com_senha_errada(), 429, "throttled")

    def test_contagem_fica_no_banco_e_vale_para_outra_instancia_do_cache(self):
        for _ in range(3):
            self.pedir_token_com_senha_errada()
        outra_instancia = DatabaseCache(TABELA_DE_CACHE_DO_TESTE, {})
        self.assertEqual(len(outra_instancia.get(CHAVE_DO_LIMITE_DE_ACESSO)), 3)
