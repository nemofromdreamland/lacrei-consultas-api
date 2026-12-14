"""Testes das regras de pagamento, sem HTTP (spec 006, data-model.md "Serviços")."""

from datetime import UTC, date, datetime
from decimal import Decimal

from django.test import SimpleTestCase

from apps.pagamentos.services import FUSO_VENCIMENTO, calcular_divisao, calcular_vencimento


def _sp(ano: int, mes: int, dia: int, hora: int = 10, minuto: int = 0) -> datetime:
    """Data e hora de Brasília."""
    return datetime(ano, mes, dia, hora, minuto, tzinfo=FUSO_VENCIMENTO)


class CalculoDaDivisaoTests(SimpleTestCase):
    def test_divisao_soma_o_valor_ao_centavo(self):
        # De R$ 10,00 a R$ 5.000,00 em passos de R$ 7,13, que geram fração de centavo.
        for centavos in [*range(1000, 500001, 713), 500000]:
            valor = Decimal(centavos).scaleb(-2)
            for percentual in (1, 33, 80, 99):
                with self.subTest(valor=valor, percentual=percentual):
                    profissional, lacrei = calcular_divisao(valor, percentual)
                    self.assertEqual(profissional + lacrei, valor)
                    self.assertIsInstance(profissional, Decimal)
                    self.assertIsInstance(lacrei, Decimal)
                    self.assertEqual(profissional.as_tuple().exponent, -2)
                    self.assertEqual(lacrei.as_tuple().exponent, -2)
                    self.assertGreaterEqual(lacrei, Decimal("0.00"))

    def test_divisao_arredonda_a_parte_profissional_para_baixo(self):
        self.assertEqual(
            calcular_divisao(Decimal("99.99"), 80), (Decimal("79.99"), Decimal("20.00"))
        )

    def test_divisao_com_valor_exato(self):
        self.assertEqual(
            calcular_divisao(Decimal("150.00"), 80), (Decimal("120.00"), Decimal("30.00"))
        )


class CalculoDoVencimentoTests(SimpleTestCase):
    def test_vencimento_tres_dias_depois_do_pedido(self):
        agora = _sp(2026, 12, 11)
        inicio = _sp(2026, 12, 20)
        self.assertEqual(calcular_vencimento(inicio, agora), date(2026, 12, 14))

    def test_vencimento_limitado_a_data_da_consulta(self):
        agora = _sp(2026, 12, 11)
        inicio = _sp(2026, 12, 12, hora=9)
        self.assertEqual(calcular_vencimento(inicio, agora), date(2026, 12, 12))

    def test_vencimento_no_mesmo_dia_quando_a_consulta_e_hoje(self):
        agora = _sp(2026, 12, 11, hora=8)
        inicio = _sp(2026, 12, 11, hora=18)
        self.assertEqual(calcular_vencimento(inicio, agora), date(2026, 12, 11))

    def test_vencimento_usa_o_fuso_de_sao_paulo(self):
        # 23:30 de Brasília em 11/12 = 02:30 UTC de 12/12: "hoje" ainda é 11/12.
        agora = datetime(2026, 12, 12, 2, 30, tzinfo=UTC)
        self.assertEqual(agora.astimezone(FUSO_VENCIMENTO).day, 11)
        inicio_longe = _sp(2026, 12, 30)
        self.assertEqual(calcular_vencimento(inicio_longe, agora), date(2026, 12, 14))
        # Consulta às 23:50 de Brasília em 11/12 (02:50 UTC de 12/12): vence em 11/12.
        inicio_hoje = datetime(2026, 12, 12, 2, 50, tzinfo=UTC)
        self.assertEqual(calcular_vencimento(inicio_hoje, agora), date(2026, 12, 11))
