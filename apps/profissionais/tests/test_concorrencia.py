"""Pedidos simultâneos de criação com o mesmo dado único (US5-AS5, SC-006).

APITransactionTestCase: cada thread usa a própria conexão e vê os commits da outra, como dois
workers reais. A conexão de cada thread é fechada no fim, senão o flush do teste trava.
"""

import threading

from django.contrib.auth import get_user_model
from django.db import connection
from rest_framework.test import APIClient, APITransactionTestCase

from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import SENHA_DE_TESTE, dados_validos

URL_LISTA = "/api/v1/profissionais/"


class ConcorrenciaTests(APITransactionTestCase):
    def setUp(self):
        get_user_model().objects.create_user(username="equipe-corrida", password=SENHA_DE_TESTE)
        resposta = self.client.post(
            "/api/v1/auth/token/",
            {"username": "equipe-corrida", "password": SENHA_DE_TESTE},
            format="json",
        )
        self.access = resposta.json()["access"]

    def criar_ao_mesmo_tempo(self, corpos: list[dict]) -> list[int]:
        barreira = threading.Barrier(len(corpos))
        resultados: list[int | str] = []
        trava = threading.Lock()

        def pedir(corpo: dict) -> None:
            try:
                cliente = APIClient()
                cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
                barreira.wait(timeout=10)
                status = cliente.post(URL_LISTA, corpo, format="json").status_code
            except Exception as exc:  # registrado para o teste falhar com o tipo do erro
                status = type(exc).__name__
            finally:
                connection.close()
            with trava:
                resultados.append(status)

        threads = [threading.Thread(target=pedir, args=(corpo,)) for corpo in corpos]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
        return resultados

    def test_dois_pedidos_simultaneos_com_o_mesmo_registro_criam_um_so_cadastro(self):
        corpos = [
            dados_validos(registro_profissional="CRP 06/99999"),
            dados_validos(registro_profissional="crp06/99999"),
        ]
        self.assertCountEqual(self.criar_ao_mesmo_tempo(corpos), [201, 409])
        self.assertEqual(Profissional.objects.count(), 1)

    def test_dois_pedidos_simultaneos_com_o_mesmo_email_criam_um_so_cadastro(self):
        corpos = [
            dados_validos(email="corrida@exemplo.org"),
            dados_validos(email="CORRIDA@exemplo.org"),
        ]
        self.assertCountEqual(self.criar_ao_mesmo_tempo(corpos), [201, 409])
        self.assertEqual(Profissional.objects.count(), 1)
