"""Gateway do sandbox da Asaas com `urllib` da biblioteca padrão (research.md R1, R3, R5, R7).

O endereço é só o do sandbox, fixo em `ASAAS_URL_SANDBOX`: não há parâmetro nem variável que
aponte para outro endereço (FR-024). Todas as chamadas de um pedido da API dividem o prazo de
`PRAZO_ASAAS_SEGUNDOS` (R3); por isso o serviço cria uma instância por pedido.

Erros (armadilha 3 do tasks.md): `HTTPError` e `URLError` carregam o endereço e às vezes o corpo
da Asaas. Nada disso vai para log ou mensagem: o log tem só a operação, o tipo da exceção e o
status, e a exceção da porta é levantada com `from None`.
"""

import http.client
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal
from typing import Any, NoReturn

from django.conf import settings

from apps.pagamentos.constants import ASAAS_URL_SANDBOX, PRAZO_ASAAS_SEGUNDOS
from apps.pagamentos.gateway.porta import (
    CobrancaRemota,
    CobrancaRemotaInexistente,
    GatewayIndisponivel,
    GatewayPagamentos,
    GatewayRecusou,
    GatewayTempoEsgotado,
    PedidoCobranca,
)

logger = logging.getLogger("api.pagamentos")

# Única tradução aceita: nunca UNDEFINED (deixaria escolher cartão) nem CREDIT_CARD (FR-005).
FORMAS_ASAAS = {"pix": "PIX", "boleto": "BOLETO"}

TIMEOUT_MINIMO_SEGUNDOS = 1.0


def _valor(valor: Decimal) -> float:
    """Valor em reais como número JSON com 2 casas (o `json` não serializa `Decimal`)."""
    return float(valor.quantize(Decimal("0.01")))


class GatewayAsaasSandbox(GatewayPagamentos):
    """Implementação da porta que chama a API v3 do sandbox da Asaas."""

    def __init__(self, chave: str) -> None:
        self._chave = chave
        self._inicio = time.monotonic()

    def __repr__(self) -> str:
        # Sem a chave: o objeto pode aparecer em traceback.
        return f"{type(self).__name__}()"

    # Operações da porta

    def criar_cliente(self, nome: str, documento: str) -> str:
        corpo = {"name": nome, "cpfCnpj": documento, "notificationDisabled": True}
        resposta = self._chamar("criar_cliente", "POST", "/customers", corpo=corpo)
        return self._texto(resposta, "id", "criar_cliente")

    def buscar_cobranca_por_referencia(self, referencia: str) -> CobrancaRemota | None:
        operacao = "buscar_cobranca_por_referencia"
        resposta = self._chamar(
            operacao, "GET", "/payments", query={"externalReference": referencia}
        )
        lista = resposta.get("data")
        if not isinstance(lista, list):
            self._ilegivel(operacao)
        for item in lista:
            if not isinstance(item, dict):
                self._ilegivel(operacao)
            if not item.get("deleted", False):
                return self._cobranca_remota(item, operacao)
        return None

    def criar_cobranca(self, pedido: PedidoCobranca) -> CobrancaRemota:
        forma = FORMAS_ASAAS.get(pedido.forma)
        if forma is None:
            raise GatewayRecusou(status=400)
        corpo = {
            "customer": pedido.cliente_id,
            "billingType": forma,
            "value": _valor(pedido.valor),
            "dueDate": pedido.vencimento.isoformat(),
            "externalReference": pedido.referencia,
            "split": [
                {
                    "walletId": str(pedido.carteira),
                    "fixedValue": _valor(pedido.valor_profissional),
                }
            ],
        }
        resposta = self._chamar("criar_cobranca", "POST", "/payments", corpo=corpo)
        return self._cobranca_remota(resposta, "criar_cobranca")

    def cancelar_cobranca(self, asaas_id: str) -> None:
        caminho = f"/payments/{urllib.parse.quote(asaas_id, safe='')}"
        try:
            self._chamar("cancelar_cobranca", "DELETE", caminho)
        except GatewayRecusou as erro:
            if erro.status == 404:
                raise CobrancaRemotaInexistente from None
            raise

    # Chamada HTTP

    def _chamar(
        self,
        operacao: str,
        metodo: str,
        caminho: str,
        corpo: dict[str, Any] | None = None,
        query: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Faz uma chamada dentro do prazo e devolve o JSON da resposta, ou levanta a porta."""
        restante = PRAZO_ASAAS_SEGUNDOS - (time.monotonic() - self._inicio)
        if restante <= 0:
            logger.warning("Prazo da Asaas esgotado antes da chamada. operacao=%s", operacao)
            raise GatewayTempoEsgotado
        url = f"{ASAAS_URL_SANDBOX}{caminho}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        pedido = urllib.request.Request(  # noqa: S310 (endereço https fixo do sandbox)
            url,
            data=dados,
            method=metodo,
            headers={
                "access_token": self._chave,
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": f"lacrei-consultas-api/{settings.APP_VERSION}",
            },
        )
        try:
            with urllib.request.urlopen(  # noqa: S310 (endereço https fixo do sandbox)
                pedido, timeout=max(TIMEOUT_MINIMO_SEGUNDOS, restante)
            ) as resposta:
                conteudo = resposta.read()
        except urllib.error.HTTPError as erro:
            status = erro.code
            erro.close()
            self._registrar(operacao, erro, status)
            if 400 <= status < 500:
                raise GatewayRecusou(status=status) from None
            raise GatewayIndisponivel from None
        except TimeoutError as erro:
            self._registrar(operacao, erro)
            raise GatewayTempoEsgotado from None
        except urllib.error.URLError as erro:
            self._registrar(operacao, erro)
            if isinstance(erro.reason, TimeoutError):
                raise GatewayTempoEsgotado from None
            raise GatewayIndisponivel from None
        except (OSError, http.client.HTTPException) as erro:
            self._registrar(operacao, erro)
            raise GatewayIndisponivel from None

        # Fora do `except`: o JSONDecodeError guarda o corpo inteiro e não pode virar contexto.
        try:
            resultado = json.loads(conteudo)
        except ValueError:
            resultado = None
        if not isinstance(resultado, dict):
            self._ilegivel(operacao)
        return resultado

    # Leitura da resposta

    def _cobranca_remota(self, dados: dict[str, Any], operacao: str) -> CobrancaRemota:
        return CobrancaRemota(
            id=self._texto(dados, "id", operacao),
            situacao_asaas=self._texto(dados, "status", operacao),
            link=self._texto(dados, "invoiceUrl", operacao),
            removida=bool(dados.get("deleted", False)),
        )

    def _texto(self, dados: dict[str, Any], campo: str, operacao: str) -> str:
        valor = dados.get(campo)
        if not isinstance(valor, str) or not valor:
            self._ilegivel(operacao)
        return valor

    @staticmethod
    def _ilegivel(operacao: str) -> NoReturn:
        logger.warning("Resposta ilegível da Asaas. operacao=%s", operacao)
        raise GatewayIndisponivel

    @staticmethod
    def _registrar(operacao: str, erro: BaseException, status: int | None = None) -> None:
        # Só operação, tipo e status: a exceção original carrega URL e às vezes o corpo.
        logger.warning(
            "Falha na chamada à Asaas. operacao=%s erro=%s status=%s",
            operacao,
            type(erro).__name__,
            status if status is not None else "-",
        )
