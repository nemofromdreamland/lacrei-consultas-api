"""Regras de negócio das consultas sem HTTP, com `agora` fixo (FR-006 a FR-010, FR-015, FR-019)."""

import uuid
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.consultas import services
from apps.consultas.models import Consulta
from apps.consultas.services import (
    MENSAGEM_CONSULTA_CANCELADA,
    MENSAGEM_CONSULTA_INICIADA,
    MENSAGEM_HORARIO_OCUPADO,
    MENSAGEM_INICIO_MUITO_DISTANTE,
    MENSAGEM_INICIO_NO_PASSADO,
    MENSAGEM_PROFISSIONAL_INVALIDO,
    agendar_consulta,
    cancelar_consulta,
    remarcar_consulta,
    tem_consulta_que_impede_exclusao,
    validar_inicio,
)
from apps.consultas.tests.utils import consulta_no_banco
from apps.core.exceptions import ConflictError
from apps.profissionais.tests.utils import criar_no_banco

# Momento fixo durante a execução, relativo a `timezone.now()` (AGENTS.md; M-021): as regras
# recebem `agora`, sem congelar o relógio (research.md R3).
AGORA = timezone.now().replace(second=0, microsecond=0)
DEZ_HORAS = AGORA + timedelta(days=1, hours=1)  # amanhã, 1 h depois de AGORA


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


class RemarcarConsultaTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()
        self.consulta = consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS)

    def test_remarcar_muda_inicio_e_recalcula_fim(self):
        novo_inicio = DEZ_HORAS + timedelta(days=1, hours=4)
        remarcar_consulta(self.consulta.pk, {"inicio": novo_inicio, "duracao_minutos": 60}, AGORA)
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.inicio, novo_inicio)
        self.assertEqual(self.consulta.duracao_minutos, 60)
        self.assertEqual(self.consulta.fim, novo_inicio + timedelta(minutes=60))
        self.assertEqual(self.consulta.nome_social_pessoa_atendida, "Bruno Lima")

    def test_remarcar_para_o_mesmo_horario_nao_conflita_consigo(self):
        remarcar_consulta(self.consulta.pk, {"inicio": DEZ_HORAS + timedelta(minutes=20)}, AGORA)
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.fim, DEZ_HORAS + timedelta(minutes=70))

    def test_remarcar_sobre_outra_consulta_levanta_conflict_error_e_nao_muda(self):
        consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS + timedelta(hours=2))
        with self.assertRaises(ConflictError) as contexto:
            remarcar_consulta(
                self.consulta.pk, {"inicio": DEZ_HORAS + timedelta(hours=2, minutes=30)}, AGORA
            )
        self.assertEqual(contexto.exception.details, {"inicio": [MENSAGEM_HORARIO_OCUPADO]})
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.inicio, DEZ_HORAS)

    def test_remarcar_consulta_iniciada_ou_cancelada_levanta_conflict_error(self):
        iniciada = consulta_no_banco(
            profissional=self.profissional, inicio=AGORA - timedelta(minutes=10)
        )
        cancelada = consulta_no_banco(
            profissional=self.profissional,
            inicio=DEZ_HORAS + timedelta(hours=3),
            situacao="cancelada",
        )
        casos = {
            "iniciada": (iniciada, MENSAGEM_CONSULTA_INICIADA),
            "cancelada": (cancelada, MENSAGEM_CONSULTA_CANCELADA),
        }
        for nome, (consulta, mensagem) in casos.items():
            with self.subTest(caso=nome), self.assertRaises(ConflictError) as contexto:
                remarcar_consulta(consulta.pk, {"nome_social_pessoa_atendida": "Outra"}, AGORA)
            self.assertEqual(contexto.exception.details, {"non_field_errors": [mensagem]})
            consulta.refresh_from_db()
            self.assertEqual(consulta.nome_social_pessoa_atendida, "Bruno Lima")

    def test_remarcar_para_profissional_inativo_ou_inexistente_levanta_validation_error(self):
        casos = {"inexistente": uuid.uuid4(), "inativo": criar_no_banco(ativo=False).pk}
        for nome, profissional_id in casos.items():
            with self.subTest(caso=nome), self.assertRaises(ValidationError) as contexto:
                remarcar_consulta(self.consulta.pk, {"profissional_id": profissional_id}, AGORA)
            self.assertEqual(
                contexto.exception.detail, {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}
            )
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.profissional_id, self.profissional.pk)

    def test_remarcar_para_outra_profissional_grava_a_troca(self):
        outra = criar_no_banco()
        remarcar_consulta(self.consulta.pk, {"profissional_id": outra.pk}, AGORA)
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.profissional_id, outra.pk)

    def test_corrigir_so_o_nome_perto_do_inicio_nao_confere_a_janela(self):
        perto = consulta_no_banco(
            profissional=self.profissional, inicio=AGORA + timedelta(seconds=30)
        )
        remarcar_consulta(perto.pk, {"nome_social_pessoa_atendida": "Bruna Lima"}, AGORA)
        perto.refresh_from_db()
        self.assertEqual(perto.nome_social_pessoa_atendida, "Bruna Lima")

    def test_mesmo_inicio_perto_do_inicio_nao_confere_a_janela(self):
        # M-018: um PUT reenvia o início; sem mudança de horário, só o nome muda.
        perto = consulta_no_banco(
            profissional=self.profissional, inicio=AGORA + timedelta(seconds=30)
        )
        remarcar_consulta(
            perto.pk, {"inicio": perto.inicio, "nome_social_pessoa_atendida": "Bruna Lima"}, AGORA
        )
        perto.refresh_from_db()
        self.assertEqual(perto.nome_social_pessoa_atendida, "Bruna Lima")

    def test_trocar_de_profissional_perto_do_inicio_confere_a_janela(self):
        # E-019: para a pessoa profissional de destino é uma consulta nova, a 30 s do início.
        perto = consulta_no_banco(
            profissional=self.profissional, inicio=AGORA + timedelta(seconds=30)
        )
        outra = criar_no_banco()
        for dados in (
            {"profissional_id": outra.pk},  # PATCH
            {"profissional_id": outra.pk, "inicio": perto.inicio},  # PUT reenvia o início
        ):
            with self.subTest(dados=list(dados)), self.assertRaises(ValidationError) as contexto:
                remarcar_consulta(perto.pk, dados, AGORA)
            self.assertEqual(contexto.exception.detail, {"inicio": [MENSAGEM_INICIO_NO_PASSADO]})
        perto.refresh_from_db()
        self.assertEqual(perto.profissional_id, self.profissional.pk)

    def test_remarcar_para_o_passado_levanta_validation_error(self):
        with self.assertRaises(ValidationError) as contexto:
            remarcar_consulta(self.consulta.pk, {"inicio": AGORA - timedelta(hours=1)}, AGORA)
        self.assertEqual(contexto.exception.detail, {"inicio": [MENSAGEM_INICIO_NO_PASSADO]})

    def test_remarcar_inexistente_levanta_not_found(self):
        with self.assertRaises(NotFound):
            remarcar_consulta(uuid.uuid4(), {"nome_social_pessoa_atendida": "X"}, AGORA)


class CancelarConsultaTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()

    def test_cancelar_marca_cancelada(self):
        consulta = consulta_no_banco(profissional=self.profissional, inicio=DEZ_HORAS)
        cancelar_consulta(consulta.pk, AGORA)
        consulta.refresh_from_db()
        self.assertEqual(consulta.situacao, "cancelada")
        self.assertEqual(consulta.inicio, DEZ_HORAS)

    def test_cancelar_iniciada_ou_cancelada_levanta_conflict_error(self):
        casos = {
            "iniciada": (AGORA - timedelta(minutes=10), "agendada", MENSAGEM_CONSULTA_INICIADA),
            "cancelada": (DEZ_HORAS, "cancelada", MENSAGEM_CONSULTA_CANCELADA),
        }
        for nome, (inicio, situacao, mensagem) in casos.items():
            consulta = consulta_no_banco(
                profissional=self.profissional, inicio=inicio, situacao=situacao
            )
            with self.subTest(caso=nome), self.assertRaises(ConflictError) as contexto:
                cancelar_consulta(consulta.pk, AGORA)
            self.assertEqual(contexto.exception.details, {"non_field_errors": [mensagem]})
            consulta.refresh_from_db()
            self.assertEqual(consulta.situacao, situacao)

    def test_cancelar_inexistente_levanta_not_found(self):
        with self.assertRaises(NotFound):
            cancelar_consulta(uuid.uuid4(), AGORA)


