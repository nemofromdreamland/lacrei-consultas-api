"""Comando wait_for_db (FR-004), com relógio e espera simulados."""

from io import StringIO
from unittest import mock

from django.core.management import CommandError, call_command
from django.db import OperationalError
from django.test import override_settings
from rest_framework.test import APITestCase

MODULO = "apps.core.management.commands.wait_for_db"


class RelogioFalso:
    """time.monotonic e time.sleep simulados: dormir só avança o relógio."""

    def __init__(self) -> None:
        self.agora = 0.0
        self.esperas: list[float] = []

    def monotonic(self) -> float:
        return self.agora

    def sleep(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.agora += segundos


class WaitForDbTests(APITestCase):
    def setUp(self):
        self.relogio = RelogioFalso()
        patcher_tempo = mock.patch(f"{MODULO}.time", self.relogio)
        patcher_tempo.start()
        self.addCleanup(patcher_tempo.stop)
        patcher_conexao = mock.patch(f"{MODULO}.connection")
        self.conexao = patcher_conexao.start()
        self.addCleanup(patcher_conexao.stop)

    def _rodar(self, *args: str) -> str:
        saida = StringIO()
        call_command("wait_for_db", *args, stdout=saida)
        return saida.getvalue()

    def test_wait_for_db_com_banco_disponivel_termina_sem_esperar(self):
        saida = self._rodar()
        self.assertEqual(self.conexao.ensure_connection.call_count, 1)
        self.assertEqual(self.relogio.esperas, [])
        self.assertIn("Banco de dados disponível.", saida)

    def test_wait_for_db_tenta_de_novo_a_cada_intervalo_ate_o_banco_responder(self):
        self.conexao.ensure_connection.side_effect = [OperationalError()] * 3 + [None]
        with self.assertLogs("api.startup", level="WARNING"):
            self._rodar()
        self.assertEqual(self.conexao.ensure_connection.call_count, 4)
        self.assertEqual(self.relogio.esperas, [1, 1, 1])

    def test_wait_for_db_esgota_o_prazo_e_levanta_command_error_com_a_mensagem_esperada(self):
        self.conexao.ensure_connection.side_effect = OperationalError()
        with (
            self.assertLogs("api.startup", level="WARNING"),
            self.assertRaises(CommandError) as ctx,
        ):
            self._rodar()
        self.assertEqual(str(ctx.exception), "O banco de dados não respondeu em 60 s.")
        self.assertEqual(self.relogio.agora, 60)

    @override_settings(DB_WAIT_TIMEOUT=3)
    def test_wait_for_db_usa_o_prazo_configurado_na_mensagem(self):
        self.conexao.ensure_connection.side_effect = OperationalError()
        with (
            self.assertLogs("api.startup", level="WARNING"),
            self.assertRaises(CommandError) as ctx,
        ):
            self._rodar()
        self.assertEqual(str(ctx.exception), "O banco de dados não respondeu em 3 s.")

    def test_wait_for_db_fecha_a_conexao_apos_cada_falha(self):
        self.conexao.ensure_connection.side_effect = [OperationalError()] * 2 + [None]
        with self.assertLogs("api.startup", level="WARNING"):
            self._rodar()
        self.assertEqual(self.conexao.close.call_count, 2)

    def test_wait_for_db_log_de_falha_nao_expoe_host_nem_senha(self):
        erro = OperationalError('host "db-interno.exemplo" password=senha-falsa-789 falhou')
        self.conexao.ensure_connection.side_effect = [erro, None]
        with self.assertLogs("api.startup", level="WARNING") as logs:
            self._rodar()
        texto = " ".join(logs.output)
        for proibido in ("db-interno.exemplo", "senha-falsa-789", "falhou"):
            self.assertNotIn(proibido, texto)
