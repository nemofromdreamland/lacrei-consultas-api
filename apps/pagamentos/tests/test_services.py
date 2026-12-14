"""Testes das regras de pagamento, sem HTTP (spec 006, data-model.md "Serviços").

Nenhum teste chama a rede: o gateway é um dublê que registra as chamadas.
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from django.test import SimpleTestCase, TestCase, override_settings

from apps.consultas.models import Consulta
from apps.consultas.tests.utils import consulta_no_banco
from apps.core.exceptions import ConflictError, GatewayError
from apps.pagamentos.gateway.porta import (
    CobrancaRemota,
    CobrancaRemotaInexistente,
    GatewayIndisponivel,
    GatewayPagamentos,
    GatewayRecusou,
    GatewayTempoEsgotado,
    PedidoCobranca,
)
from apps.pagamentos.models import Cobranca
from apps.pagamentos.services import (
    FUSO_VENCIMENTO,
    MENSAGEM_COBRANCA_ATIVA,
    MENSAGEM_CONSULTA_CANCELADA_COBRANCA,
    MENSAGEM_CONSULTA_INICIADA_COBRANCA,
    MENSAGEM_SEM_CONTA,
    calcular_divisao,
    calcular_vencimento,
    criar_cobranca,
)
from apps.pagamentos.tests.utils import (
    CARTEIRA_TESTE,
    CPFS_VALIDOS,
    cobranca_no_banco,
    conta_no_banco,
)
from apps.profissionais.tests.utils import criar_no_banco


def _sp(ano: int, mes: int, dia: int, hora: int = 10, minuto: int = 0) -> datetime:
    """Data e hora de Brasília."""
    return datetime(ano, mes, dia, hora, minuto, tzinfo=FUSO_VENCIMENTO)


class CalculoDaDivisaoTests(SimpleTestCase):
    def test_divisao_soma_o_valor_ao_centavo(self):
        # De R$ 10,00 a R$ 5.000,00 em passos de R$ 7,13, que geram fração de centavo.
        for centavos in [*range(1000, 500001, 713), 500000]:
            valor = Decimal(centavos).scaleb(-2)
            for percentual in (1, 33, 80, 99):
                with self.subTest(valor=valor, percentual=percentual):
                    profissional, lacrei = calcular_divisao(valor, percentual)
                    self.assertEqual(profissional + lacrei, valor)
                    self.assertIsInstance(profissional, Decimal)
                    self.assertIsInstance(lacrei, Decimal)
                    self.assertEqual(profissional.as_tuple().exponent, -2)
                    self.assertEqual(lacrei.as_tuple().exponent, -2)
                    self.assertGreaterEqual(lacrei, Decimal("0.00"))

    def test_divisao_arredonda_a_parte_profissional_para_baixo(self):
        self.assertEqual(
            calcular_divisao(Decimal("99.99"), 80), (Decimal("79.99"), Decimal("20.00"))
        )

    def test_divisao_com_valor_exato(self):
        self.assertEqual(
            calcular_divisao(Decimal("150.00"), 80), (Decimal("120.00"), Decimal("30.00"))
        )


class CalculoDoVencimentoTests(SimpleTestCase):
    def test_vencimento_tres_dias_depois_do_pedido(self):
        agora = _sp(2026, 12, 11)
        inicio = _sp(2026, 12, 20)
        self.assertEqual(calcular_vencimento(inicio, agora), date(2026, 12, 14))

    def test_vencimento_limitado_a_data_da_consulta(self):
        agora = _sp(2026, 12, 11)
        inicio = _sp(2026, 12, 12, hora=9)
        self.assertEqual(calcular_vencimento(inicio, agora), date(2026, 12, 12))

    def test_vencimento_no_mesmo_dia_quando_a_consulta_e_hoje(self):
        agora = _sp(2026, 12, 11, hora=8)
        inicio = _sp(2026, 12, 11, hora=18)
        self.assertEqual(calcular_vencimento(inicio, agora), date(2026, 12, 11))

    def test_vencimento_usa_o_fuso_de_sao_paulo(self):
        # 23:30 de Brasília em 11/12 = 02:30 UTC de 12/12: "hoje" ainda é 11/12.
        agora = datetime(2026, 12, 12, 2, 30, tzinfo=UTC)
        self.assertEqual(agora.astimezone(FUSO_VENCIMENTO).day, 11)
        inicio_longe = _sp(2026, 12, 30)
        self.assertEqual(calcular_vencimento(inicio_longe, agora), date(2026, 12, 14))
        # Consulta às 23:50 de Brasília em 11/12 (02:50 UTC de 12/12): vence em 11/12.
        inicio_hoje = datetime(2026, 12, 12, 2, 50, tzinfo=UTC)
        self.assertEqual(calcular_vencimento(inicio_hoje, agora), date(2026, 12, 11))


# "Agora" fixo dos testes de serviço: 11/12/2026, 10:00 de Brasília.
AGORA = _sp(2026, 12, 11)
INICIO_CONSULTA = AGORA + timedelta(days=5)
NOME_PESSOA_ATENDIDA = "Nome Social Ficticio"
DOCUMENTO = CPFS_VALIDOS[0]


class GatewayDuble(GatewayPagamentos):
    """Registra as chamadas; `falhas` diz que operação levanta que exceção."""

    def __init__(self, orfa: CobrancaRemota | None = None, falhas: dict | None = None) -> None:
        self.chamadas: list[tuple] = []
        self.orfa = orfa
        self.falhas = falhas or {}

    def _registrar(self, operacao: str, *argumentos) -> None:
        self.chamadas.append((operacao, *argumentos))
        if operacao in self.falhas:
            raise self.falhas[operacao]

    @property
    def operacoes(self) -> list[str]:
        return [chamada[0] for chamada in self.chamadas]

    def criar_cliente(self, nome: str, documento: str) -> str:
        self._registrar("criar_cliente", nome, documento)
        return "cus_duble_000001"

    def buscar_cobranca_por_referencia(self, referencia: str) -> CobrancaRemota | None:
        self._registrar("buscar_cobranca_por_referencia", referencia)
        return self.orfa

    def criar_cobranca(self, pedido: PedidoCobranca) -> CobrancaRemota:
        self._registrar("criar_cobranca", pedido)
        identificador = f"pay_duble_{uuid.uuid4().hex[:12]}"
        return CobrancaRemota(
            id=identificador,
            situacao_asaas="PENDING",
            link=f"https://pagamento.mock.invalid/i/{identificador}",
        )

    def cancelar_cobranca(self, asaas_id: str) -> None:
        self._registrar("cancelar_cobranca", asaas_id)


class CriarCobrancaTests(TestCase):
    def setUp(self):
        self.profissional = criar_no_banco()
        self.conta = conta_no_banco(self.profissional)
        self.consulta = self.nova_consulta()

    def nova_consulta(self, **campos) -> Consulta:
        campos.setdefault("inicio", INICIO_CONSULTA)
        campos.setdefault("nome_social_pessoa_atendida", NOME_PESSOA_ATENDIDA)
        return consulta_no_banco(self.profissional, **campos)

    def criar(self, gateway=None, consulta=None, **dados) -> Cobranca:
        corpo = {
            "consulta": consulta or self.consulta,
            "valor": Decimal("150.00"),
            "forma_pagamento": "pix",
            "cpf_cnpj_pagador": DOCUMENTO,
        }
        corpo.update(dados)
        return criar_cobranca(corpo, AGORA, gateway if gateway is not None else GatewayDuble())

    def test_cria_cobranca_pendente_com_divisao_vencimento_e_ids_da_asaas(self):
        gateway = GatewayDuble()
        cobranca = self.criar(gateway)
        cobranca.refresh_from_db()
        pedido = gateway.chamadas[-1][1]
        self.assertEqual(cobranca.situacao, "pendente")
        self.assertEqual(cobranca.valor, Decimal("150.00"))
        self.assertEqual(cobranca.forma_pagamento, "pix")
        self.assertEqual(cobranca.percentual_profissional, 80)
        self.assertEqual(cobranca.valor_profissional, Decimal("120.00"))
        self.assertEqual(cobranca.valor_lacrei, Decimal("30.00"))
        self.assertEqual(cobranca.vencimento, date(2026, 12, 14))
        self.assertEqual(cobranca.carteira_profissional, CARTEIRA_TESTE)
        self.assertEqual(cobranca.asaas_cliente_id, "cus_duble_000001")
        self.assertTrue(cobranca.asaas_id.startswith("pay_duble_"))
        self.assertEqual(
            cobranca.link_pagamento, f"https://pagamento.mock.invalid/i/{cobranca.asaas_id}"
        )
        self.assertIsNone(cobranca.data_pagamento)
        self.assertEqual(
            pedido,
            PedidoCobranca(
                cliente_id="cus_duble_000001",
                forma="pix",
                valor=Decimal("150.00"),
                vencimento=date(2026, 12, 14),
                referencia=f"{self.consulta.pk}.1",
                carteira=CARTEIRA_TESTE,
                valor_profissional=Decimal("120.00"),
            ),
        )

    def test_chama_a_porta_na_ordem_cliente_busca_criacao(self):
        gateway = GatewayDuble()
        self.criar(gateway)
        self.assertEqual(
            gateway.operacoes,
            ["criar_cliente", "buscar_cobranca_por_referencia", "criar_cobranca"],
        )

    def test_cliente_recebe_o_nome_social_da_pessoa_atendida(self):
        gateway = GatewayDuble()
        self.criar(gateway)
        self.assertEqual(gateway.chamadas[0], ("criar_cliente", NOME_PESSOA_ATENDIDA, DOCUMENTO))

    def test_referencia_e_consulta_ponto_numero_e_cresce_depois_de_cancelada(self):
        primeira = self.criar()
        self.assertEqual(primeira.referencia, f"{self.consulta.pk}.1")
        Cobranca.objects.filter(pk=primeira.pk).update(situacao="cancelada")
        gateway = GatewayDuble()
        segunda = self.criar(gateway)
        self.assertEqual(segunda.referencia, f"{self.consulta.pk}.2")
        self.assertEqual(
            gateway.chamadas[1], ("buscar_cobranca_por_referencia", f"{self.consulta.pk}.2")
        )

    def test_orfa_de_tempo_esgotado_e_removida_antes_de_criar_de_novo(self):
        orfa = CobrancaRemota(id="pay_orfa_000001", situacao_asaas="PENDING", link="")
        gateway = GatewayDuble(orfa=orfa)
        cobranca = self.criar(gateway)
        self.assertEqual(
            gateway.operacoes,
            [
                "criar_cliente",
                "buscar_cobranca_por_referencia",
                "cancelar_cobranca",
                "criar_cobranca",
            ],
        )
        self.assertEqual(gateway.chamadas[2], ("cancelar_cobranca", "pay_orfa_000001"))
        self.assertNotEqual(cobranca.asaas_id, "pay_orfa_000001")

    def test_orfa_ja_removida_na_asaas_nao_impede_a_criacao(self):
        orfa = CobrancaRemota(id="pay_orfa_000001", situacao_asaas="PENDING", link="")
        gateway = GatewayDuble(orfa=orfa, falhas={"cancelar_cobranca": CobrancaRemotaInexistente()})
        cobranca = self.criar(gateway)
        self.assertEqual(gateway.operacoes[-1], "criar_cobranca")
        self.assertTrue(Cobranca.objects.filter(pk=cobranca.pk, situacao="pendente").exists())

    def test_mesma_referencia_e_usada_na_nova_tentativa_depois_de_tempo_esgotado(self):
        primeira = GatewayDuble(falhas={"criar_cobranca": GatewayTempoEsgotado()})
        with self.assertRaises(GatewayError):
            self.criar(primeira)
        segunda = GatewayDuble()
        cobranca = self.criar(segunda)
        referencia = f"{self.consulta.pk}.1"
        self.assertEqual(primeira.chamadas[1], ("buscar_cobranca_por_referencia", referencia))
        self.assertEqual(segunda.chamadas[1], ("buscar_cobranca_por_referencia", referencia))
        self.assertEqual(cobranca.referencia, referencia)

    def assert_409_sem_chamar_a_porta(self, consulta, mensagem):
        gateway = GatewayDuble()
        antes = Cobranca.objects.count()
        with self.assertRaises(ConflictError) as contexto:
            self.criar(gateway, consulta=consulta)
        self.assertEqual(contexto.exception.details, {"consulta": [mensagem]})
        self.assertEqual(gateway.chamadas, [])
        self.assertEqual(Cobranca.objects.count(), antes)

    def test_consulta_cancelada_409_sem_chamar_a_porta(self):
        consulta = self.nova_consulta(
            inicio=INICIO_CONSULTA + timedelta(hours=2), situacao="cancelada"
        )
        self.assert_409_sem_chamar_a_porta(consulta, MENSAGEM_CONSULTA_CANCELADA_COBRANCA)

    def test_consulta_iniciada_409_sem_chamar_a_porta(self):
        for inicio in (AGORA, AGORA - timedelta(minutes=10), AGORA - timedelta(days=2)):
            with self.subTest(inicio=inicio):
                consulta = self.nova_consulta(inicio=inicio)
                self.assert_409_sem_chamar_a_porta(consulta, MENSAGEM_CONSULTA_INICIADA_COBRANCA)

    def test_sem_conta_de_recebimento_409_sem_chamar_a_porta(self):
        consulta = consulta_no_banco(criar_no_banco(), inicio=INICIO_CONSULTA)
        self.assert_409_sem_chamar_a_porta(consulta, MENSAGEM_SEM_CONTA)

    def test_cobranca_ativa_409_sem_chamar_a_porta(self):
        for situacao in ("pendente", "paga"):
            with self.subTest(situacao=situacao):
                consulta = self.nova_consulta(inicio=INICIO_CONSULTA + timedelta(hours=3))
                cobranca_no_banco(consulta, situacao=situacao)
                self.assert_409_sem_chamar_a_porta(consulta, MENSAGEM_COBRANCA_ATIVA)

    def test_aceita_nova_depois_de_vencida_cancelada_ou_estornada(self):
        for indice, situacao in enumerate(("vencida", "cancelada", "estornada")):
            with self.subTest(situacao=situacao):
                consulta = self.nova_consulta(inicio=INICIO_CONSULTA + timedelta(hours=indice + 1))
                cobranca_no_banco(consulta, situacao=situacao)
                cobranca = self.criar(consulta=consulta)
                self.assertEqual(cobranca.situacao, "pendente")
                self.assertEqual(cobranca.referencia, f"{consulta.pk}.2")

    def test_falha_recusa_ou_tempo_esgotado_viram_502_sem_gravar(self):
        orfa = CobrancaRemota(id="pay_orfa_000001", situacao_asaas="PENDING", link="")
        operacoes = (
            "criar_cliente",
            "buscar_cobranca_por_referencia",
            "cancelar_cobranca",
            "criar_cobranca",
        )
        for erro in (GatewayIndisponivel(), GatewayRecusou(400), GatewayTempoEsgotado()):
            for operacao in operacoes:
                with self.subTest(erro=type(erro).__name__, operacao=operacao):
                    gateway = GatewayDuble(orfa=orfa, falhas={operacao: erro})
                    with self.assertRaises(GatewayError) as contexto:
                        self.criar(gateway)
                    self.assertEqual(gateway.operacoes[-1], operacao)
                    self.assertIsNone(contexto.exception.__context__)
                    self.assertIsNone(contexto.exception.__cause__)
                    self.assertEqual(Cobranca.objects.count(), 0)

    def test_percentual_e_carteira_ficam_gravados_e_nao_mudam_com_a_configuracao(self):
        with override_settings(PAGAMENTOS_PERCENTUAL_PROFISSIONAL=70):
            cobranca = self.criar()
        self.assertEqual(cobranca.percentual_profissional, 70)
        self.assertEqual(cobranca.valor_profissional, Decimal("105.00"))
        self.assertEqual(cobranca.valor_lacrei, Decimal("45.00"))
        self.conta.carteira = uuid.uuid4()
        self.conta.save()
        with override_settings(PAGAMENTOS_PERCENTUAL_PROFISSIONAL=33):
            cobranca.refresh_from_db()
        self.assertEqual(cobranca.percentual_profissional, 70)
        self.assertEqual(cobranca.valor_profissional, Decimal("105.00"))
        self.assertEqual(cobranca.carteira_profissional, CARTEIRA_TESTE)

    def test_restricao_do_banco_vira_409_de_cobranca_ativa(self):
        # Um caminho sem a trava (simulado pelo dublê) esbarra na restrição parcial do banco.
        consulta = self.consulta

        class GatewayQueGravaOutra(GatewayDuble):
            def criar_cobranca(self, pedido):
                cobranca_no_banco(consulta, situacao="pendente", referencia="outra.1")
                return super().criar_cobranca(pedido)

        with self.assertRaises(ConflictError) as contexto:
            self.criar(GatewayQueGravaOutra())
        self.assertEqual(contexto.exception.details, {"consulta": [MENSAGEM_COBRANCA_ATIVA]})

    def test_log_nao_tem_documento_nome_nem_link(self):
        with self.assertLogs("api.pagamentos", "INFO") as sucesso:
            cobranca = self.criar()
        consulta_falha = self.nova_consulta(inicio=INICIO_CONSULTA + timedelta(hours=4))
        with self.assertLogs("api.pagamentos", "INFO") as falha, self.assertRaises(GatewayError):
            self.criar(
                GatewayDuble(falhas={"criar_cobranca": GatewayRecusou(400)}),
                consulta=consulta_falha,
            )
        texto_sucesso = "\n".join(sucesso.output)
        texto_falha = "\n".join(falha.output)
        self.assertIn("cobranca_criada", texto_sucesso)
        self.assertIn(str(cobranca.pk), texto_sucesso)
        self.assertIn(str(self.consulta.pk), texto_sucesso)
        self.assertIn(cobranca.asaas_id, texto_sucesso)
        self.assertIn(str(consulta_falha.pk), texto_falha)
        self.assertIn("criar_cobranca", texto_falha)
        self.assertIn("GatewayRecusou", texto_falha)
        for texto in (texto_sucesso, texto_falha):
            for proibido in (DOCUMENTO, "529.982.247-25", NOME_PESSOA_ATENDIDA, "https://"):
                self.assertNotIn(proibido, texto)
