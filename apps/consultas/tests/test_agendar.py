"""POST /api/v1/consultas/ (US1, FR-002 a FR-007, SC-003)."""

import uuid
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.consultas.models import Consulta
from apps.consultas.services import (
    MENSAGEM_INICIO_MUITO_DISTANTE,
    MENSAGEM_INICIO_NO_PASSADO,
    MENSAGEM_PROFISSIONAL_INVALIDO,
)
from apps.consultas.tests.utils import URL_LISTA, amanha_as, dados_validos
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


class AgendarConsultaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco(nome_social="Ana Souza")

    def agendar(self, **sobrescritos):
        return self.client.post(
            URL_LISTA, dados_validos(self.profissional, **sobrescritos), format="json"
        )

    def test_agendar_retorna_201_com_id_fim_situacao_e_nome_da_profissional(self):
        response = self.agendar()
        self.assertEqual(response.status_code, 201)
        corpo = response.json()
        consulta = Consulta.objects.get()
        self.assertEqual(corpo["id"], str(consulta.pk))
        self.assertEqual(corpo["profissional"], str(self.profissional.pk))
        self.assertEqual(corpo["profissional_nome_social"], "Ana Souza")
        self.assertEqual(corpo["inicio"], amanha_as(10).isoformat())
        self.assertEqual(corpo["fim"], amanha_as(10, 50).isoformat())
        self.assertEqual(corpo["situacao"], "agendada")
        self.assertEqual(corpo["nome_social_pessoa_atendida"], "Bruno Lima")

    def test_agendar_sem_duracao_usa_50_minutos(self):
        dados = dados_validos(self.profissional)
        del dados["duracao_minutos"]
        response = self.client.post(URL_LISTA, dados, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["duracao_minutos"], 50)
        self.assertEqual(Consulta.objects.get().fim, amanha_as(10, 50))

    def test_agendar_sem_fuso_interpreta_horario_de_brasilia(self):
        data = (timezone.localdate() + timedelta(days=1)).isoformat()
        response = self.agendar(inicio=f"{data}T10:00")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["inicio"], f"{data}T10:00:00-03:00")

    def test_agendar_sem_obrigatorio_retorna_400_e_nao_grava(self):
        for campo in ("profissional", "inicio", "nome_social_pessoa_atendida"):
            with self.subTest(campo=campo):
                dados = dados_validos(self.profissional)
                del dados[campo]
                erro = self.assertEnvelope(
                    self.client.post(URL_LISTA, dados, format="json"), 400, "validation_error"
                )
                self.assertIn(campo, erro["details"])
        self.assertEqual(Consulta.objects.count(), 0)

    def test_cria_consulta_no_passado_retorna_400(self):
        for inicio in (timezone.now() - timedelta(hours=1), timezone.now() + timedelta(seconds=30)):
            with self.subTest(inicio=inicio):
                erro = self.assertEnvelope(
                    self.agendar(inicio=inicio.isoformat()), 400, "validation_error"
                )
                self.assertEqual(erro["details"], {"inicio": [MENSAGEM_INICIO_NO_PASSADO]})
        self.assertEqual(Consulta.objects.count(), 0)

    def test_agendar_alem_de_365_dias_retorna_400(self):
        inicio = timezone.now() + timedelta(days=366)
        erro = self.assertEnvelope(self.agendar(inicio=inicio.isoformat()), 400, "validation_error")
        self.assertEqual(erro["details"], {"inicio": [MENSAGEM_INICIO_MUITO_DISTANTE]})
        self.assertEqual(Consulta.objects.count(), 0)

    def test_agendar_com_duracao_invalida_retorna_400(self):
        for duracao in (14, 241, "abc"):
            with self.subTest(duracao=duracao):
                erro = self.assertEnvelope(
                    self.agendar(duracao_minutos=duracao), 400, "validation_error"
                )
                self.assertIn("duracao_minutos", erro["details"])
        self.assertEqual(Consulta.objects.count(), 0)

    def test_agendar_com_html_no_nome_retorna_400(self):
        erro = self.assertEnvelope(
            self.agendar(nome_social_pessoa_atendida="<script>x</script>"), 400, "validation_error"
        )
        self.assertIn("nome_social_pessoa_atendida", erro["details"])
        self.assertEqual(Consulta.objects.count(), 0)

    def test_agendar_para_profissional_inexistente_inativo_ou_fora_do_formato_retorna_400_com_a_mesma_mensagem(  # noqa: E501 — nome do teste definido no tasks.md
        self,
    ):
        casos = {
            "inexistente": str(uuid.uuid4()),
            "inativo": str(criar_no_banco(ativo=False).pk),
            "fora do formato": "abc",
        }
        for nome, valor in casos.items():
            with self.subTest(caso=nome):
                erro = self.assertEnvelope(
                    self.agendar(profissional=valor), 400, "validation_error"
                )
                self.assertEqual(
                    erro["details"], {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}
                )
        self.assertEqual(Consulta.objects.count(), 0)

    def test_campos_desconhecidos_e_somente_leitura_sao_ignorados(self):
        response = self.agendar(
            cpf="12345678900",
            observacoes="texto clínico",
            situacao="cancelada",
            fim=amanha_as(23).isoformat(),
            id="00000000-0000-0000-0000-000000000000",
        )
        self.assertEqual(response.status_code, 201)
        corpo = response.json()
        self.assertNotIn("cpf", corpo)
        self.assertNotIn("observacoes", corpo)
        self.assertEqual(corpo["situacao"], "agendada")
        self.assertEqual(corpo["fim"], amanha_as(10, 50).isoformat())
        self.assertNotEqual(corpo["id"], "00000000-0000-0000-0000-000000000000")
        consulta = Consulta.objects.get()
        self.assertEqual(consulta.situacao, "agendada")
        self.assertEqual(consulta.fim, amanha_as(10, 50))

    def test_corpo_que_nao_e_json_retorna_400(self):
        response = self.client.post(URL_LISTA, "isto não é json", content_type="application/json")
        self.assertEnvelope(response, 400, "parse_error")
        response = self.client.post(URL_LISTA, ["lista"], format="json")
        self.assertEnvelope(response, 400, "validation_error")
        self.assertEqual(Consulta.objects.count(), 0)

    def test_agendar_sem_credencial_retorna_401_e_nao_grava(self):
        casos = {
            "sem credencial": ({}, "not_authenticated"),
            "token inválido": ({"HTTP_AUTHORIZATION": "Bearer invalido"}, "token_not_valid"),
        }
        for nome, (credenciais, codigo) in casos.items():
            with self.subTest(caso=nome):
                self.client.credentials(**credenciais)
                self.assertEnvelope(self.agendar(), 401, codigo)
        self.assertEqual(Consulta.objects.count(), 0)
