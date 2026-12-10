"""Registros em JSON de uma linha, sem dados pessoais (ADR 0014).

A regra "nada sensível no log" é propriedade do formatter: só uma lista fechada de chaves sai, e
exceções saem sem a mensagem (M-006), porque ela pode trazer dados enviados pela pessoa.
"""

import json
import logging
import traceback
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Any

from django.conf import settings

from apps.core.request_id import get_request_id

CAMPOS_EXTRAS = ("method", "path", "status", "duration_ms")
MAXIMO_DE_CAUSAS = 5


class RequestIdFilter(logging.Filter):
    """Injeta record.request_id (valor atual ou "-") em todo registro de log."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id()
        return True


def _nome_da_classe(exc: BaseException) -> str:
    tipo = type(exc)
    return f"{tipo.__module__}.{tipo.__qualname__}"


def _arquivo_relativo(filename: str) -> str:
    """Caminho relativo à raiz do projeto, ou depois de site-packages, ou só o nome."""
    caminho = Path(filename)
    try:
        return caminho.resolve().relative_to(Path(settings.BASE_DIR).resolve()).as_posix()
    except (ValueError, OSError):
        pass
    posix = caminho.as_posix()
    marcador = "site-packages/"
    if marcador in posix:
        return posix.split(marcador, 1)[1]
    return caminho.name


def _pilha(tb: TracebackType | None) -> list[str]:
    # Só arquivo, linha e função: nunca o texto da linha de código nem variáveis locais.
    return [
        f"{_arquivo_relativo(quadro.filename)}:{quadro.lineno} em {quadro.name}"
        for quadro in traceback.extract_tb(tb)
    ]


def _causas(exc: BaseException) -> list[str]:
    causas: list[str] = []
    vistas = {id(exc)}
    atual = exc.__cause__ or exc.__context__
    while atual is not None and id(atual) not in vistas and len(causas) < MAXIMO_DE_CAUSAS:
        vistas.add(id(atual))
        causas.append(_nome_da_classe(atual))
        atual = atual.__cause__ or atual.__context__
    return causas


def descrever_excecao(exc: BaseException, tb: TracebackType | None = None) -> dict[str, Any]:
    """Tipo, pilha e causas da exceção, sem a mensagem."""
    return {
        "type": _nome_da_classe(exc),
        "stack": _pilha(tb if tb is not None else exc.__traceback__),
        "causes": _causas(exc),
    }


class JsonFormatter(logging.Formatter):
    """Uma linha JSON por registro, com chaves fixas e extras de uma lista permitida."""

    def format(self, record: logging.LogRecord) -> str:
        criado = datetime.fromtimestamp(record.created, tz=UTC)
        dados: dict[str, Any] = {
            "timestamp": criado.strftime("%Y-%m-%dT%H:%M:%S") + f".{int(record.msecs):03d}Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None) or get_request_id(),
        }
        for campo in CAMPOS_EXTRAS:
            if campo in record.__dict__:
                dados[campo] = record.__dict__[campo]
        if record.exc_info and record.exc_info[1] is not None:
            dados["exception"] = descrever_excecao(record.exc_info[1], record.exc_info[2])
        # exc_text e stack_info são descartados de propósito: trazem a mensagem e o código-fonte.
        return json.dumps(dados, ensure_ascii=False, default=str)
