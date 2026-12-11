"""Porta de pagamentos: as operações que o serviço pede à Asaas (research.md R2).

Tipos do próprio app, nunca JSON da Asaas. As regras de negócio (valor, divisão, vencimento,
transições) ficam no serviço (FR-026); a implementação da porta só traduz pedido e resposta. O
documento da pessoa pagadora é só argumento de `criar_cliente`: nunca vira atributo de nenhum
objeto daqui, para não aparecer em `repr`, log ou traceback.
"""

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class PedidoCobranca:
    """O que a Asaas precisa para criar a cobrança com a divisão de valor fixo (R5)."""

    cliente_id: str
    forma: str  # "pix" ou "boleto"
    valor: Decimal
    vencimento: date
    referencia: str
    carteira: uuid.UUID
    valor_profissional: Decimal


@dataclass(frozen=True)
class CobrancaRemota:
    """A cobrança como a Asaas a devolve, só com o que o serviço usa."""

    id: str
    situacao_asaas: str
    link: str
    removida: bool = False


class GatewayFalhou(Exception):
    """Base dos erros da porta. Nunca carrega texto, URL ou corpo da Asaas."""


class GatewayIndisponivel(GatewayFalhou):
    """Falha de rede, resposta 5xx ou resposta ilegível."""


class GatewayTempoEsgotado(GatewayFalhou):
    """O prazo total do pedido acabou antes da resposta (R3)."""


class GatewayRecusou(GatewayFalhou):
    """A Asaas recusou o pedido (4xx). Guarda só o status HTTP."""

    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


class CobrancaRemotaInexistente(GatewayFalhou):
    """A cobrança não existe (mais) na Asaas: 404 no cancelamento (R6)."""


class GatewayPagamentos(ABC):
    """Operações de pagamento que o serviço usa; uma instância por pedido da API."""

    @abstractmethod
    def criar_cliente(self, nome: str, documento: str) -> str:
        """Cria a pessoa pagadora na Asaas e devolve o `id` do cliente."""

    @abstractmethod
    def buscar_cobranca_por_referencia(self, referencia: str) -> CobrancaRemota | None:
        """Devolve a cobrança não removida com a referência (`externalReference`), se houver."""

    @abstractmethod
    def criar_cobranca(self, pedido: PedidoCobranca) -> CobrancaRemota:
        """Cria a cobrança com a divisão para a carteira da pessoa profissional."""

    @abstractmethod
    def cancelar_cobranca(self, asaas_id: str) -> None:
        """Remove a cobrança na Asaas; levanta `CobrancaRemotaInexistente` se ela não existir."""
