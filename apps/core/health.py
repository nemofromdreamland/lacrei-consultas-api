"""Verificação do banco para o health (ADR 0006). Sem SQL próprio: só a API de conexão."""

import logging

from django.db import Error as DatabaseError
from django.db import connection

logger = logging.getLogger("api.health")


def banco_disponivel() -> bool:
    """True se a conexão abre (limite de 3 s do connect_timeout) e responde."""
    try:
        connection.ensure_connection()
        if connection.is_usable():
            return True
    except DatabaseError:
        # Sem host, usuário, senha nem mensagem do driver no log.
        logger.warning("Banco de dados indisponível na verificação de saúde.")
        return False
    logger.warning("Conexão com o banco de dados não está utilizável.")
    return False
