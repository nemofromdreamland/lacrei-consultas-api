"""Validação de entrada e representação da consulta, sem HTTP (FR-004, FR-005, FR-007, R4, R5)."""

from datetime import timedelta

from django.test import TestCase

from apps.consultas.serializers import ConsultaSerializer
from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.consultas.tests.utils import consulta_no_banco, dados_validos
from apps.profissionais.tests.utils import criar_no_banco


class ConsultaSerializerTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()

    def validar(self, **sobrescritos) -> ConsultaSerializer:
        dados = dados_validos(self.profissional, **sobrescritos)
        serializer = ConsultaSerializer(data=dados)
        serializer.is_valid()
        return serializer

    def test_dados_validos_passam(self):
        serializer = self.validar()
        self.assertEqual(serializer.errors, {})
        self.assertEqual(serializer.validated_data["profissional_id"], self.profissional.pk)

    def test_obrigatorios_ausentes_dao_required(self):
        for campo in ("profissional", "inicio", "nome_social_pessoa_atendida"):
            with self.subTest(campo=campo):
                dados = dados_validos(self.profissional)
                del dados[campo]
                serializer = ConsultaSerializer(data=dados)
                self.assertFalse(serializer.is_valid())
                self.assertEqual(serializer.errors[campo][0].code, "required")

    def test_duracao_pode_faltar(self):
        dados = dados_validos(self.profissional)
        del dados["duracao_minutos"]
        serializer = ConsultaSerializer(data=dados)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertNotIn("duracao_minutos", serializer.validated_data)

    def test_duracao_fora_de_15_a_240_e_recusada(self):
        for duracao in (14, 241, "abc"):
            with self.subTest(duracao=duracao):
                self.assertIn("duracao_minutos", self.validar(duracao_minutos=duracao).errors)

    def test_profissional_fora_do_formato_da_a_mensagem_unica(self):
        for valor in ("abc", "123", ""):
            with self.subTest(valor=valor):
                errors = self.validar(profissional=valor).errors
                self.assertEqual(errors["profissional"], [MENSAGEM_PROFISSIONAL_INVALIDO])

    def test_inicio_em_formato_invalido_ou_data_impossivel_e_recusado(self):
        for valor in ("10/01/2027 10:00", "2027-02-31T10:00"):
            with self.subTest(valor=valor):
                errors = self.validar(inicio=valor).errors
                self.assertEqual(errors["inicio"][0].code, "invalid")

    def test_inicio_sem_fuso_vira_horario_de_brasilia(self):
        serializer = self.validar(inicio="2027-01-10T10:00")
        inicio = serializer.validated_data["inicio"]
        self.assertEqual(inicio.utcoffset(), timedelta(hours=-3))
        self.assertEqual((inicio.hour, inicio.minute), (10, 0))

    def test_nome_com_html_controle_ou_longo_e_recusado(self):
        casos = {
            "html": "<b>Bruno</b>",
            "controle": "Bruno\x07Lima",
            "longo": "B" * 121,
            "vazio": "   ",
        }
        for nome, valor in casos.items():
            with self.subTest(caso=nome):
                errors = self.validar(nome_social_pessoa_atendida=valor).errors
                self.assertIn("nome_social_pessoa_atendida", errors)

    def test_campos_desconhecidos_e_somente_leitura_sao_ignorados(self):
        serializer = self.validar(
            cpf="12345678900",
            observacoes="texto clínico",
            situacao="cancelada",
            fim="2027-01-10T23:00",
            id="00000000-0000-0000-0000-000000000000",
        )
        self.assertEqual(serializer.errors, {})
        for campo in ("cpf", "observacoes", "situacao", "fim", "id"):
            with self.subTest(campo=campo):
                self.assertNotIn(campo, serializer.validated_data)

    def test_representacao_traz_nome_social_da_profissional_e_fuso_de_brasilia(self):
        consulta = consulta_no_banco(profissional=self.profissional)
        dados = ConsultaSerializer(consulta).data
        self.assertEqual(dados["profissional"], str(self.profissional.pk))
        self.assertEqual(dados["profissional_nome_social"], self.profissional.nome_social)
        self.assertTrue(dados["inicio"].endswith("-03:00"))
        self.assertTrue(dados["fim"].endswith("-03:00"))
        self.assertEqual(
            set(dados),
            {
                "id",
                "profissional",
                "profissional_nome_social",
                "inicio",
                "duracao_minutos",
                "fim",
                "nome_social_pessoa_atendida",
                "situacao",
                "criado_em",
                "atualizado_em",
            },
        )
