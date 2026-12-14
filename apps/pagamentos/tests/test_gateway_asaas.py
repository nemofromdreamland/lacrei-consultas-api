"""Gateway do sandbox da Asaas, sempre com `urlopen` substituído: nenhum teste chama a rede.

Cobre a tradução de pedidos e respostas (R1), o tratamento de erros sem vazar dados (R3,
armadilha 3) e o prazo total de 10 s por pedido da API (R3, armadilha 4).
"""

import io
import json
import urllib.error
from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, override_settings

from apps.pagamentos.constants import ASAAS_URL_SANDBOX
from apps.pagamentos.gateway import obter_gateway
from apps.pagamentos.gateway.asaas import GatewayAsaasSandbox
from apps.pagamentos.gateway.porta import (
    CobrancaRemota,
    CobrancaRemotaInexistente,
    GatewayFalhou,
    GatewayIndisponivel,
    GatewayRecusou,
    GatewayTempoEsgotado,
    PedidoCobranca,
)
from apps.pagamentos.tests.utils import CARTEIRA_TESTE, CPFS_VALIDOS

CHAVE = "chave-ficticia-do-sandbox"
URLOPEN = "apps.pagamentos.gateway.asaas.urllib.request.urlopen"
MONOTONIC = "apps.pagamentos.gateway.asaas.time.monotonic"

COBRANCA_ASAAS = {
    "object": "payment",
    "id": "pay_080225913252",
    "status": "PENDING",
    "invoiceUrl": "https://sandbox.asaas.com/i/080225913252",
    "deleted": False,
}


def pedido(**sobrescritos) -> PedidoCobranca:
    dados = {
        "cliente_id": "cus_000005219613",
        "forma": "pix",
        "valor": Decimal("150.00"),
        "vencimento": date(2026, 12, 14),
        "referencia": "9b2e4c1a-7f3d-4e8b-a1c2-5d6e7f8a9b0c.1",
        "carteira": CARTEIRA_TESTE,
        "valor_profissional": Decimal("120.00"),
    }
    dados.update(sobrescritos)
    return PedidoCobranca(**dados)


class _Resposta:
    """Resposta mínima de `urlopen`: `read()`, `status` e gerenciador de contexto."""

    def __init__(self, corpo: bytes, status: int = 200):
        self._corpo = corpo
        self.status = status

    def read(self) -> bytes:
        return self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _Urlopen:
    """Dublê de `urlopen`: guarda cada `Request` e `timeout` e devolve ou levanta em ordem."""

    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def __call__(self, pedido, timeout=None):
        self.chamadas.append((pedido, timeout))
        resposta = self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        if isinstance(resposta, BaseException):
            raise resposta
        if isinstance(resposta, bytes):
            return _Resposta(resposta)
        return _Resposta(json.dumps(resposta).encode("utf-8"))

    @property
    def pedido(self):
        return self.chamadas[-1][0]

    def corpo(self, indice: int = -1) -> dict:
        return json.loads(self.chamadas[indice][0].data)


def http_error(status: int, corpo: bytes = b"{}") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        f"{ASAAS_URL_SANDBOX}/payments", status, "erro", None, io.BytesIO(corpo)
    )


