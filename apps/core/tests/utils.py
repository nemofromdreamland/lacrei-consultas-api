"""Ajudas compartilhadas pelos testes da app core."""

import importlib
import json
import logging
import os
import sys
from types import ModuleType
from unittest import mock

from apps.core.logging import JsonFormatter, RequestIdFilter

TEXTOS_PROIBIDOS = ("Traceback", 'File "', "SELECT", "/app", "apps/core", ".py")

SETTINGS_MODULES = ("config.settings.production", "config.settings.base")


class EnvelopeAssertionsMixin:
    """Mixin para APITestCase com a verificação completa do envelope de erro (SC-003, SC-004)."""

    def assertEnvelope(self, response, status: int, code: str) -> dict:
        self.assertEqual(response.status_code, status)
        self.assertEqual(response["Content-Type"], "application/json")
        texto = response.content.decode("utf-8")
        corpo = json.loads(texto)
        self.assertEqual(set(corpo), {"error"})
        erro = corpo["error"]
        self.assertEqual(set(erro), {"code", "message", "details", "request_id"})
        self.assertEqual(erro["code"], code)
        self.assertEqual(erro["request_id"], response["X-Request-ID"])
        for proibido in TEXTOS_PROIBIDOS:
            self.assertNotIn(proibido, texto)
        return erro


class CapturaJson(logging.Handler):
    """Handler de captura igual ao console real: RequestIdFilter + JsonFormatter.

    Guarda as linhas já formatadas, para os testes buscarem nelas o que nunca pode aparecer.
    """

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.addFilter(RequestIdFilter())
        self.setFormatter(JsonFormatter())
        self.linhas: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.linhas.append(self.format(record))

    @property
    def registros(self) -> list[dict]:
        return [json.loads(linha) for linha in self.linhas]

    def do_logger(self, nome: str) -> list[dict]:
        return [registro for registro in self.registros if registro["logger"] == nome]

    @property
    def texto(self) -> str:
        return "\n".join(self.linhas)


def capturar_logs(testcase, *nomes: str) -> CapturaJson:
    """Instala um CapturaJson em cada logger nomeado e o remove no fim do teste."""
    handler = CapturaJson()
    for nome in nomes:
        logger = logging.getLogger(nome)
        logger.addHandler(handler)
        testcase.addCleanup(logger.removeHandler, handler)
    return handler


def importar_settings(testcase, modulo: str, ambiente: dict[str, str]) -> ModuleType:
    """Importa um módulo de settings do zero, só com `ambiente`, e restaura sys.modules no fim.

    Serve para conferir validações que rodam na carga das settings sem afetar o processo de teste.
    """
    originais = {nome: sys.modules.get(nome) for nome in SETTINGS_MODULES}

    def restaurar() -> None:
        for nome, original in originais.items():
            if original is None:
                sys.modules.pop(nome, None)
            else:
                sys.modules[nome] = original

    testcase.addCleanup(restaurar)
    for nome in SETTINGS_MODULES:
        sys.modules.pop(nome, None)
    with mock.patch.dict(os.environ, ambiente, clear=True):
        return importlib.import_module(modulo)
