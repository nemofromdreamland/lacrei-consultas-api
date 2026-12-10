"""Modelo Consulta: padrões e restrições no banco (FR-003 a FR-005, data-model.md)."""

import uuid
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from apps.consultas.models import Consulta
from apps.consultas.tests.utils import amanha_as, consulta_no_banco
from apps.profissionais.tests.utils import criar_no_banco


class ConsultaModeloTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()

    def test_id_e_uuid_gerado_automaticamente(self):
        consulta = consulta_no_banco(profissional=self.profissional)
        self.assertIsInstance(consulta.pk, uuid.UUID)
        self.assertEqual(consulta.pk.version, 4)

    def test_consulta_nova_e_agendada_com_50_minutos(self):
        inicio = amanha_as(10)
        consulta = Consulta.objects.create(
            profissional=self.profissional,
            inicio=inicio,
            fim=inicio + timedelta(minutes=50),
            nome_social_pessoa_atendida="Bruno Lima",
        )
        consulta.refresh_from_db()
        self.assertEqual(consulta.situacao, "agendada")
        self.assertEqual(consulta.duracao_minutos, 50)

    def test_banco_recusa_duracao_fora_de_15_a_240(self):
        for duracao in (14, 241):
            with (
                self.subTest(duracao=duracao),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                consulta_no_banco(profissional=self.profissional, duracao_minutos=duracao)
        self.assertEqual(Consulta.objects.count(), 0)

    def test_banco_recusa_fim_igual_ou_antes_do_inicio(self):
        inicio = amanha_as(10)
        for fim in (inicio, inicio - timedelta(minutes=1)):
            with self.subTest(fim=fim), self.assertRaises(IntegrityError), transaction.atomic():
                Consulta.objects.create(
                    profissional=self.profissional,
                    inicio=inicio,
                    fim=fim,
                    nome_social_pessoa_atendida="Bruno Lima",
                )
        self.assertEqual(Consulta.objects.count(), 0)

    def test_banco_recusa_apagar_profissional_com_consulta(self):
        consulta_no_banco(profissional=self.profissional)
        with self.assertRaises(ProtectedError):
            self.profissional.delete()
        self.assertEqual(Consulta.objects.count(), 1)

    def test_str_nao_contem_o_nome_da_pessoa_atendida(self):
        consulta = consulta_no_banco(
            profissional=self.profissional, nome_social_pessoa_atendida="Nome Rastreavel"
        )
        self.assertNotIn("Nome Rastreavel", str(consulta))
        self.assertEqual(str(consulta), str(consulta.pk))
