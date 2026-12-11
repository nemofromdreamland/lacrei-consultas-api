"""Campo de CPF ou CNPJ que nunca é guardado nem repetido (FR-032, R10)."""

import re

from django.test import SimpleTestCase
from rest_framework import serializers

from apps.pagamentos.fields import MENSAGEM_CPF_CNPJ_INVALIDO, CpfCnpjField
from apps.pagamentos.tests.utils import CNPJS_VALIDOS, CPFS_VALIDOS

DIGITO_ERRADO = ("52998224724", "529.982.247-26", "11222333000182", "11.222.333/0001-80")
SEQUENCIA_REPETIDA = ("111.111.111-11", "00000000000000")
TAMANHO_ERRADO = ("5299822472", "529982247251", "1122233300018", "112223330001811")
CARACTERE_PROIBIDO = (
    "52998224725a",
    "529 982 247 25",
    " 52998224725",
    "52998224725\n",
    "52998\x0b224725",
    "5299822472٥",
)
TODAS_AS_RECUSAS = DIGITO_ERRADO + SEQUENCIA_REPETIDA + TAMANHO_ERRADO + CARACTERE_PROIBIDO


class _SerializerComDocumento(serializers.Serializer):
    cpf_cnpj_pagador = CpfCnpjField()


class CpfCnpjFieldTests(SimpleTestCase):
    def assert_recusa(self, valor):
        with self.assertRaises(serializers.ValidationError) as erro:
            CpfCnpjField().run_validation(valor)
        self.assertEqual(erro.exception.detail, [MENSAGEM_CPF_CNPJ_INVALIDO])
        return erro.exception

    def test_aceita_cpf_e_cnpj_validos_com_e_sem_pontuacao(self):
        for valor, esperado in (
            *((cpf, CPFS_VALIDOS[0]) for cpf in CPFS_VALIDOS),
            *((cnpj, CNPJS_VALIDOS[0]) for cnpj in CNPJS_VALIDOS),
        ):
            with self.subTest(valor=valor):
                self.assertEqual(CpfCnpjField().run_validation(valor), esperado)

    def test_recusa_digito_verificador_errado(self):
        for valor in DIGITO_ERRADO:
            with self.subTest(valor=valor):
                self.assert_recusa(valor)

    def test_recusa_sequencia_repetida(self):
        for valor in SEQUENCIA_REPETIDA:
            with self.subTest(valor=valor):
                self.assert_recusa(valor)

    def test_recusa_tamanho_diferente_de_11_e_14(self):
        for valor in (*TAMANHO_ERRADO, "", "5" * 19):
            with self.subTest(valor=valor):
                self.assert_recusa(valor)

    def test_recusa_letra_espaco_interno_e_caractere_de_controle(self):
        for valor in (*CARACTERE_PROIBIDO, 52998224725):
            with self.subTest(valor=repr(valor)):
                self.assert_recusa(valor)

    def test_mensagem_nunca_repete_o_valor(self):
        for valor in TODAS_AS_RECUSAS:
            with self.subTest(valor=repr(valor)):
                texto = str(self.assert_recusa(valor).detail)
                self.assertNotIn(valor, texto)
                self.assertNotIn(re.sub(r"[^0-9]", "", valor), texto)

    def test_campo_e_so_de_escrita(self):
        serializer = _SerializerComDocumento(data={"cpf_cnpj_pagador": CPFS_VALIDOS[1]})

        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["cpf_cnpj_pagador"], CPFS_VALIDOS[0])
        self.assertNotIn("cpf_cnpj_pagador", serializer.data)
        self.assertEqual(
            _SerializerComDocumento().to_representation({"cpf_cnpj_pagador": CPFS_VALIDOS[0]}),
            {},
        )
