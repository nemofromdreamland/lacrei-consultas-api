"""Regra de texto de entrada: SanitizedCharField e funções puras (FR-016, FR-018)."""

from rest_framework import serializers
from rest_framework.test import APITestCase

from apps.core.fields import SanitizedCharField
from apps.core.sanitizers import contem_controle, contem_html

MENSAGEM_CONTROLE = "Este campo não pode conter caracteres de controle."
MENSAGEM_HTML = "Este campo não pode conter HTML."


class TextoSerializer(serializers.Serializer):
    nome = SanitizedCharField(max_length=10)
    observacao = SanitizedCharField(max_length=50, multilinha=True, required=False)


def _validar(**dados) -> TextoSerializer:
    serializer = TextoSerializer(data=dados)
    serializer.is_valid()
    return serializer


class FuncoesPurasTests(APITestCase):
    def test_contem_html_recusa_exemplos_do_contrato(self):
        exemplos = (
            "<b>Ana</b>",
            "&lt;script&gt;",
            "<img src=x onerror=1",
            "<!-- x -->",
            "&#60;script&#62;",
            "&amp;lt;b&amp;gt;",
            "<!DOCTYPE html>",
            "</p>",
            "<?xml",
            "a <b",
        )
        for texto in exemplos:
            with self.subTest(texto=texto):
                self.assertTrue(contem_html(texto))

    def test_contem_html_aceita_comparacoes_e_emoji(self):
        for texto in ("a < b", "<3", "5 > 3", "👩‍⚕️ Ana", "Ana Souza", "R$ 5 & R$ 3"):
            with self.subTest(texto=texto):
                self.assertFalse(contem_html(texto))

    def test_contem_controle_conforme_modo(self):
        casos = (
            ("Ana\u0007", False, True),
            ("Ana\x00", True, True),
            ("Ana\x7f", True, True),
            ("linha 1\nlinha 2", False, True),
            ("linha 1\nlinha 2", True, False),
            ("a\tb\r\nc", True, False),
            ("👩‍⚕️ Ana", False, False),
            ("Ana Souza", False, False),
        )
        for texto, multilinha, esperado in casos:
            with self.subTest(texto=texto, multilinha=multilinha):
                self.assertEqual(contem_controle(texto, multilinha), esperado)


class SanitizedCharFieldTests(APITestCase):
    def test_remove_espacos_nas_pontas(self):
        serializer = _validar(nome="  Ana Souza  ")
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["nome"], "Ana Souza")

    def test_vazio_apos_remover_espacos_e_recusado(self):
        # Mensagem do próprio DRF em pt-BR (o texto exato é da tradução da biblioteca).
        erros = _validar(nome="   ").errors["nome"]
        self.assertEqual(len(erros), 1)
        self.assertEqual(erros[0].code, "blank")

    def test_recusa_caractere_de_controle(self):
        for texto in ("Ana\u0007", "Ana\x00", "A\x1bna"):
            with self.subTest(texto=texto):
                self.assertEqual(_validar(nome=texto).errors["nome"], [MENSAGEM_CONTROLE])

    def test_multilinha_aceita_quebra_de_linha_e_tabulacao(self):
        serializer = _validar(nome="Ana", observacao="linha 1\nlinha 2\r\n\tfim")
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["observacao"], "linha 1\nlinha 2\r\n\tfim")

    def test_uma_linha_recusa_quebra_de_linha(self):
        self.assertEqual(_validar(nome="Ana\nSouza").errors["nome"], [MENSAGEM_CONTROLE])

    def test_recusa_html_comum_codificado_e_incompleto(self):
        for texto in ("<b>Ana</b>", "&lt;b&gt;", "<script", "&amp;lt;i&amp;gt;"):
            with self.subTest(texto=texto):
                serializer = _validar(nome="Ana", observacao=texto)
                self.assertEqual(serializer.errors["observacao"], [MENSAGEM_HTML])

    def test_aceita_comparacoes_e_emoji_com_zwj(self):
        for texto in ("a < b", "<3", "5 > 3", "👩‍⚕️ Ana"):
            with self.subTest(texto=texto):
                serializer = _validar(nome=texto)
                self.assertTrue(serializer.is_valid(), serializer.errors)
                self.assertEqual(serializer.validated_data["nome"], texto)

    def test_recusa_acima_do_limite_com_mensagem_do_limite(self):
        erros = _validar(nome="a" * 11).errors["nome"]
        self.assertEqual(len(erros), 1)
        self.assertIn("10", erros[0])
        self.assertEqual(erros[0].code, "max_length")

    def test_limite_contado_depois_de_remover_espacos(self):
        serializer = _validar(nome="   " + "a" * 10 + "   ")
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["nome"], "a" * 10)

    def test_max_length_obrigatorio(self):
        for kwargs in ({}, {"max_length": None}):
            with self.subTest(kwargs=kwargs), self.assertRaises(TypeError) as ctx:
                SanitizedCharField(**kwargs)
            self.assertEqual(str(ctx.exception), "SanitizedCharField exige max_length.")

    def test_texto_recusado_nao_e_alterado_nem_aceito_em_parte(self):
        serializer = _validar(nome="  Ana<b>x</b>  ")
        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.validated_data, {})
        self.assertEqual(set(serializer.errors), {"nome"})
