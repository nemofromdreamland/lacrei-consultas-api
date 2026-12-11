"""Variáveis de pagamento lidas na carga das settings (spec 006, research.md R4).

As settings são importadas do zero com ambiente controlado (armadilha 10 do tasks.md), nunca
conferidas com override_settings.
"""

import sys
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from apps.core.tests.test_configuracao import PRODUCAO_COMPLETA
from apps.core.tests.utils import importar_settings

BASE = "config.settings.base"
CHAVE_FICTICIA = "$aact_chave_ficticia_de_teste"
# O helper do core recarrega só base e production; as settings de teste herdam de development.
MODULOS_DE_TESTE = ("config.settings.test", "config.settings.development")


class ConfiguracaoDePagamentosTests(SimpleTestCase):
    def _importar(self, modulo: str, ambiente: dict[str, str]):
        return importar_settings(self, modulo, ambiente)

    def _importar_settings_de_teste(self, ambiente: dict[str, str]):
        originais = {nome: sys.modules.get(nome) for nome in MODULOS_DE_TESTE}

        def restaurar() -> None:
            for nome, original in originais.items():
                if original is None:
                    sys.modules.pop(nome, None)
                else:
                    sys.modules[nome] = original

        self.addCleanup(restaurar)
        for nome in MODULOS_DE_TESTE:
            sys.modules.pop(nome, None)
        return self._importar("config.settings.test", ambiente)

    def test_ambiente_padrao_e_mock_sem_variaveis(self):
        modulo = self._importar(BASE, {})
        self.assertEqual(modulo.ASAAS_AMBIENTE, "mock")
        self.assertEqual(modulo.ASAAS_API_KEY, "")
        self.assertEqual(modulo.ASAAS_WEBHOOK_TOKEN, "")

    def test_ambiente_vazio_vale_mock(self):
        for valor in ("", "   "):
            with self.subTest(valor=valor):
                modulo = self._importar(BASE, {"ASAAS_AMBIENTE": valor})
                self.assertEqual(modulo.ASAAS_AMBIENTE, "mock")

    def test_ambiente_invalido_falha_listando_valores_aceitos(self):
        for valor in ("producao", "production", "MOCK"):
            with self.subTest(valor=valor), self.assertRaises(ImproperlyConfigured) as ctx:
                self._importar(BASE, {"ASAAS_AMBIENTE": valor})
            self.assertEqual(
                str(ctx.exception), "ASAAS_AMBIENTE inválido. Valores aceitos: mock, sandbox."
            )

    def test_sandbox_sem_chave_falha_nomeando_asaas_api_key(self):
        for ambiente in (
            {"ASAAS_AMBIENTE": "sandbox"},
            {"ASAAS_AMBIENTE": "sandbox", "ASAAS_API_KEY": "   "},
        ):
            with self.subTest(ambiente=ambiente), self.assertRaises(ImproperlyConfigured) as ctx:
                self._importar(BASE, ambiente)
            self.assertEqual(
                str(ctx.exception), "Variáveis de ambiente obrigatórias ausentes: ASAAS_API_KEY"
            )

    def test_sandbox_com_chave_sobe(self):
        modulo = self._importar(
            BASE, {"ASAAS_AMBIENTE": "sandbox", "ASAAS_API_KEY": f" {CHAVE_FICTICIA} "}
        )
        self.assertEqual(modulo.ASAAS_AMBIENTE, "sandbox")
        self.assertEqual(modulo.ASAAS_API_KEY, CHAVE_FICTICIA)

    def test_mock_ignora_chave_ausente(self):
        modulo = self._importar(BASE, {"ASAAS_AMBIENTE": "mock"})
        self.assertEqual(modulo.ASAAS_AMBIENTE, "mock")
        self.assertEqual(modulo.ASAAS_API_KEY, "")

    def test_token_do_webhook_e_opcional(self):
        for ambiente in ({}, {"ASAAS_WEBHOOK_TOKEN": ""}, {"ASAAS_WEBHOOK_TOKEN": "  "}):
            with self.subTest(ambiente=ambiente):
                modulo = self._importar(BASE, ambiente)
                self.assertEqual(modulo.ASAAS_WEBHOOK_TOKEN, "")

    def test_token_curto_longo_ou_com_espaco_falha_sem_repetir_valor(self):
        for valor in ("c" * 31, "l" * 256, "e" * 20 + " " + "e" * 20, "t" * 20 + "\t" + "t" * 20):
            with (
                self.subTest(tamanho=len(valor)),
                self.assertRaises(ImproperlyConfigured) as ctx,
            ):
                self._importar(BASE, {"ASAAS_WEBHOOK_TOKEN": valor})
            mensagem = str(ctx.exception)
            self.assertEqual(
                mensagem, "ASAAS_WEBHOOK_TOKEN deve ter de 32 a 255 caracteres, sem espaços."
            )
            self.assertNotIn(valor.strip()[:20], mensagem)

    def test_token_de_32_e_255_caracteres_sobe(self):
        for tamanho in (32, 255):
            with self.subTest(tamanho=tamanho):
                modulo = self._importar(BASE, {"ASAAS_WEBHOOK_TOKEN": "k" * tamanho})
                self.assertEqual(modulo.ASAAS_WEBHOOK_TOKEN, "k" * tamanho)

    def test_percentual_padrao_e_80(self):
        modulo = self._importar(BASE, {})
        self.assertEqual(modulo.PAGAMENTOS_PERCENTUAL_PROFISSIONAL, 80)

    def test_percentual_fora_de_1_a_99_falha_nomeando_a_variavel(self):
        for valor in ("0", "100", "abc"):
            with self.subTest(valor=valor), self.assertRaises(ImproperlyConfigured) as ctx:
                self._importar(BASE, {"PAGAMENTOS_PERCENTUAL_PROFISSIONAL": valor})
            self.assertEqual(
                str(ctx.exception),
                "PAGAMENTOS_PERCENTUAL_PROFISSIONAL deve ser um número inteiro de 1 a 99.",
            )

    def test_settings_de_producao_sobem_sem_nenhuma_variavel_nova(self):
        modulo = self._importar("config.settings.production", dict(PRODUCAO_COMPLETA))
        self.assertEqual(modulo.ASAAS_AMBIENTE, "mock")
        self.assertEqual(modulo.ASAAS_API_KEY, "")
        self.assertEqual(modulo.ASAAS_WEBHOOK_TOKEN, "")
        self.assertEqual(modulo.PAGAMENTOS_PERCENTUAL_PROFISSIONAL, 80)

    def test_settings_de_teste_fixam_o_mock_mesmo_com_sandbox_no_ambiente(self):
        modulo = self._importar_settings_de_teste(
            {"ASAAS_AMBIENTE": "sandbox", "ASAAS_API_KEY": "chave-ficticia"}
        )
        self.assertEqual(modulo.ASAAS_AMBIENTE, "mock")
        self.assertEqual(modulo.ASAAS_API_KEY, "")

    def test_settings_de_teste_tem_token_do_webhook_valido(self):
        modulo = self._importar_settings_de_teste({})
        token = modulo.ASAAS_WEBHOOK_TOKEN
        self.assertTrue(32 <= len(token) <= 255)
        self.assertFalse(any(caractere.isspace() for caractere in token))

    def test_env_example_documenta_as_variaveis_de_pagamento_sem_valor_real(self):
        texto = (Path(settings.BASE_DIR) / ".env.example").read_text(encoding="utf-8")
        for nome in (
            "ASAAS_AMBIENTE",
            "ASAAS_API_KEY",
            "ASAAS_WEBHOOK_TOKEN",
            "PAGAMENTOS_PERCENTUAL_PROFISSIONAL",
        ):
            with self.subTest(nome=nome):
                self.assertIn(f"# {nome}=", texto)
        for linha in texto.splitlines():
            ativa = linha.strip()
            if ativa.startswith("#"):
                continue
            with self.subTest(linha=ativa):
                self.assertFalse(ativa.startswith("ASAAS_API_KEY"))
                self.assertFalse(ativa.startswith("ASAAS_WEBHOOK_TOKEN"))
        self.assertNotIn("$aact", texto)
