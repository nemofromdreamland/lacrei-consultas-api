"""Espera o banco responder antes de seguir a inicialização do contêiner (ADR 0007)."""

import argparse
import logging
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import Error as DatabaseError
from django.db import connection

logger = logging.getLogger("api.startup")


def _inteiro_positivo(valor: str) -> int:
    try:
        numero = int(valor)
    except ValueError:
        raise argparse.ArgumentTypeError("use um número inteiro positivo") from None
    if numero <= 0:
        raise argparse.ArgumentTypeError("use um número inteiro positivo")
    return numero


class Command(BaseCommand):
    help = "Espera o banco de dados responder, com nova tentativa a cada intervalo."

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--interval", type=_inteiro_positivo, default=1, help="Segundos entre tentativas."
        )
        parser.add_argument(
            "--timeout",
            type=_inteiro_positivo,
            default=None,
            help="Prazo total em segundos (padrão: DB_WAIT_TIMEOUT, 60).",
        )

    def handle(self, *args, interval: int, timeout: int | None, **options) -> None:
        timeout = timeout or settings.DB_WAIT_TIMEOUT
        # Prazo por relógio, não por contagem: uma tentativa pode levar até 3 s (connect_timeout).
        prazo_final = time.monotonic() + timeout
        while True:
            try:
                connection.ensure_connection()
            except DatabaseError:
                connection.close()
                # Sem host, usuário, senha nem mensagem do driver.
                logger.warning("Banco de dados ainda indisponível; nova tentativa em breve.")
            else:
                self.stdout.write("Banco de dados disponível.")
                return
            restante = prazo_final - time.monotonic()
            if restante <= 0:
                raise CommandError(f"O banco de dados não respondeu em {timeout} s.")
            time.sleep(min(interval, restante))
