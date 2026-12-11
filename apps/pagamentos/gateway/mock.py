"""Gateway de pagamentos sem estado e sem rede: o padrão em todos os ambientes (R2, FR-025).

Cada resposta é derivada do pedido, com identificadores aleatórios e link em domínio reservado
(`.invalid`, RFC 2606). Sem estado, funciona igual com mais de um worker do gunicorn.
"""

from uuid import uuid4

from apps.pagamentos.gateway.porta import (
    CobrancaRemota,
    GatewayPagamentos,
    GatewayRecusou,
    PedidoCobranca,
)

FORMAS_ACEITAS = ("pix", "boleto")


def _sufixo() -> str:
    return uuid4().hex[:12]


class GatewayMock(GatewayPagamentos):
    """Responde como a Asaas responderia, sem guardar nada e sem abrir conexão."""

    def criar_cliente(self, nome: str, documento: str) -> str:
        return f"cus_mock_{_sufixo()}"

    def buscar_cobranca_por_referencia(self, referencia: str) -> CobrancaRemota | None:
        return None

    def criar_cobranca(self, pedido: PedidoCobranca) -> CobrancaRemota:
        # Recusa, como a Asaas, o que a porta não aceita; a regra continua no serviço.
        if pedido.forma not in FORMAS_ACEITAS or pedido.valor_profissional >= pedido.valor:
            raise GatewayRecusou(status=400)
        identificador = f"pay_mock_{_sufixo()}"
        return CobrancaRemota(
            id=identificador,
            situacao_asaas="PENDING",
            link=f"https://pagamento.mock.invalid/i/{identificador}",
        )

    def cancelar_cobranca(self, asaas_id: str) -> None:
        return None
