"""Gateway de pagamentos: porta, mock e sandbox da Asaas (research.md R2, R4)."""

from django.conf import settings

from apps.pagamentos.gateway.mock import GatewayMock
from apps.pagamentos.gateway.porta import GatewayPagamentos


def obter_gateway() -> GatewayPagamentos:
    """Gateway escolhido por `ASAAS_AMBIENTE`, lido a cada chamada (uma instância por pedido)."""
    if settings.ASAAS_AMBIENTE == "mock":
        return GatewayMock()
    # Import local: o sandbox só é carregado quando configurado.
    from apps.pagamentos.gateway.asaas import GatewayAsaasSandbox

    return GatewayAsaasSandbox(settings.ASAAS_API_KEY)
