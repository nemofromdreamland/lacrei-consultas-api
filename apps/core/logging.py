import logging

from apps.core.request_id import get_request_id


class RequestIdFilter(logging.Filter):
    """Injeta record.request_id (valor atual ou "-") em todo registro de log."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id()
        return True
