"""Pedidos simultâneos de verdade (US2-AS5, US6-AS3, FR-008, FR-016, SC-004, SC-005, R2).

APITransactionTestCase: cada thread usa a própria conexão e vê os commits da outra, como dois
workers reais. A conexão de cada thread é fechada no fim, senão o flush do teste trava.
"""

import threading
from collections.abc import Callable

from django.contrib.auth import get_user_model
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient, APITransactionTestCase

from apps.consultas.models import Consulta
from apps.consultas.tests.utils import URL_LISTA, amanha_as, dados_validos
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import SENHA_DE_TESTE, criar_no_banco

URL_PROFISSIONAIS = "/api/v1/profissionais/"


class ConcorrenciaConsultasTests(APITransactionTestCase):
    def setUp(self):
        get_user_model().objects.create_user(
            username="equipe-corrida-consultas", password=SENHA_DE_TESTE
        )
        resposta = self.client.post(
            "/api/v1/auth/token/",
            {"username": "equipe-corrida-consultas", "password": SENHA_DE_TESTE},
            format="json",
        )
        self.access = resposta.json()["access"]
        self.profissional = criar_no_banco()

    def ao_mesmo_tempo(self, pedidos: list[Callable[[APIClient], object]]) -> list[int | str]:
        barreira = threading.Barrier(len(pedidos))
        resultados: list[int | str] = []
        trava = threading.Lock()

        def executar(pedido: Callable[[APIClient], object]) -> None:
            try:
                cliente = APIClient()
                cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
                barreira.wait(timeout=10)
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
            thread.join(timeout=30)
        return resultados

    def test_dois_agendamentos_simultaneos_sobrepostos_criam_uma_so_consulta(self):
        corpos = [
            dados_validos(self.profissional, inicio=amanha_as(10).isoformat()),
            dados_validos(self.profissional, inicio=amanha_as(10, 30).isoformat()),
        ]
        pedidos = [
            lambda cliente, corpo=corpo: cliente.post(URL_LISTA, corpo, format="json")
            for corpo in corpos
        ]
        self.assertCountEqual(self.ao_mesmo_tempo(pedidos), [201, 409])
        self.assertEqual(Consulta.objects.count(), 1)

    def test_agendamento_e_exclusao_simultaneos_nao_deixam_consulta_em_cadastro_inativo(self):
        corpo = dados_validos(self.profissional)
        pedidos = [
            lambda cliente: cliente.post(URL_LISTA, corpo, format="json"),
            lambda cliente: cliente.delete(f"{URL_PROFISSIONAIS}{self.profissional.pk}/"),
        ]
        resultados = self.ao_mesmo_tempo(pedidos)
        # Agendamento venceu: [201, 409]; exclusão venceu: [400, 204]. Nunca 500.
        self.assertIn(sorted(map(str, resultados)), (["201", "409"], ["204", "400"]))
        futuras = Consulta.objects.filter(situacao="agendada", fim__gt=timezone.now()).count()
        ativo = Profissional.objects.get(pk=self.profissional.pk).ativo
        self.assertEqual((ativo, futuras), (True, 1) if 201 in resultados else (False, 0))