class GatewayAsaasSandboxTests(SimpleTestCase):
    def executar(self, operacao, *respostas):
        """Roda `operacao(gateway)` com `urlopen` substituído e devolve (resultado, falso)."""
        falso = _Urlopen(*respostas)
        with mock.patch(URLOPEN, falso):
            resultado = operacao(GatewayAsaasSandbox(CHAVE))
        return resultado, falso

    def test_todas_as_chamadas_vao_para_o_endereco_do_sandbox(self):
        operacoes = {
            "criar_cliente": (lambda g: g.criar_cliente("Pessoa", CPFS_VALIDOS[0]), {"id": "c"}),
            "buscar": (lambda g: g.buscar_cobranca_por_referencia("ref.1"), {"data": []}),
            "criar_cobranca": (lambda g: g.criar_cobranca(pedido()), COBRANCA_ASAAS),
            "cancelar": (lambda g: g.cancelar_cobranca("pay_1"), {"deleted": True}),
        }
        for nome, (operacao, resposta) in operacoes.items():
            with self.subTest(nome):
                _, falso = self.executar(operacao, resposta)

                self.assertEqual(len(falso.chamadas), 1)
                self.assertTrue(falso.pedido.full_url.startswith(f"{ASAAS_URL_SANDBOX}/"))
                self.assertEqual(falso.pedido.host, "api-sandbox.asaas.com")
                self.assertEqual(falso.pedido.type, "https")

    @override_settings(APP_VERSION="abc1234")
    def test_envia_access_token_user_agent_e_json(self):
        _, falso = self.executar(lambda g: g.criar_cobranca(pedido()), COBRANCA_ASAAS)

        cabecalhos = {nome.lower(): valor for nome, valor in falso.pedido.header_items()}
        self.assertEqual(cabecalhos["access_token"], CHAVE)
        self.assertEqual(cabecalhos["user-agent"], "lacrei-consultas-api/abc1234")
        self.assertEqual(cabecalhos["content-type"], "application/json")
        self.assertEqual(cabecalhos["accept"], "application/json")

    def test_criar_cliente_envia_nome_documento_e_notificacao_desligada(self):
        identificador, falso = self.executar(
            lambda g: g.criar_cliente("Pessoa Pagadora", CPFS_VALIDOS[0]),
            {"object": "customer", "id": "cus_000005219613"},
        )

        self.assertEqual(identificador, "cus_000005219613")
        self.assertEqual(falso.pedido.get_method(), "POST")
        self.assertEqual(falso.pedido.full_url, f"{ASAAS_URL_SANDBOX}/customers")
        self.assertEqual(
            falso.corpo(),
            {"name": "Pessoa Pagadora", "cpfCnpj": CPFS_VALIDOS[0], "notificationDisabled": True},
        )

    def test_criar_cobranca_envia_forma_valor_vencimento_referencia_e_split_de_valor_fixo(self):
        remota, falso = self.executar(
            lambda g: g.criar_cobranca(
                pedido(valor=Decimal("99.99"), valor_profissional=Decimal("79.99"))
            ),
            COBRANCA_ASAAS,
        )

        self.assertEqual(
            remota,
            CobrancaRemota(
                id="pay_080225913252",
                link="https://sandbox.asaas.com/i/080225913252",
            ),
        )
        self.assertEqual(falso.pedido.get_method(), "POST")
        self.assertEqual(falso.pedido.full_url, f"{ASAAS_URL_SANDBOX}/payments")
        self.assertEqual(
            falso.corpo(),
            {
                "customer": "cus_000005219613",
                "billingType": "PIX",
                "value": 99.99,
                "dueDate": "2026-12-14",
                "externalReference": "9b2e4c1a-7f3d-4e8b-a1c2-5d6e7f8a9b0c.1",
                "split": [{"walletId": str(CARTEIRA_TESTE), "fixedValue": 79.99}],
            },
        )
        self.assertNotIn(b"percentualValue", falso.pedido.data)

    def test_resposta_sem_status_nao_vira_erro(self):
        # O serviço só lê o id e o link; a situação na Asaas não faz parte da porta (T047).
        sem_status = {chave: v for chave, v in COBRANCA_ASAAS.items() if chave != "status"}

        remota, _ = self.executar(lambda g: g.criar_cobranca(pedido()), sem_status)

        self.assertEqual(
            remota,
            CobrancaRemota(id="pay_080225913252", link="https://sandbox.asaas.com/i/080225913252"),
        )

    def test_nunca_envia_undefined_nem_credit_card(self):
        for forma, esperado in (("pix", "PIX"), ("boleto", "BOLETO")):
            with self.subTest(forma=forma):
                _, falso = self.executar(
                    lambda g, forma=forma: g.criar_cobranca(pedido(forma=forma)),
                    COBRANCA_ASAAS,
                )
                self.assertEqual(falso.corpo()["billingType"], esperado)

        for forma in ("credit_card", "CREDIT_CARD", "undefined", "UNDEFINED", ""):
            with self.subTest(forma=forma):
                falso = _Urlopen(COBRANCA_ASAAS)
                with mock.patch(URLOPEN, falso), self.assertRaises(GatewayRecusou):
                    GatewayAsaasSandbox(CHAVE).criar_cobranca(pedido(forma=forma))
                self.assertEqual(falso.chamadas, [])

    def test_buscar_por_referencia_usa_query_string_e_ignora_removidas(self):
        removida = {**COBRANCA_ASAAS, "id": "pay_removida", "deleted": True}
        ativa = {**COBRANCA_ASAAS, "id": "pay_ativa"}
        referencia = "9b2e4c1a-7f3d-4e8b-a1c2-5d6e7f8a9b0c.1&x=1"

        remota, falso = self.executar(
            lambda g: g.buscar_cobranca_por_referencia(referencia),
            {"object": "list", "data": [removida, ativa]},
        )

        self.assertEqual(remota.id, "pay_ativa")
        self.assertEqual(falso.pedido.get_method(), "GET")
        self.assertEqual(
            falso.pedido.full_url,
            f"{ASAAS_URL_SANDBOX}/payments?externalReference="
            "9b2e4c1a-7f3d-4e8b-a1c2-5d6e7f8a9b0c.1%26x%3D1",
        )
        self.assertIsNone(falso.pedido.data)

        nenhuma, _ = self.executar(
            lambda g: g.buscar_cobranca_por_referencia(referencia), {"data": [removida]}
        )
        self.assertIsNone(nenhuma)

    def test_cancelar_usa_delete_e_404_vira_cobranca_inexistente(self):
        resultado, falso = self.executar(
            lambda g: g.cancelar_cobranca("pay_080225913252"),
            {"deleted": True, "id": "pay_080225913252"},
        )

        self.assertIsNone(resultado)
        self.assertEqual(falso.pedido.get_method(), "DELETE")
        self.assertEqual(falso.pedido.full_url, f"{ASAAS_URL_SANDBOX}/payments/pay_080225913252")

        with self.assertRaises(CobrancaRemotaInexistente):
            self.executar(lambda g: g.cancelar_cobranca("pay_080225913252"), http_error(404))

    def test_4xx_vira_recusa_com_status(self):
        for status in (400, 401, 403, 404, 422):
            with self.subTest(status=status), self.assertRaises(GatewayRecusou) as erro:
                self.executar(lambda g: g.criar_cobranca(pedido()), http_error(status))
            self.assertEqual(erro.exception.status, status)

    def test_5xx_url_error_e_json_ilegivel_viram_indisponivel(self):
        casos = {
            "500": http_error(500),
            "503": http_error(503),
            "conexão recusada": urllib.error.URLError(ConnectionRefusedError()),
            "conexão caída": ConnectionResetError(),
            "não é JSON": b"<html>erro</html>",
            "JSON que não é objeto": b"[]",
            "sem o campo id": {"status": "PENDING", "invoiceUrl": "https://x"},
            "id vazio": {**COBRANCA_ASAAS, "id": ""},
        }
        for nome, resposta in casos.items():
            with self.subTest(nome), self.assertRaises(GatewayIndisponivel):
                self.executar(lambda g: g.criar_cobranca(pedido()), resposta)

    def test_timeout_vira_tempo_esgotado(self):
        casos = {
            "TimeoutError": TimeoutError(),
            "URLError com timeout": urllib.error.URLError(TimeoutError()),
        }
        for nome, erro in casos.items():
            with self.subTest(nome), self.assertRaises(GatewayTempoEsgotado):
                self.executar(lambda g: g.criar_cliente("Pessoa", CPFS_VALIDOS[0]), erro)

    def test_timeout_de_cada_chamada_e_o_que_resta_do_prazo_de_10_s(self):
        relogio = [100.0]
        falso = _Urlopen({"id": "cus_1"})
        with mock.patch(MONOTONIC, lambda: relogio[0]), mock.patch(URLOPEN, falso):
            gateway = GatewayAsaasSandbox(CHAVE)
            gateway.criar_cliente("Pessoa", CPFS_VALIDOS[0])
            relogio[0] = 103.5
            gateway.criar_cliente("Pessoa", CPFS_VALIDOS[0])
            relogio[0] = 109.6
            gateway.criar_cliente("Pessoa", CPFS_VALIDOS[0])

        timeouts = [timeout for _, timeout in falso.chamadas]
        self.assertEqual(timeouts[0], 10)
        self.assertAlmostEqual(timeouts[1], 6.5)
        self.assertEqual(timeouts[2], 1)

    def test_prazo_esgotado_nao_chama_a_asaas(self):
        relogio = [100.0]
        falso = _Urlopen({"id": "cus_1"})
        with mock.patch(MONOTONIC, lambda: relogio[0]), mock.patch(URLOPEN, falso):
            gateway = GatewayAsaasSandbox(CHAVE)
            for instante in (110.0, 125.0):
                relogio[0] = instante
                with self.subTest(instante=instante), self.assertRaises(GatewayTempoEsgotado):
                    gateway.criar_cliente("Pessoa", CPFS_VALIDOS[0])

        self.assertEqual(falso.chamadas, [])

    def test_log_de_erro_nao_tem_url_corpo_chave_nem_documento(self):
        corpo_asaas = (
            b'{"errors":[{"code":"invalid_cpfCnpj","description":"CPF 52998224725 invalido"}]}'
        )
        casos = {
            "4xx com corpo": http_error(400, corpo_asaas),
            "5xx com corpo": http_error(500, corpo_asaas),
            "URLError": urllib.error.URLError(f"{ASAAS_URL_SANDBOX}/customers {CHAVE}"),
            "JSON ilegível": b"<html>pessoa pagadora</html>",
        }
        proibidos = (
            ASAAS_URL_SANDBOX,
            "asaas.com",
            CHAVE,
            CPFS_VALIDOS[0],
            "Pessoa Pagadora",
            "invalid_cpfCnpj",
            "invalido",
            "<html>",
        )
        for nome, resposta in casos.items():
            with (
                self.subTest(nome),
                self.assertLogs("api.pagamentos", "WARNING") as logs,
                self.assertRaises(GatewayFalhou) as erro,
            ):
                self.executar(
                    lambda g: g.criar_cliente("Pessoa Pagadora", CPFS_VALIDOS[0]), resposta
                )
            texto = "\n".join(logs.output) + repr(erro.exception) + str(erro.exception.__cause__)
            self.assertIn("operacao=criar_cliente", texto)
            for proibido in proibidos:
                self.assertNotIn(proibido, texto)
            self.assertIsNone(erro.exception.__cause__)
            # Nenhuma exceção original (com URL ou corpo) fica presa à da porta.
            self.assertTrue(
                erro.exception.__context__ is None or erro.exception.__suppress_context__
            )

    @override_settings(ASAAS_AMBIENTE="sandbox", ASAAS_API_KEY="chave-ficticia")
    def test_obter_gateway_com_sandbox_devolve_o_gateway_da_asaas(self):
        falso = _Urlopen({})
        with mock.patch(URLOPEN, falso):
            gateway = obter_gateway()

        self.assertIsInstance(gateway, GatewayAsaasSandbox)
        self.assertNotIn("chave-ficticia", repr(gateway))
        self.assertEqual(falso.chamadas, [])
