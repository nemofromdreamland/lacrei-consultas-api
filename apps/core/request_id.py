"""Identificador da requisição (X-Request-ID), ADR 0005."""

import re
import uuid
from contextvars import ContextVar

HEADER = "X-Request-ID"
META_KEY = "HTTP_X_REQUEST_ID"
FORA_DE_REQUISICAO = "-"

_PADRAO = re.compile(r"[A-Za-z0-9._-]{1,128}", re.ASCII)

current_request_id: ContextVar[str | None] = ContextVar("current_request_id", default=None)


def get_request_id() -> str:
    """Identificador da requisição atual, ou "-" fora de requisição."""
    return current_request_id.get() or FORA_DE_REQUISICAO


def is_valid_request_id(valor: str | None) -> bool:
    return valor is not None and _PADRAO.fullmatch(valor) is not None


def generate_request_id() -> str:
    """UUID4 em texto minúsculo com hifens (36 caracteres)."""
    return str(uuid.uuid4())


def resolve_request_id(recebido: str | None) -> str:
    """Reaproveita o valor recebido se for válido; senão, gera um novo."""
    return recebido if is_valid_request_id(recebido) else generate_request_id()
