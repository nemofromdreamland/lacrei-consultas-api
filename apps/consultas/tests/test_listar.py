"""GET /api/v1/consultas/ com paginação, ordem e busca por profissional (US3, FR-011 a FR-014)."""

import uuid
from datetime import timedelta

from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APITestCase

from apps.consultas.filtros import MENSAGEM_ORDEM_INVALIDA, MENSAGEM_PERIODO_INVALIDO
from apps.consultas.models import Consulta
from apps.consultas.tests.utils import URL_LISTA, amanha_as, consulta_no_banco
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


def criar_varias(
    quantidade: int, profissional: Profissional | None = None, dias: int = 1
) -> list[Consulta]:
    """`quantidade` consultas de 50 min, uma por hora a partir das 00:00 de daqui a `dias` dias."""
    profissional = profissional or criar_no_banco()
    base = amanha_as(0, dias=dias)
    consultas = []
    for indice in range(quantidade):
        inicio = base + timedelta(hours=indice)
        consultas.append(
            Consulta(
                profissional=profissional,
                inicio=inicio,
                fim=inicio + timedelta(minutes=50),
                nome_social_pessoa_atendida="Bruno Lima",
            )
        )
    return Consulta.objects.bulk_create(consultas)


class ListarConsultasTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def listar(self, **parametros):
        return self.client.get(URL_LISTA, parametros)

    def ids(self, response) -> list[str]:
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.json()["results"]]

    # Paginação

    def test_lista_paginada_com_20_por_pagina_e_total(self):
        criar_varias(25)
        corpo = self.listar().json()
        self.assertEqual(corpo["count"], 25)
        self.assertEqual(len(corpo["results"]), 20)
        self.assertIn("page=2", corpo["next"])
        self.assertIsNone(corpo["previous"])

    def test_lista_vazia_retorna_200_com_total_0(self):
        response = self.listar()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 0)
        self.assertEqual(response.json()["results"], [])

    def test_pagina_inexistente_retorna_404(self):
        criar_varias(3)
        for valor in ("999", "abc", "0"):
            with self.subTest(page=valor):
                self.assertEnvelope(self.listar(page=valor), 404, "not_found")

    def test_page_size_acima_de_100_vira_100(self):
        criar_varias(101)
        self.assertEqual(len(self.listar(page_size=500).json()["results"]), 100)

    # Ordem

    def test_ordem_padrao_e_por_inicio_crescente_com_desempate_por_id(self):
        tarde = consulta_no_banco(inicio=amanha_as(15))
        mesmo_horario = [consulta_no_banco(inicio=amanha_as(9)) for _ in range(3)]
        cedo = consulta_no_banco(inicio=amanha_as(8))
        esperado = [str(cedo.pk)]
        esperado += sorted(str(consulta.pk) for consulta in mesmo_horario)
        esperado += [str(tarde.pk)]
        self.assertEqual(self.ids(self.listar()), esperado)

    def test_ordering_decrescente_e_por_criado_em(self):
        primeira = consulta_no_banco(inicio=amanha_as(15))
        segunda = consulta_no_banco(inicio=amanha_as(8))
        casos = {
            "-inicio": [primeira, segunda],
            "criado_em": [primeira, segunda],
            "-criado_em": [segunda, primeira],
            "inicio": [segunda, primeira],
        }
        for ordering, esperado in casos.items():
            with self.subTest(ordering=ordering):
                self.assertEqual(
                    self.ids(self.listar(ordering=ordering)),
                    [str(consulta.pk) for consulta in esperado],
                )

    def test_ordering_invalido_retorna_400(self):
        for valor in ("paciente", "nome_social_pessoa_atendida", "inicio,-situacao"):
            with self.subTest(ordering=valor):
                erro = self.assertEnvelope(self.listar(ordering=valor), 400, "validation_error")
                self.assertEqual(erro["details"], {"ordering": [MENSAGEM_ORDEM_INVALIDA]})

    # Busca por profissional e filtros

    def test_filtro_por_profissional_mostra_so_as_dela(self):
        ana = criar_no_banco()
        da_ana = criar_varias(3, profissional=ana)
        criar_varias(2)
        resultado = self.ids(self.listar(profissional=str(ana.pk)))
        self.assertEqual(resultado, [str(consulta.pk) for consulta in da_ana])

    def test_filtro_por_profissional_inativo_mostra_o_historico(self):
        saiu = criar_no_banco(nome_social="Quem Saiu")
        passada = consulta_no_banco(profissional=saiu, inicio=amanha_as(10, dias=-10))
        saiu.ativo = False
        saiu.save()
        corpo = self.listar(profissional=str(saiu.pk)).json()
        self.assertEqual([item["id"] for item in corpo["results"]], [str(passada.pk)])
        self.assertEqual(corpo["results"][0]["profissional_nome_social"], "Quem Saiu")

    def test_filtro_por_profissional_inexistente_retorna_lista_vazia(self):
        criar_varias(2)
        response = self.listar(profissional=str(uuid.uuid4()))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 0)

    def test_filtro_por_periodo_inclui_as_duas_datas(self):
        primeiro_dia = amanha_as(0).date()
        ultimo_dia = amanha_as(0, dias=3).date()
        antes = consulta_no_banco(inicio=amanha_as(23, 59, dias=0))
        comeco = consulta_no_banco(inicio=amanha_as(0))
        fim_do_ultimo_dia = consulta_no_banco(inicio=amanha_as(23, 30, dias=3))
        depois = consulta_no_banco(inicio=amanha_as(0, dias=4))
        resultado = self.ids(
            self.listar(inicio_de=primeiro_dia.isoformat(), inicio_ate=ultimo_dia.isoformat())
        )
        self.assertEqual(resultado, [str(comeco.pk), str(fim_do_ultimo_dia.pk)])
        self.assertNotIn(str(antes.pk), resultado)
        self.assertNotIn(str(depois.pk), resultado)

    def test_filtro_por_situacao(self):
        agendada = consulta_no_banco(inicio=amanha_as(9))
        cancelada = consulta_no_banco(inicio=amanha_as(10), situacao="cancelada")
        for situacao, esperada in (("agendada", agendada), ("cancelada", cancelada)):
            with self.subTest(situacao=situacao):
                self.assertEqual(self.ids(self.listar(situacao=situacao)), [str(esperada.pk)])

    def test_filtros_combinados(self):
        ana = criar_no_banco()
        alvo = consulta_no_banco(profissional=ana, inicio=amanha_as(9, dias=2))
        consulta_no_banco(profissional=ana, inicio=amanha_as(10, dias=2), situacao="cancelada")
        consulta_no_banco(profissional=ana, inicio=amanha_as(9, dias=5))
        consulta_no_banco(inicio=amanha_as(9, dias=2))
        dia = amanha_as(0, dias=2).date().isoformat()
        resultado = self.ids(
            self.listar(
                profissional=str(ana.pk), inicio_de=dia, inicio_ate=dia, situacao="agendada"
            )
        )
        self.assertEqual(resultado, [str(alvo.pk)])

    def test_parametros_invalidos_retornam_400_com_o_parametro_em_details(self):
        casos = {
            "profissional": "abc",
            "inicio_de": "31/02/2027",
            "inicio_ate": "2027-13-01",
            "situacao": "perdida",
        }
        for parametro, valor in casos.items():
            with self.subTest(parametro=parametro):
                erro = self.assertEnvelope(
                    self.listar(**{parametro: valor}), 400, "validation_error"
                )
                self.assertEqual(list(erro["details"]), [parametro])

    def test_periodo_invertido_retorna_400(self):
        erro = self.assertEnvelope(
            self.listar(inicio_de="2027-01-10", inicio_ate="2027-01-09"), 400, "validation_error"
        )
        self.assertEqual(erro["details"], {"inicio_ate": [MENSAGEM_PERIODO_INVALIDO]})

    def test_datas_nas_pontas_do_calendario_retornam_200(self):
        # E-017: inicio_ate=9999-12-31 somava um dia além da maior data do Python e dava 500.
        criar_varias(2)
        casos = {
            ("inicio_de", "0001-01-01"): 2,
            ("inicio_ate", "9999-12-31"): 2,
            ("inicio_de", "9999-12-31"): 0,
            ("inicio_ate", "0001-01-01"): 0,
        }
        for (parametro, valor), total in casos.items():
            with self.subTest(parametro=parametro, valor=valor):
                response = self.listar(**{parametro: valor})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], total)

    def test_parametro_so_com_espacos_e_ignorado(self):
        # M-020: espaços contam como vazio, como em `?situacao=`.
        criar_varias(2)
        for parametro in ("profissional", "inicio_de", "inicio_ate", "situacao", "ordering"):
            with self.subTest(parametro=parametro):
                response = self.listar(**{parametro: "  "})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], 2)

    def test_parametro_repetido_retorna_400_com_o_parametro_em_details(self):
        # M-019: antes valia o último valor, em silêncio.
        casos = {
            "profissional": [str(uuid.uuid4()), str(uuid.uuid4())],
            "inicio_de": ["2027-01-01", "2027-01-02"],
            "inicio_ate": ["2027-01-01", "2027-01-02"],
            "situacao": ["agendada", "cancelada"],
            "ordering": ["inicio", "-inicio"],
        }
        for parametro, valores in casos.items():
            with self.subTest(parametro=parametro):
                erro = self.assertEnvelope(
                    self.listar(**{parametro: valores}), 400, "validation_error"
                )
                self.assertEqual(erro["details"], {parametro: [MENSAGEM_PARAMETRO_REPETIDO]})

    def test_parametro_desconhecido_repetido_e_ignorado(self):
        criar_varias(2)
        response = self.listar(outro=["a", "b"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 2)

    def test_parametro_vazio_e_ignorado(self):
        criar_varias(2)
        for parametro in ("profissional", "inicio_de", "inicio_ate", "situacao", "ordering"):
            with self.subTest(parametro=parametro):
                response = self.listar(**{parametro: ""})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], 2)

    # Desempenho e acesso

    def test_lista_nao_faz_uma_consulta_por_linha(self):
        # Mesmo número de consultas ao banco para 2 e para 25 linhas: sem N+1 no nome social.
        criar_varias(2, dias=1)
        with CaptureQueriesContext(connection) as poucas:
            self.assertEqual(
                self.listar(inicio_de=amanha_as(0).date().isoformat()).status_code, 200
            )
        Consulta.objects.all().delete()
        for _ in range(5):
            criar_varias(5, dias=1)
        with CaptureQueriesContext(connection) as muitas:
            corpo = self.listar(inicio_de=amanha_as(0).date().isoformat()).json()
        self.assertEqual(corpo["count"], 25)
        self.assertEqual(len(poucas), len(muitas))

    def test_listar_sem_credencial_retorna_401(self):
        self.sem_credencial()
        self.assertEnvelope(self.listar(), 401, "not_authenticated")
