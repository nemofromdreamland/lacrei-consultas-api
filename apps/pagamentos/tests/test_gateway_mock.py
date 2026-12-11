"""Gateway mock: sem estado, sem rede e com as respostas da porta (R2, FR-022, FR-025)."""

import dataclasses
import os
import socket
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase

from apps.pagamentos.gateway import obter_gateway
from apps.pagamentos.gateway.mock import GatewayMock
from apps.pagamentos.gateway.porta import CobrancaRemota, GatewayRecusou, PedidoCobranca
from apps.pagamentos.tests.utils import CARTEIRA_TESTE, CPFS_VALIDOS


def pedido(**sobrescritos) -> PedidoCobranca:
    dados = {
        "cliente_id": "cus_mock_000000000001",
        "forma": "pix",
        "valor": Decimal("150.00"),
        "vencimento": date.today() + timedelta(days=3),
        "referencia": "referencia-de-teste.1",
        "carteira": CARTEIRA_TESTE,
        "valor_profissional": Decimal("120.00"),
    }
    dados.update(sobrescritos)
    return PedidoCobranca(**dados)


def _rede_proibida(*args, **kwargs):
    raise AssertionError("O gateway mock tentou abrir uma conexão de rede.")


class GatewayMockTests(SimpleTestCase):
    def setUp(self):
        self.gateway = GatewayMock()

    def test_criar_cliente_devolve_id_de_mock_novo_a_cada_chamada(self):
        primeiro = self.gateway.criar_cliente("Pessoa Pagadora", CPFS_VALIDOS[0])
        segundo = self.gateway.criar_cliente("Pessoa Pagadora", CPFS_VALIDOS[0])

        self.assertRegex(primeiro, r"^cus_mock_[0-9a-f]{12}$")
        self.assertRegex(segundo, r"^cus_mock_[0-9a-f]{12}$")
        self.assertNotEqual(primeiro, segundo)
        self.assertNotIn(CPFS_VALIDOS[0], primeiro)

    def test_criar_cobranca_devolve_pendente_com_link_em_dominio_reservado(self):
        for forma in ("pix", "boleto"):
            with self.subTest(forma=forma):
                cobranca = self.gateway.criar_cobranca(pedido(forma=forma))

                self.assertRegex(cobranca.id, r"^pay_mock_[0-9a-f]{12}$")
                self.assertEqual(cobranca.situacao_asaas, "PENDING")
                self.assertEqual(cobranca.link, f"https://pagamento.mock.invalid/i/{cobranca.id}")
                self.assertFalse(cobranca.removida)

    def test_buscar_por_referencia_devolve_none(self):
        self.gateway.criar_cobranca(pedido())

        self.assertIsNone(self.gateway.buscar_cobranca_por_referencia("referencia-de-teste.1"))

    def test_cancelar_confirma_sem_erro(self):
        self.assertIsNone(self.gateway.cancelar_cobranca("pay_mock_inexistente"))

    def test_mock_recusa_forma_ou_divisao_invalida(self):
        casos = {
            "cartão": pedido(forma="credit_card"),
            "parte igual ao valor": pedido(valor_profissional=Decimal("150.00")),
            "parte maior que o valor": pedido(valor_profissional=Decimal("150.01")),
        }
        for nome, invalido in casos.items():
            with self.subTest(nome), self.assertRaises(GatewayRecusou) as erro:
                self.gateway.criar_cobranca(invalido)
            self.assertEqual(erro.exception.status, 400)

    def test_mock_nao_abre_conexao(self):
        with (
            mock.patch.object(socket, "create_connection", _rede_proibida),
            mock.patch.object(socket.socket, "connect", _rede_proibida),
        ):
            cliente = self.gateway.criar_cliente("Pessoa Pagadora", CPFS_VALIDOS[0])
            cobranca = self.gateway.criar_cobranca(pedido(cliente_id=cliente))
            self.gateway.buscar_cobranca_por_referencia("referencia-de-teste.1")
            self.gateway.cancelar_cobranca(cobranca.id)

    def test_obter_gateway_devolve_mock_nas_settings_de_teste(self):
        # As settings de teste fixam o mock; a variável do ambiente não muda isso.
        with mock.patch.dict(os.environ, {"ASAAS_AMBIENTE": "sandbox"}):
            self.assertIsInstance(obter_gateway(), GatewayMock)

    def test_pedido_e_cobranca_remota_sao_imutaveis(self):
        objetos = {
            "pedido": (pedido(), "valor", Decimal("1.00")),
            "cobrança remota": (
                CobrancaRemota(id="pay", situacao_asaas="PENDING", link=""),
                "id",
                "x",
            ),
        }
        for nome, (objeto, campo, valor) in objetos.items():
            with self.subTest(nome), self.assertRaises(dataclasses.FrozenInstanceError):
                setattr(objeto, campo, valor)