class RelogioDepoisDasTravasTests(TestCase):
    """O momento de referência é lido depois de esperar as travas (E-018).

    Sem `agora` injetado, o serviço lê o relógio. O teste troca o relógio do serviço por um falso
    e faz a trava "esperar" 2 s (outro pedido a segurava): a consulta, que começa 1 s depois de
    AGORA, começa durante a espera e não pode mais ser alterada nem cancelada.
    """

    def setUp(self):
        self.profissional = criar_no_banco()
        self.relogio = AGORA
        relogio_falso = SimpleNamespace(now=lambda: self.relogio)
        patcher = mock.patch.object(services, "timezone", relogio_falso)
        patcher.start()
        self.addCleanup(patcher.stop)

    def esperar_na_trava(self, nome: str) -> None:
        """A trava `nome` do serviço passa a levar 2 s do relógio falso para ser obtida."""
        original = getattr(services, nome)

        def trava_com_espera(*args):
            self.relogio = AGORA + timedelta(seconds=2)
            return original(*args)

        patcher = mock.patch.object(services, nome, trava_com_espera)
        patcher.start()
        self.addCleanup(patcher.stop)

    def consulta_que_comeca_durante_a_espera(self) -> Consulta:
        return consulta_no_banco(
            profissional=self.profissional, inicio=AGORA + timedelta(seconds=1)
        )

    def test_cancelar_depois_de_esperar_a_trava_da_consulta_ja_iniciada_levanta_conflict(self):
        consulta = self.consulta_que_comeca_durante_a_espera()
        self.esperar_na_trava("_travar_consulta")
        with self.assertRaises(ConflictError) as contexto:
            cancelar_consulta(consulta.pk)
        self.assertEqual(
            contexto.exception.details, {"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]}
        )
        consulta.refresh_from_db()
        self.assertEqual(consulta.situacao, "agendada")

    def test_remarcar_depois_de_esperar_alguma_trava_com_consulta_iniciada_levanta_conflict(self):
        for trava in ("_travar_consulta", "_travar_profissional"):
            with self.subTest(trava=trava):
                self.relogio = AGORA
                consulta = self.consulta_que_comeca_durante_a_espera()
                original = getattr(services, trava)

                def trava_com_espera(*args, original=original):
                    self.relogio = AGORA + timedelta(seconds=2)
                    return original(*args)

                with (
                    mock.patch.object(services, trava, trava_com_espera),
                    self.assertRaises(ConflictError) as contexto,
                ):
                    remarcar_consulta(consulta.pk, {"nome_social_pessoa_atendida": "Outra"})
                self.assertEqual(
                    contexto.exception.details, {"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]}
                )
                consulta.refresh_from_db()
                self.assertEqual(consulta.nome_social_pessoa_atendida, "Bruno Lima")

    def test_agendar_depois_de_esperar_a_trava_confere_a_janela_com_o_relogio_novo(self):
        # 61 s à frente passava na janela antes da espera; depois de 2 s, faltam 59 s.
        self.esperar_na_trava("_travar_profissional")
        dados = {
            "profissional_id": self.profissional.pk,
            "inicio": AGORA + timedelta(seconds=61),
            "nome_social_pessoa_atendida": "Bruno Lima",
        }
        with self.assertRaises(ValidationError) as contexto:
            agendar_consulta(dados)
        self.assertEqual(contexto.exception.detail, {"inicio": [MENSAGEM_INICIO_NO_PASSADO]})
        self.assertFalse(Consulta.objects.exists())
