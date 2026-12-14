"""Testes das regras de pagamento, sem HTTP (spec 006, data-model.md "Serviços").

Nenhum teste chama a rede: o gateway é um dublê que registra as chamadas.
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.exceptions import ValidationError

from apps.consultas.models import Consulta
from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.consultas.tests.utils import consulta_no_banco
from apps.core.exceptions import ConflictError, GatewayError
from apps.pagamentos import services
from apps.pagamentos.gateway.porta import (
    CobrancaRemota,
    CobrancaRemotaInexistente,
    GatewayIndisponivel,
    GatewayPagamentos,
    GatewayRecusou,
    GatewayTempoEsgotado,
    PedidoCobranca,
)
from apps.pagamentos.models import Cobranca, ContaRecebimento, SituacaoCobranca
from apps.pagamentos.services import (
    FUSO_VENCIMENTO,
    MENSAGEM_CANCELAR_PAGA,
    MENSAGEM_COBRANCA_ATIVA,
    MENSAGEM_CONSULTA_CANCELADA_COBRANCA,
    MENSAGEM_CONSULTA_INICIADA_COBRANCA,
    MENSAGEM_CONTA_REPETIDA,
    MENSAGEM_JA_CANCELADA,
    MENSAGEM_PROFISSIONAL_IMUTAVEL,
    MENSAGEM_SEM_CONTA,
    TRANSICOES_WEBHOOK,
    alterar_conta,
    aplicar_evento,
    cadastrar_conta,
    calcular_divisao,
    calcular_vencimento,
    cancelar_cobranca,
    criar_cobranca,
)
from apps.pagamentos.tests.utils import (
    CARTEIRA_TESTE,
    CPFS_VALIDOS,
    cobranca_no_banco,
    conta_no_banco,
    evento,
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
        orfa = CobrancaRemota(id="pay_orfa_000001", link="")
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
        orfa = CobrancaRemota(id="pay_orfa_000001", link="")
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
        orfa = CobrancaRemota(id="pay_orfa_000001", link="")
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


def registrar_ordem(nome_da_trava: str):
    """Patches que anotam em `ordem` quando a trava é pega e quando o gateway é criado."""
    ordem: list[str] = []
    travar = getattr(services, nome_da_trava)

    def travar_e_anotar(identificador):
        resultado = travar(identificador)
        ordem.append("trava")
        return resultado

    def criar_gateway():
        ordem.append("gateway")
        return GatewayDuble()

    patches = (
        mock.patch.object(services, nome_da_trava, side_effect=travar_e_anotar),
        mock.patch.object(services, "obter_gateway", side_effect=criar_gateway),
    )
    return ordem, patches


class GatewayDepoisDaTravaTests(TestCase):
    """E-031: o prazo de 10 s do sandbox começa na criação do gateway; a espera pela trava não
    pode consumi-lo."""

    def test_criar_cobranca_cria_o_gateway_depois_da_trava(self):
        profissional = criar_no_banco()
        conta_no_banco(profissional)
        consulta = consulta_no_banco(
            profissional, inicio=INICIO_CONSULTA, nome_social_pessoa_atendida=NOME_PESSOA_ATENDIDA
        )
        corpo = {
            "consulta": consulta,
            "valor": Decimal("150.00"),
            "forma_pagamento": "pix",
            "cpf_cnpj_pagador": DOCUMENTO,
        }
        ordem, (patch_trava, patch_gateway) = registrar_ordem("_travar_consulta")
        with patch_trava, patch_gateway:
            criar_cobranca(corpo, AGORA)
        self.assertEqual(ordem, ["trava", "gateway"])

    def test_cancelar_cobranca_cria_o_gateway_depois_da_trava(self):
        cobranca = cobranca_no_banco()
        ordem, (patch_trava, patch_gateway) = registrar_ordem("_travar_cobranca")
        with patch_trava, patch_gateway:
            cancelar_cobranca(cobranca.pk)
        self.assertEqual(ordem, ["trava", "gateway"])


class CancelarCobrancaTests(TestCase):
    def assert_nada_mudou(self, cobranca: Cobranca) -> None:
        antes = (cobranca.situacao, cobranca.atualizado_em)
        cobranca.refresh_from_db()
        self.assertEqual((cobranca.situacao, cobranca.atualizado_em), antes)

    def test_cancela_pendente_e_vencida_na_porta_e_grava_cancelada(self):
        for situacao in ("pendente", "vencida"):
            with self.subTest(situacao=situacao):
                cobranca = cobranca_no_banco(situacao=situacao)
                gateway = GatewayDuble()
                resultado = cancelar_cobranca(cobranca.pk, gateway)
                cobranca.refresh_from_db()
                self.assertEqual(cobranca.situacao, "cancelada")
                self.assertEqual(resultado.situacao, "cancelada")
                self.assertEqual(gateway.chamadas, [("cancelar_cobranca", cobranca.asaas_id)])

    def test_cancelar_quando_a_asaas_ja_removeu_grava_cancelada(self):
        cobranca = cobranca_no_banco()
        gateway = GatewayDuble(falhas={"cancelar_cobranca": CobrancaRemotaInexistente()})
        cancelar_cobranca(cobranca.pk, gateway)
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "cancelada")

    def test_cancelar_paga_409_sem_chamar_a_porta(self):
        cobranca = cobranca_no_banco(situacao="paga")
        gateway = GatewayDuble()
        with self.assertRaises(ConflictError) as contexto:
            cancelar_cobranca(cobranca.pk, gateway)
        self.assertEqual(contexto.exception.details, {"non_field_errors": [MENSAGEM_CANCELAR_PAGA]})
        self.assertEqual(gateway.chamadas, [])
        self.assert_nada_mudou(cobranca)

    def test_cancelar_cancelada_ou_estornada_409_sem_chamar_a_porta(self):
        for situacao in ("cancelada", "estornada"):
            with self.subTest(situacao=situacao):
                cobranca = cobranca_no_banco(situacao=situacao)
                gateway = GatewayDuble()
                with self.assertRaises(ConflictError) as contexto:
                    cancelar_cobranca(cobranca.pk, gateway)
                self.assertEqual(
                    contexto.exception.details, {"non_field_errors": [MENSAGEM_JA_CANCELADA]}
                )
                self.assertEqual(gateway.chamadas, [])
                self.assert_nada_mudou(cobranca)

    def test_falha_da_porta_no_cancelamento_vira_502_e_nada_muda(self):
        for erro in (GatewayIndisponivel(), GatewayRecusou(400), GatewayTempoEsgotado()):
            with self.subTest(erro=type(erro).__name__):
                cobranca = cobranca_no_banco()
                gateway = GatewayDuble(falhas={"cancelar_cobranca": erro})
                with self.assertRaises(GatewayError) as contexto:
                    cancelar_cobranca(cobranca.pk, gateway)
                self.assertIsNone(contexto.exception.__context__)
                self.assertIsNone(contexto.exception.__cause__)
                self.assert_nada_mudou(cobranca)

    def test_cancelar_cobranca_nao_toca_a_consulta(self):
        cobranca = cobranca_no_banco()
        consulta = cobranca.consulta
        antes = (consulta.situacao, consulta.atualizado_em)
        cancelar_cobranca(cobranca.pk, GatewayDuble())
        consulta.refresh_from_db()
        self.assertEqual((consulta.situacao, consulta.atualizado_em), antes)


# Os cinco eventos tratados e as cinco situações (matriz da tabela de eventos).
EVENTOS_TRATADOS = tuple(TRANSICOES_WEBHOOK)
SITUACOES = tuple(SituacaoCobranca.values)


class AplicarEventoTests(TestCase):
    def test_evento_aplica_cada_transicao_permitida(self):
        for tipo, (origens, destino) in TRANSICOES_WEBHOOK.items():
            for origem in sorted(origens):
                with self.subTest(evento=tipo, origem=origem):
                    cobranca = cobranca_no_banco(situacao=origem)
                    resultado = aplicar_evento(evento(tipo, cobranca.asaas_id), AGORA)
                    cobranca.refresh_from_db()
                    self.assertEqual(resultado, "aplicado")
                    self.assertEqual(cobranca.situacao, destino)

    def test_transicoes_sao_exatamente_as_do_fr_016(self):
        permitidas = {
            (tipo, origem, destino)
            for tipo, (origens, destino) in TRANSICOES_WEBHOOK.items()
            for origem in origens
        }
        self.assertEqual(
            permitidas,
            {
                ("PAYMENT_RECEIVED", "pendente", "paga"),
                ("PAYMENT_RECEIVED", "vencida", "paga"),
                ("PAYMENT_CONFIRMED", "pendente", "paga"),
                ("PAYMENT_CONFIRMED", "vencida", "paga"),
                ("PAYMENT_OVERDUE", "pendente", "vencida"),
                ("PAYMENT_DELETED", "pendente", "cancelada"),
                ("PAYMENT_DELETED", "vencida", "cancelada"),
                ("PAYMENT_REFUNDED", "paga", "estornada"),
            },
        )

    def test_evento_ignora_cada_transicao_nao_permitida(self):
        casos = 0
        for tipo in EVENTOS_TRATADOS:
            origens, _destino = TRANSICOES_WEBHOOK[tipo]
            for situacao in SITUACOES:
                if situacao in origens:
                    continue
                casos += 1
                with self.subTest(evento=tipo, situacao=situacao):
                    cobranca = cobranca_no_banco(situacao=situacao)
                    antes = (cobranca.situacao, cobranca.atualizado_em, cobranca.data_pagamento)
                    resultado = aplicar_evento(evento(tipo, cobranca.asaas_id), AGORA)
                    cobranca.refresh_from_db()
                    self.assertEqual(resultado, "ignorado")
                    self.assertEqual(
                        (cobranca.situacao, cobranca.atualizado_em, cobranca.data_pagamento),
                        antes,
                    )
        self.assertEqual(casos, 5 * 5 - 8)

    def test_data_de_pagamento_segue_a_ordem_de_preferencia(self):
        todas = {
            "clientPaymentDate": "2026-12-12",
            "paymentDate": "2026-12-13",
            "confirmedDate": "2026-12-14",
        }
        casos = (
            (todas, date(2026, 12, 12)),
            ({"paymentDate": "2026-12-13", "confirmedDate": "2026-12-14"}, date(2026, 12, 13)),
            ({"clientPaymentDate": None, "confirmedDate": "2026-12-14"}, date(2026, 12, 14)),
            ({"paymentDate": date(2026, 12, 13)}, date(2026, 12, 13)),
            # Sem nenhuma: o dia do recebimento em Brasília (02:30 UTC de 12/12 = 11/12).
            ({}, date(2026, 12, 11)),
        )
        agora = datetime(2026, 12, 12, 2, 30, tzinfo=UTC)
        for datas, esperada in casos:
            with self.subTest(datas=datas):
                cobranca = cobranca_no_banco()
                aplicar_evento(evento("PAYMENT_RECEIVED", cobranca.asaas_id, **datas), agora)
                cobranca.refresh_from_db()
                self.assertEqual(cobranca.data_pagamento, esperada)

    def test_data_de_pagamento_so_e_gravada_na_transicao_para_paga(self):
        datas = {"paymentDate": "2026-12-13"}
        vencida = cobranca_no_banco()
        aplicar_evento(evento("PAYMENT_OVERDUE", vencida.asaas_id, **datas), AGORA)
        vencida.refresh_from_db()
        self.assertEqual(vencida.situacao, "vencida")
        self.assertIsNone(vencida.data_pagamento)

        paga = cobranca_no_banco(situacao="paga", data_pagamento=date(2026, 12, 10))
        for tipo in ("PAYMENT_CONFIRMED", "PAYMENT_REFUNDED"):
            aplicar_evento(evento(tipo, paga.asaas_id, **datas), AGORA)
        paga.refresh_from_db()
        self.assertEqual(paga.situacao, "estornada")
        self.assertEqual(paga.data_pagamento, date(2026, 12, 10))

    def test_mesmo_evento_cinco_vezes_muda_uma_vez(self):
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_RECEIVED", cobranca.asaas_id, paymentDate="2026-12-12")
        resultados = [aplicar_evento(corpo, AGORA) for _ in range(5)]
        cobranca.refresh_from_db()
        self.assertEqual(resultados, ["aplicado"] + ["ignorado"] * 4)
        self.assertEqual(cobranca.situacao, "paga")
        self.assertEqual(cobranca.data_pagamento, date(2026, 12, 12))

    def test_evento_fora_de_ordem_mantem_a_situacao_mais_avancada(self):
        cobranca = cobranca_no_banco()
        aplicar_evento(evento("PAYMENT_RECEIVED", cobranca.asaas_id), AGORA)
        resultado = aplicar_evento(evento("PAYMENT_OVERDUE", cobranca.asaas_id), AGORA)
        cobranca.refresh_from_db()
        self.assertEqual(resultado, "ignorado")
        self.assertEqual(cobranca.situacao, "paga")

    def test_evento_busca_por_referencia_sem_payment_id(self):
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_OVERDUE", referencia=cobranca.referencia)
        del corpo["payment"]["id"]
        self.assertEqual(aplicar_evento(corpo, AGORA), "aplicado")
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "vencida")

    def test_evento_de_orfa_com_a_mesma_referencia_nao_muda_a_cobranca(self):
        # A órfã removida antes de criar de novo tem a mesma referência e outro id (R7).
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_DELETED", "pay_orfa_000001", referencia=cobranca.referencia)
        self.assertEqual(aplicar_evento(corpo, AGORA), "desconhecida")
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "pendente")

    def test_evento_de_cobranca_desconhecida_devolve_desconhecida(self):
        cobranca_no_banco()
        sem_id = evento("PAYMENT_RECEIVED", referencia="referencia-inexistente.1")
        del sem_id["payment"]["id"]
        for corpo in (evento("PAYMENT_RECEIVED", "pay_inexistente_0001"), sem_id):
            with self.subTest(corpo=corpo["payment"]):
                self.assertEqual(aplicar_evento(corpo, AGORA), "desconhecida")
        self.assertFalse(Cobranca.objects.exclude(situacao="pendente").exists())

    def test_evento_de_tipo_nao_tratado_devolve_ignorado(self):
        cobranca = cobranca_no_banco()
        for tipo in ("PAYMENT_CREATED", "PAYMENT_UPDATED", "TRANSFER_DONE", ""):
            with self.subTest(tipo=tipo):
                self.assertEqual(aplicar_evento(evento(tipo, cobranca.asaas_id), AGORA), "ignorado")
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.situacao, "pendente")

    def test_log_do_evento_tem_so_ids_tipo_e_resultado(self):
        cobranca = cobranca_no_banco()
        corpo = evento("PAYMENT_RECEIVED", cobranca.asaas_id)
        with self.assertLogs("api.pagamentos", "INFO") as logs:
            aplicar_evento(corpo, AGORA)
        texto = "\n".join(logs.output)
        self.assertIn(corpo["id"], texto)
        self.assertIn("PAYMENT_RECEIVED", texto)
        self.assertIn(str(cobranca.pk), texto)
        self.assertIn("resultado=aplicado", texto)
        self.assertNotIn(cobranca.link_pagamento, texto)

    def test_vencida_paga_com_outra_cobranca_ativa_devolve_conflito_sem_mudar(self):
        # E-030: a consulta ganhou outra cobrança depois que a primeira venceu.
        vencida = cobranca_no_banco(situacao="vencida")
        ativa = cobranca_no_banco(vencida.consulta)
        with self.assertLogs("api.pagamentos", "WARNING") as logs:
            resultado = aplicar_evento(evento("PAYMENT_RECEIVED", vencida.asaas_id), AGORA)
        self.assertEqual(resultado, "conflito")
        vencida.refresh_from_db()
        ativa.refresh_from_db()
        self.assertEqual((vencida.situacao, vencida.data_pagamento), ("vencida", None))
        self.assertEqual(ativa.situacao, "pendente")
        self.assertEqual(len(logs.output), 1)
        self.assertIn(f"cobranca={vencida.pk}", logs.output[0])
        self.assertIn("resultado=conflito", logs.output[0])


OUTRA_CARTEIRA = uuid.UUID("00000000-0000-4000-8000-000000000007")


class ContaRecebimentoServicoTests(TestCase):
    def test_cadastra_conta_de_pessoa_profissional_ativa(self):
        profissional = criar_no_banco()
        for referencia in (profissional, profissional.pk):
            with self.subTest(tipo=type(referencia).__name__):
                ContaRecebimento.objects.filter(profissional=profissional).delete()
                conta = cadastrar_conta({"profissional": referencia, "carteira": CARTEIRA_TESTE})
                conta.refresh_from_db()
                self.assertEqual(conta.profissional_id, profissional.pk)
                self.assertEqual(conta.carteira, CARTEIRA_TESTE)

    def test_cadastrar_para_inativa_ou_inexistente_400(self):
        inativa = criar_no_banco(ativo=False)
        for profissional_id in (inativa.pk, uuid.uuid4()):
            with self.subTest(profissional=profissional_id):
                with self.assertRaises(ValidationError) as contexto:
                    cadastrar_conta({"profissional": profissional_id, "carteira": CARTEIRA_TESTE})
                self.assertEqual(
                    contexto.exception.detail, {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}
                )
        self.assertFalse(ContaRecebimento.objects.exists())

    def test_segunda_conta_409(self):
        conta = conta_no_banco()
        with self.assertRaises(ConflictError) as contexto:
            cadastrar_conta({"profissional": conta.profissional_id, "carteira": OUTRA_CARTEIRA})
        self.assertEqual(contexto.exception.details, {"profissional": [MENSAGEM_CONTA_REPETIDA]})
        self.assertEqual(ContaRecebimento.objects.count(), 1)

    def test_corrida_na_unicidade_vira_o_mesmo_409(self):
        # O outro pedido gravou a conta entre a verificação e o INSERT: o banco recusa.
        conta = conta_no_banco()
        with (
            mock.patch.object(services, "_tem_conta", return_value=False),
            self.assertRaises(ConflictError) as contexto,
        ):
            cadastrar_conta({"profissional": conta.profissional_id, "carteira": OUTRA_CARTEIRA})
        self.assertEqual(contexto.exception.details, {"profissional": [MENSAGEM_CONTA_REPETIDA]})
        self.assertIsNone(contexto.exception.__context__)
        self.assertEqual(ContaRecebimento.objects.count(), 1)

    def test_altera_so_a_carteira(self):
        conta = conta_no_banco()
        criado_em = conta.criado_em
        for dados in (
            {"carteira": OUTRA_CARTEIRA},
            {"carteira": CARTEIRA_TESTE, "profissional": conta.profissional},
            {"carteira": OUTRA_CARTEIRA, "profissional": conta.profissional_id},
            {},
        ):
            with self.subTest(dados=dados):
                esperada = dados.get("carteira", conta.carteira)
                alterar_conta(conta, dados)
                conta.refresh_from_db()
                self.assertEqual(conta.carteira, esperada)
                self.assertEqual(conta.criado_em, criado_em)

    def test_trocar_profissional_400(self):
        conta = conta_no_banco()
        outra = criar_no_banco()
        for referencia in (outra, outra.pk):
            with self.subTest(tipo=type(referencia).__name__):
                with self.assertRaises(ValidationError) as contexto:
                    alterar_conta(conta, {"profissional": referencia, "carteira": OUTRA_CARTEIRA})
                self.assertEqual(
                    contexto.exception.detail, {"profissional": [MENSAGEM_PROFISSIONAL_IMUTAVEL]}
                )
                conta.refresh_from_db()
                self.assertEqual(conta.carteira, CARTEIRA_TESTE)
                self.assertNotEqual(conta.profissional_id, outra.pk)

    def test_conta_de_pessoa_inativa_continua_alteravel(self):
        conta = conta_no_banco(criar_no_banco(ativo=False))
        alterar_conta(conta, {"carteira": OUTRA_CARTEIRA})
        conta.refresh_from_db()
        self.assertEqual(conta.carteira, OUTRA_CARTEIRA)

    def test_trocar_carteira_nao_muda_cobranca_ja_criada(self):
        conta = conta_no_banco()
        consulta = consulta_no_banco(conta.profissional, inicio=INICIO_CONSULTA)
        cobranca = criar_cobranca(
            {
                "consulta": consulta,
                "valor": Decimal("150.00"),
                "forma_pagamento": "pix",
                "cpf_cnpj_pagador": DOCUMENTO,
            },
            AGORA,
            GatewayDuble(),
        )
        alterar_conta(conta, {"carteira": OUTRA_CARTEIRA})
        cobranca.refresh_from_db()
        self.assertEqual(cobranca.carteira_profissional, CARTEIRA_TESTE)
