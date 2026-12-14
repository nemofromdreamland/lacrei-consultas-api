"""Pedidos simultâneos de cobrança e de conta (FR-002, research.md R7, data-model.md).

APITransactionTestCase: cada thread usa a própria conexão e vê os commits da outra, como dois
workers reais. A conexão de cada thread é fechada no fim, senão o flush do teste trava
(armadilha 8). Nada de `sleep`: a ordem é forçada por `threading.Event` e `threading.Barrier`.
"""

import threading
from collections.abc import Callable
from unittest import mock

from django.db import connection
from rest_framework.test import APIClient, APITransactionTestCase

from apps.consultas.tests.utils import amanha_as, consulta_no_banco
from apps.pagamentos import services
from apps.pagamentos.gateway.mock import GatewayMock
from apps.pagamentos.models import Cobranca, ContaRecebimento
from apps.pagamentos.tests.utils import (
    CARTEIRA_TESTE,
    URL_COBRANCAS,
    URL_CONTAS,
    ClienteAutenticadoMixin,
    conta_no_banco,
    dados_cobranca,
)
from apps.profissionais.tests.utils import criar_no_banco

# Espera máxima de cada sincronização entre threads; só estoura se o código travar de verdade.
ESPERA_MAXIMA = 10


class ConcorrenciaPagamentosTests(ClienteAutenticadoMixin, APITransactionTestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()

    def ao_mesmo_tempo(self, pedidos: list[Callable[[APIClient], object]]) -> list[int | str]:
        barreira = threading.Barrier(len(pedidos))
        resultados: list[int | str] = []
        trava = threading.Lock()

        def executar(pedido: Callable[[APIClient], object]) -> None:
            try:
                cliente = APIClient()
                cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
                barreira.wait(timeout=ESPERA_MAXIMA)
                status = pedido(cliente).status_code
            except Exception as exc:  # registrado para o teste falhar com o tipo do erro
                status = type(exc).__name__
            finally:
                connection.close()
            with trava:
                resultados.append(status)

        threads = [threading.Thread(target=executar, args=(pedido,)) for pedido in pedidos]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=3 * ESPERA_MAXIMA)
        return resultados

    def test_dois_pedidos_ao_mesmo_tempo_para_a_mesma_consulta_um_201_e_um_409(self):
        conta_no_banco(self.profissional)
        consulta = consulta_no_banco(self.profissional)
        segunda_chegou = threading.Event()
        chegadas = []
        trava_chegadas = threading.Lock()
        travar_consulta = services._travar_consulta
        criar_cobranca = GatewayMock.criar_cobranca

        def chegar_na_trava(consulta_id):
            # A 2ª thread a chegar libera o gateway da 1ª e segue para a trava do banco, onde
            # espera o commit da 1ª.
            with trava_chegadas:
                chegadas.append(consulta_id)
                if len(chegadas) == 2:
                    segunda_chegou.set()
            return travar_consulta(consulta_id)

        def criar_depois_da_segunda(gateway, pedido):
            # A 1ª thread segura a trava da consulta até a 2ª chegar a ela.
            if not segunda_chegou.wait(timeout=ESPERA_MAXIMA):
                raise AssertionError("A segunda thread não chegou à trava.")
            return criar_cobranca(gateway, pedido)

        corpo = dados_cobranca(consulta)
        pedidos = [lambda cliente: cliente.post(URL_COBRANCAS, corpo, format="json")] * 2
        with (
            mock.patch.object(services, "_travar_consulta", side_effect=chegar_na_trava),
            mock.patch.object(
                GatewayMock, "criar_cobranca", autospec=True, side_effect=criar_depois_da_segunda
            ) as duble,
        ):
            resultados = self.ao_mesmo_tempo(pedidos)

        self.assertCountEqual(resultados, [201, 409])
        self.assertEqual(duble.call_count, 1)
        self.assertEqual(Cobranca.objects.filter(consulta=consulta).count(), 1)

    def test_duas_contas_ao_mesmo_tempo_para_a_mesma_pessoa_profissional_um_201_e_um_409(self):
        corpo = {"profissional": str(self.profissional.pk), "carteira": str(CARTEIRA_TESTE)}
        pedidos = [lambda cliente: cliente.post(URL_CONTAS, corpo, format="json")] * 2

        self.assertCountEqual(self.ao_mesmo_tempo(pedidos), [201, 409])
        self.assertEqual(ContaRecebimento.objects.filter(profissional=self.profissional).count(), 1)

    def test_pedidos_para_consultas_diferentes_nao_se_bloqueiam(self):
        conta_no_banco(self.profissional)
        consultas = [
            consulta_no_banco(self.profissional, inicio=amanha_as(10)),
            consulta_no_banco(self.profissional, inicio=amanha_as(14)),
        ]
        # As duas threads só passam do gateway quando ambas estão dentro dele, cada uma com a
        # trava da própria consulta: se uma esperasse a outra, a barreira estouraria (500).
        dentro_do_gateway = threading.Barrier(2)
        criar_cobranca = GatewayMock.criar_cobranca

        def criar_com_a_outra_em_andamento(gateway, pedido):
            dentro_do_gateway.wait(timeout=ESPERA_MAXIMA)
            return criar_cobranca(gateway, pedido)

        pedidos = [
            lambda cliente, consulta=consulta: cliente.post(
                URL_COBRANCAS, dados_cobranca(consulta), format="json"
            )
            for consulta in consultas
        ]
        with mock.patch.object(
            GatewayMock, "criar_cobranca", autospec=True, side_effect=criar_com_a_outra_em_andamento
        ):
            resultados = self.ao_mesmo_tempo(pedidos)

        self.assertEqual(resultados, [201, 201])
        self.assertEqual(Cobranca.objects.filter(consulta__in=consultas).count(), 2)
