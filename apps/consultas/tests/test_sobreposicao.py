"""409 para horário sobreposto da mesma pessoa profissional (US2, FR-008, FR-017, SC-004)."""

from rest_framework.test import APITestCase

from apps.consultas.models import Consulta
from apps.consultas.services import MENSAGEM_HORARIO_OCUPADO
from apps.consultas.tests.utils import URL_LISTA, amanha_as, consulta_no_banco, dados_validos
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


class SobreposicaoTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()
        # 10:00–10:50 de amanhã.
        self.existente = consulta_no_banco(
            profissional=self.profissional,
            inicio=amanha_as(10),
            nome_social_pessoa_atendida="Pessoa Existente",
        )

    def agendar(self, inicio, duracao_minutos=50, profissional=None):
        dados = dados_validos(
            profissional or self.profissional,
            inicio=inicio.isoformat(),
            duracao_minutos=duracao_minutos,
        )
        return self.client.post(URL_LISTA, dados, format="json")

    def test_horario_sobreposto_retorna_409_e_nao_grava(self):
        for inicio, duracao in ((amanha_as(10, 30), 50), (amanha_as(9, 30), 60)):
            with self.subTest(inicio=inicio, duracao=duracao):
                erro = self.assertEnvelope(self.agendar(inicio, duracao), 409, "conflict")
                self.assertEqual(erro["details"], {"inicio": [MENSAGEM_HORARIO_OCUPADO]})
        self.assertEqual(Consulta.objects.count(), 1)

    def test_consulta_encostada_retorna_201(self):
        self.assertEqual(self.agendar(amanha_as(10, 50)).status_code, 201)
        self.assertEqual(self.agendar(amanha_as(9, 10)).status_code, 201)
        self.assertEqual(Consulta.objects.count(), 3)

    def test_mesmo_horario_com_outra_profissional_retorna_201(self):
        response = self.agendar(amanha_as(10, 30), profissional=criar_no_banco())
        self.assertEqual(response.status_code, 201)

    def test_mesmo_horario_de_consulta_cancelada_retorna_201(self):
        self.existente.situacao = "cancelada"
        self.existente.save()
        self.assertEqual(self.agendar(amanha_as(10)).status_code, 201)

    def test_409_nao_revela_dados_da_outra_consulta(self):
        response = self.agendar(amanha_as(10, 30))
        self.assertEnvelope(response, 409, "conflict")
        texto = response.content.decode("utf-8")
        self.assertNotIn(str(self.existente.pk), texto)
        self.assertNotIn("Pessoa Existente", texto)
        self.assertNotIn("10:00", texto)
        self.assertNotIn("10:50", texto)
        self.assertNotIn(self.existente.inicio.isoformat(), texto)

    def test_corrida_simulada_nao_grava_duas_consultas(self):
        inicio = amanha_as(15)
        self.assertEqual(self.agendar(inicio).status_code, 201)
        self.assertEnvelope(self.agendar(inicio), 409, "conflict")
        self.assertEqual(Consulta.objects.filter(inicio=inicio).count(), 1)
