"""Regras de negócio das consultas sem HTTP, com `agora` fixo (FR-006 a FR-010, FR-015, FR-019)."""

import uuid
from datetime import datetime, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.consultas.models import Consulta
from apps.consultas.services import (
    MENSAGEM_HORARIO_OCUPADO,
    MENSAGEM_INICIO_MUITO_DISTANTE,
    MENSAGEM_INICIO_NO_PASSADO,
    MENSAGEM_PROFISSIONAL_INVALIDO,
    agendar_consulta,
    tem_consulta_que_impede_exclusao,
    validar_inicio,
)
from apps.consultas.tests.utils import consulta_no_banco
from apps.core.exceptions import ConflictError
from apps.profissionais.tests.utils import criar_no_banco

# Momento fixo dos testes de serviço: as regras recebem `agora`, sem congelar o relógio.
AGORA = timezone.make_aware(datetime(2030, 3, 10, 9, 0))
DEZ_HORAS = AGORA + timedelta(days=1, hours=1)  # 11/03/2030 às 10:00


class ValidarInicioTests(TestCase):
    def test_inicio_dentro_da_janela_passa(self):
        for inicio in (AGORA + timedelta(minutes=1), AGORA + timedelta(days=365)):
            with self.subTest(inicio=inicio):
                validar_inicio(inicio, AGORA)

    def test_inicio_no_passado_ou_a_menos_de_1_minuto_e_recusado(self):
        for inicio in (AGORA - timedelta(hours=1), AGORA, AGORA + timedelta(seconds=59)):
            with self.subTest(inicio=inicio), self.assertRaises(ValidationError) as contexto:
                validar_inicio(inicio, AGORA)
            self.assertEqual(contexto.exception.detail, {"inicio": [MENSAGEM_INICIO_NO_PASSADO]})

    def test_inicio_depois_de_365_dias_e_recusado(self):
        with self.assertRaises(ValidationError) as contexto:
            validar_inicio(AGORA + timedelta(days=365, seconds=1), AGORA)
        self.assertEqual(contexto.exception.detail, {"inicio": [MENSAGEM_INICIO_MUITO_DISTANTE]})


class AgendarConsultaTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()

    def agendar(self, inicio=DEZ_HORAS, profissional=None, **extras) -> Consulta:
        dados = {
            "profissional_id": (profissional or self.profissional).pk,
            "inicio": inicio,
            "nome_social_pessoa_atendida": "Bruno Lima",
            **extras,
        }
        return agendar_consulta(dados, AGORA)

    def test_agendar_grava_com_fim_calculado_e_duracao_padrao(self):
        consulta = self.agendar()
        consulta.refresh_from_db()
        self.assertEqual(consulta.duracao_minutos, 50)
        self.assertEqual(consulta.fim, DEZ_HORAS + timedelta(minutes=50))
        self.assertEqual(consulta.situacao, "agendada")
        self.assertEqual(consulta.profissional_id, self.profissional.pk)

    def test_agendar_para_profissional_inexistente_ou_inativo_da_mesma_mensagem(self):
        casos = {"inexistente": uuid.uuid4(), "inativo": criar_no_banco(ativo=False).pk}
        for nome, profissional_id in casos.items():
            with self.subTest(caso=nome), self.assertRaises(ValidationError) as contexto:
                agendar_consulta(
                    {
                        "profissional_id": profissional_id,
                        "inicio": DEZ_HORAS,
                        "nome_social_pessoa_atendida": "Bruno Lima",
                    },
                    AGORA,
                )
            self.assertEqual(
                contexto.exception.detail, {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}
            )
        self.assertEqual(Consulta.objects.count(), 0)

    def test_agendar_sobreposto_levanta_conflict_error_e_nao_grava(self):
        consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS)  # 10:00–10:50
        casos = {
            "começa no meio": (DEZ_HORAS + timedelta(minutes=30), 50),
            "envolve a outra": (DEZ_HORAS - timedelta(minutes=10), 120),
            "está dentro da outra": (DEZ_HORAS + timedelta(minutes=10), 20),
            "começa antes e termina no meio": (DEZ_HORAS - timedelta(minutes=30), 60),
        }
        for nome, (inicio, duracao) in casos.items():
            with self.subTest(caso=nome), self.assertRaises(ConflictError) as contexto:
                self.agendar(inicio=inicio, duracao_minutos=duracao)
            self.assertEqual(contexto.exception.details, {"inicio": [MENSAGEM_HORARIO_OCUPADO]})
        self.assertEqual(Consulta.objects.count(), 1)

    def test_agendar_encostado_e_aceito(self):
        consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS)  # 10:00–10:50
        self.agendar(inicio=DEZ_HORAS + timedelta(minutes=50))  # 10:50–11:40
        self.agendar(inicio=DEZ_HORAS - timedelta(minutes=50))  # 09:10–10:00
        self.assertEqual(Consulta.objects.count(), 3)

    def test_agendar_sobre_consulta_cancelada_e_aceito(self):
        consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS, situacao="cancelada")
        self.agendar()
        self.assertEqual(Consulta.objects.filter(situacao="agendada").count(), 1)

    def test_agendar_mesmo_horario_com_outra_profissional_e_aceito(self):
        consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS)
        self.agendar(profissional=criar_no_banco())
        self.assertEqual(Consulta.objects.count(), 2)


class ConsultaQueImpedeExclusaoTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()

    def test_impede_exclusao_com_consulta_futura_ou_em_andamento(self):
        casos = {
            "futura": AGORA + timedelta(days=1),
            "em andamento": AGORA - timedelta(minutes=10),
        }
        for nome, inicio in casos.items():
            with self.subTest(caso=nome):
                consulta = consulta_no_banco(profissional=self.profissional, inicio=inicio)
                self.assertTrue(tem_consulta_que_impede_exclusao(self.profissional.pk, AGORA))
                consulta.delete()

    def test_nao_impede_exclusao_com_consulta_passada_ou_cancelada(self):
        casos = {
            "passada": (AGORA - timedelta(days=1), "agendada"),
            "terminou agora": (AGORA - timedelta(minutes=50), "agendada"),
            "cancelada futura": (AGORA + timedelta(days=1), "cancelada"),
        }
        for nome, (inicio, situacao) in casos.items():
            with self.subTest(caso=nome):
                consulta_no_banco(profissional=self.profissional, inicio=inicio, situacao=situacao)
                self.assertFalse(tem_consulta_que_impede_exclusao(self.profissional.pk, AGORA))
