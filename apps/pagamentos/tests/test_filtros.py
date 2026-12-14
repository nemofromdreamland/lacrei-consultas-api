"""Serializers de filtro das listas de contas e cobranças (FR-033; contracts/cobrancas.md)."""

import uuid

from django.test import SimpleTestCase

from apps.pagamentos.filtros import (
    MENSAGEM_SITUACAO_INVALIDA,
    MENSAGEM_UUID_INVALIDO,
    FiltrosCobrancasSerializer,
    FiltrosContasSerializer,
)


class FiltrosTests(SimpleTestCase):
    def test_filtros_aceitam_uuid_e_situacao_valida(self):
        identificador = uuid.uuid4()
        contas = FiltrosContasSerializer(data={"profissional": str(identificador)})
        self.assertTrue(contas.is_valid(), contas.errors)
        self.assertEqual(contas.validated_data, {"profissional": identificador})
        for situacao in ("pendente", "paga", "vencida", "cancelada", "estornada"):
            with self.subTest(situacao=situacao):
                cobrancas = FiltrosCobrancasSerializer(
                    data={"consulta": str(identificador), "situacao": situacao}
                )
                self.assertTrue(cobrancas.is_valid(), cobrancas.errors)
                self.assertEqual(
                    cobrancas.validated_data, {"consulta": identificador, "situacao": situacao}
                )

    def test_uuid_invalido_e_situacao_fora_da_lista_sao_recusados(self):
        self.assertEqual(
            MENSAGEM_SITUACAO_INVALIDA,
            "Situação inválida. Use pendente, paga, vencida, cancelada ou estornada.",
        )
        casos = (
            (
                FiltrosContasSerializer,
                {"profissional": "abc"},
                "profissional",
                MENSAGEM_UUID_INVALIDO,
            ),
            (FiltrosCobrancasSerializer, {"consulta": "123"}, "consulta", MENSAGEM_UUID_INVALIDO),
            (
                FiltrosCobrancasSerializer,
                {"situacao": "PAGA"},
                "situacao",
                MENSAGEM_SITUACAO_INVALIDA,
            ),
            (
                FiltrosCobrancasSerializer,
                {"situacao": "ativa"},
                "situacao",
                MENSAGEM_SITUACAO_INVALIDA,
            ),
        )
        for classe, dados, campo, mensagem in casos:
            with self.subTest(dados=dados):
                filtros = classe(data=dados)
                self.assertFalse(filtros.is_valid())
                self.assertEqual(filtros.errors, {campo: [mensagem]})
