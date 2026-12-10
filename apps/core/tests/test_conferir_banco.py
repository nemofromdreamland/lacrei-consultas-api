"""Comando conferir_banco: collation pt-BR-x-icu antes do tráfego (spec 005: FR-005, R3, R4)."""

from io import StringIO
from unittest import mock

import psycopg
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, ProgrammingError
from rest_framework.test import APITestCase

from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import criar_no_banco

MENSAGEM_DE_SUCESSO = "Banco conferido: collation pt-BR-x-icu disponível."


def conferir() -> str:
    saida = StringIO()
    call_command("conferir_banco", stdout=saida)
    return saida.getvalue()


class ConferirBancoTests(APITestCase):
    def test_conferir_banco_passa_com_a_collation_do_postgresql(self):
        criar_no_banco(nome_social="Álvaro")
        criar_no_banco(nome_social="ana")
        self.assertIn(MENSAGEM_DE_SUCESSO, conferir())

    def test_conferir_banco_passa_com_tabela_vazia(self):
        self.assertFalse(Profissional.objects.exists())
        self.assertIn(MENSAGEM_DE_SUCESSO, conferir())

    def test_conferir_banco_falha_com_collation_inexistente(self):
        criar_no_banco(nome_social="Bruno")
        with (
            mock.patch(
                "apps.core.management.commands.conferir_banco.COLLATION_DOS_NOMES",
                "xx-nao-existe-x-icu",
            ),
            self.assertRaises(CommandError) as contexto,
        ):
            conferir()
        self.assertEqual(
            str(contexto.exception),
            "A collation xx-nao-existe-x-icu não existe no banco. A lista de profissionais "
            "ordenada por nome falharia. Veja research.md R4 da spec 005.",
        )
        # A transação do teste continua utilizável: a falha ficou no ponto de salvamento.
        self.assertEqual(Profissional.objects.count(), 1)

    def test_falha_de_conexao_nao_e_acusada_como_collation_ausente(self):
        # Senha errada ou banco fora do ar: o erro original sobe, sem a mensagem da collation.
        with (
            mock.patch(
                "apps.core.management.commands.conferir_banco.Profissional.objects.order_by",
                side_effect=OperationalError("falha de conexão simulada"),
            ),
            self.assertRaises(OperationalError),
        ):
            conferir()

    def test_outro_erro_de_programacao_nao_e_acusado_como_collation_ausente(self):
        # Permissão negada (42501) ou tabela ausente (42P01) também chegam como ProgrammingError;
        # só o objeto inexistente (42704) é a collation ausente (E-024). O __cause__ montado à mão
        # imita o DatabaseErrorWrapper do Django; o encadeamento real (erro do psycopg com
        # sqlstate) é coberto por test_conferir_banco_falha_com_collation_inexistente, que roda
        # no PostgreSQL e falharia se o __cause__ ou o sqlstate deixassem de existir.
        for causa in (
            psycopg.errors.InsufficientPrivilege("permissão negada simulada"),
            psycopg.errors.UndefinedTable("tabela ausente simulada"),
        ):
            erro = ProgrammingError(str(causa))
            erro.__cause__ = causa
            with self.subTest(sqlstate=causa.sqlstate):
                with (
                    mock.patch(
                        "apps.core.management.commands.conferir_banco.Profissional.objects.order_by",
                        side_effect=erro,
                    ),
                    self.assertRaises(ProgrammingError) as contexto,
                ):
                    conferir()
                self.assertIs(contexto.exception, erro)
