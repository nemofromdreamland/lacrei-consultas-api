"""Modelos e restrições do banco da app pagamentos (data-model.md)."""

import uuid
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from apps.consultas.tests.utils import consulta_no_banco
from apps.pagamentos.models import Cobranca, ContaRecebimento
from apps.pagamentos.tests.utils import cobranca_no_banco, conta_no_banco


class ModeloCobrancaTests(TestCase):
    def test_ids_sao_uuid_gerados(self):
        conta = conta_no_banco()
        cobranca = cobranca_no_banco()

        self.assertIsInstance(conta.id, uuid.UUID)
        self.assertIsInstance(cobranca.id, uuid.UUID)
        self.assertEqual(conta.id.version, 4)
        self.assertEqual(cobranca.id.version, 4)

    def test_cobranca_nova_e_pendente(self):
        consulta = consulta_no_banco()

        cobranca = Cobranca.objects.create(
            consulta=consulta,
            referencia=f"{consulta.pk}.1",
            valor=Decimal("150.00"),
            forma_pagamento="pix",
            percentual_profissional=80,
            valor_profissional=Decimal("120.00"),
            valor_lacrei=Decimal("30.00"),
            carteira_profissional=uuid.uuid4(),
            vencimento=consulta.inicio.date(),
            link_pagamento="https://pagamento.mock.invalid/i/pay_novo",
            asaas_id="pay_novo",
            asaas_cliente_id="cus_novo",
        )

        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "pendente")
        self.assertIsNone(cobranca.data_pagamento)

    def test_banco_recusa_segunda_cobranca_pendente_ou_paga_da_mesma_consulta(self):
        for situacao_existente in ("pendente", "paga"):
            for situacao_nova in ("pendente", "paga"):
                with self.subTest(existente=situacao_existente, nova=situacao_nova):
                    consulta = consulta_no_banco()
                    cobranca_no_banco(consulta, situacao=situacao_existente)

                    with self.assertRaises(IntegrityError), transaction.atomic():
                        cobranca_no_banco(consulta, situacao=situacao_nova)

    def test_banco_aceita_nova_cobranca_depois_de_vencida_cancelada_ou_estornada(self):
        for situacao in ("vencida", "cancelada", "estornada"):
            with self.subTest(situacao=situacao):
                consulta = consulta_no_banco()
                cobranca_no_banco(consulta, situacao=situacao)

                nova = cobranca_no_banco(consulta)

                self.assertEqual(Cobranca.objects.filter(consulta=consulta).count(), 2)
                self.assertEqual(nova.situacao, "pendente")

    def test_banco_recusa_partes_que_nao_somam_o_valor(self):
        casos = {
            "faltando um centavo": (Decimal("120.00"), Decimal("29.99")),
            "sobrando um centavo": (Decimal("120.01"), Decimal("30.00")),
        }
        for nome, (profissional, lacrei) in casos.items():
            with self.subTest(nome), self.assertRaises(IntegrityError), transaction.atomic():
                cobranca_no_banco(valor_profissional=profissional, valor_lacrei=lacrei)

    def test_banco_recusa_percentual_fora_de_1_a_99(self):
        for percentual in (0, 100):
            with (
                self.subTest(percentual=percentual),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                cobranca_no_banco(percentual=percentual)

    def test_banco_recusa_valor_zero_ou_parte_negativa(self):
        casos = {
            "valor zero": (Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
            "parte da pessoa profissional negativa": (
                Decimal("10.00"),
                Decimal("-1.00"),
                Decimal("11.00"),
            ),
            "parte da Lacrei negativa": (Decimal("10.00"), Decimal("11.00"), Decimal("-1.00")),
        }
        for nome, (valor, profissional, lacrei) in casos.items():
            with self.subTest(nome), self.assertRaises(IntegrityError), transaction.atomic():
                cobranca_no_banco(valor=valor, valor_profissional=profissional, valor_lacrei=lacrei)

    def test_banco_recusa_referencia_ou_asaas_id_repetidos(self):
        existente = cobranca_no_banco()
        for campo in ("referencia", "asaas_id"):
            with self.subTest(campo=campo), self.assertRaises(IntegrityError), transaction.atomic():
                cobranca_no_banco(**{campo: getattr(existente, campo)})

    def test_banco_recusa_segunda_conta_da_mesma_pessoa_profissional(self):
        conta = conta_no_banco()

        with self.assertRaises(IntegrityError), transaction.atomic():
            conta_no_banco(conta.profissional, carteira=uuid.uuid4())

    def test_banco_recusa_apagar_consulta_com_cobranca(self):
        cobranca = cobranca_no_banco()

        with self.assertRaises(ProtectedError):
            cobranca.consulta.delete()

    def test_banco_recusa_apagar_profissional_com_conta(self):
        conta = conta_no_banco()

        with self.assertRaises(ProtectedError):
            conta.profissional.delete()

    def test_str_nao_contem_dados_da_pessoa(self):
        conta = conta_no_banco()
        cobranca = cobranca_no_banco()

        self.assertEqual(str(conta), str(conta.id))
        self.assertEqual(str(cobranca), str(cobranca.id))

    def test_nenhum_campo_guarda_documento(self):
        for modelo in (ContaRecebimento, Cobranca):
            for campo in modelo._meta.get_fields():
                with self.subTest(modelo=modelo.__name__, campo=campo.name):
                    nome = campo.name.lower()
                    for proibido in ("cpf", "cnpj", "documento"):
                        self.assertNotIn(proibido, nome)
