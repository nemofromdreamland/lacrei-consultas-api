"""POST /api/v1/cobrancas/ (US1, FR-001 a FR-007, FR-012, FR-032; contracts/cobrancas.md).

Sempre com o mock (`ASAAS_AMBIENTE=mock` em config/settings/test.py): nenhum teste chama a rede.
Falha, recusa e tempo esgotado da Asaas são simulados nos métodos do `GatewayMock`.
"""

import json
import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.consultas.tests.utils import URL_LISTA as URL_CONSULTAS
from apps.consultas.tests.utils import amanha_as, consulta_no_banco
from apps.consultas.tests.utils import dados_validos as dados_consulta
from apps.core.exceptions import MENSAGENS
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.pagamentos.fields import MENSAGEM_CPF_CNPJ_INVALIDO
from apps.pagamentos.gateway.mock import GatewayMock
from apps.pagamentos.gateway.porta import (
    GatewayIndisponivel,
    GatewayRecusou,
    GatewayTempoEsgotado,
)
from apps.pagamentos.models import Cobranca
from apps.pagamentos.serializers import MENSAGEM_FORMA_INVALIDA, MENSAGEM_VALOR_FORA_DA_FAIXA
from apps.pagamentos.services import (
    MENSAGEM_COBRANCA_ATIVA,
    MENSAGEM_CONSULTA_CANCELADA_COBRANCA,
    MENSAGEM_CONSULTA_INEXISTENTE,
    MENSAGEM_CONSULTA_INICIADA_COBRANCA,
    MENSAGEM_SEM_CONTA,
)
from apps.pagamentos.tests.utils import (
    CARTEIRA_TESTE,
    CNPJS_VALIDOS,
    CPFS_VALIDOS,
    URL_COBRANCAS,
    ClienteAutenticadoMixin,
    cobranca_no_banco,
    conta_no_banco,
    dados_cobranca,
)
from apps.profissionais.tests.utils import criar_no_banco

CAMPOS_DA_COBRANCA = {
    "id",
    "consulta",
    "valor",
    "forma_pagamento",
    "percentual_profissional",
    "valor_profissional",
    "valor_lacrei",
    "carteira_profissional",
    "situacao",
    "vencimento",
    "link_pagamento",
    "asaas_id",
    "data_pagamento",
    "criado_em",
    "atualizado_em",
}


@override_settings(PAGAMENTOS_PERCENTUAL_PROFISSIONAL=80)
class CriarCobrancaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()
        conta_no_banco(self.profissional)
        # Daqui a 10 dias: o vencimento é hoje + 3 (R12).
        self.consulta = self.nova_consulta()

    def nova_consulta(self, **campos):
        campos.setdefault("inicio", amanha_as(10, dias=10))
        return consulta_no_banco(profissional=self.profissional, **campos)

    def cobrar(self, consulta=None, **sobrescritos):
        dados = dados_cobranca(consulta or self.consulta, **sobrescritos)
        return self.client.post(URL_COBRANCAS, dados, format="json")

    def assertNenhumaCobranca(self):
        self.assertFalse(Cobranca.objects.exists())

    def test_cria_cobranca_201_com_divisao_vencimento_e_link(self):
        response = self.cobrar()
        self.assertEqual(response.status_code, 201)
        corpo = response.json()
        cobranca = Cobranca.objects.get()
        self.assertEqual(set(corpo), CAMPOS_DA_COBRANCA)
        esperado = {
            "id": str(cobranca.pk),
            "consulta": str(self.consulta.pk),
            "valor": "150.00",
            "forma_pagamento": "pix",
            "percentual_profissional": 80,
            "valor_profissional": "120.00",
            "valor_lacrei": "30.00",
            "carteira_profissional": str(CARTEIRA_TESTE),
            "situacao": "pendente",
            "vencimento": (timezone.localdate() + timedelta(days=3)).isoformat(),
            "data_pagamento": None,
        }
        self.assertEqual({campo: corpo[campo] for campo in esperado}, esperado)
        self.assertTrue(corpo["asaas_id"].startswith("pay_mock_"))
        self.assertEqual(corpo["asaas_id"], cobranca.asaas_id)
        self.assertEqual(
            corpo["link_pagamento"], f"https://pagamento.mock.invalid/i/{cobranca.asaas_id}"
        )
        self.assertEqual(
            Decimal(corpo["valor_profissional"]) + Decimal(corpo["valor_lacrei"]),
            Decimal(corpo["valor"]),
        )
        self.assertEqual(cobranca.referencia, f"{self.consulta.pk}.1")

    def test_forma_padrao_e_pix_e_aceita_boleto(self):
        dados = dados_cobranca(self.consulta)
        del dados["forma_pagamento"]
        response = self.client.post(URL_COBRANCAS, dados, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["forma_pagamento"], "pix")
        boleto = self.cobrar(
            self.nova_consulta(inicio=amanha_as(10, dias=11)), forma_pagamento="boleto"
        )
        self.assertEqual(boleto.status_code, 201)
        self.assertEqual(boleto.json()["forma_pagamento"], "boleto")

    def test_resposta_nao_tem_documento_cliente_nem_referencia(self):
        documentos = (CPFS_VALIDOS[1], CNPJS_VALIDOS[0])
        for indice, documento in enumerate(documentos):
            with self.subTest(documento=documento):
                consulta = self.nova_consulta(inicio=amanha_as(10, dias=12 + indice))
                response = self.cobrar(consulta, cpf_cnpj_pagador=documento)
                self.assertEqual(response.status_code, 201)
                corpo = response.json()
                for campo in ("cpf_cnpj_pagador", "asaas_cliente_id", "referencia"):
                    self.assertNotIn(campo, corpo)
                texto = response.content.decode("utf-8")
                for proibido in (documento, *CPFS_VALIDOS, *CNPJS_VALIDOS, "cus_mock_"):
                    self.assertNotIn(proibido, texto)

    def test_consulta_inexistente_400(self):
        for valor in (str(uuid.uuid4()), "abc", 123, None):
            with self.subTest(consulta=valor):
                dados = dados_cobranca(self.consulta, consulta=valor)
                response = self.client.post(URL_COBRANCAS, dados, format="json")
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertEqual(list(erro["details"]), ["consulta"])
                if valor is not None:
                    self.assertEqual(erro["details"]["consulta"], [MENSAGEM_CONSULTA_INEXISTENTE])
        self.assertNenhumaCobranca()

    def test_valor_fora_da_faixa_ou_com_tres_casas_400(self):
        for valor in ("9.99", "5000.01", "0", "-1", 9.99):
            with self.subTest(valor=valor):
                erro = self.assertEnvelope(self.cobrar(valor=valor), 400, "validation_error")
                self.assertEqual(erro["details"], {"valor": [MENSAGEM_VALOR_FORA_DA_FAIXA]})
        erro = self.assertEnvelope(self.cobrar(valor="10.001"), 400, "validation_error")
        self.assertEqual(list(erro["details"]), ["valor"])
        self.assertNotEqual(erro["details"]["valor"], [MENSAGEM_VALOR_FORA_DA_FAIXA])
        self.assertNenhumaCobranca()

    def test_valor_com_digitos_demais_recebe_a_mensagem_da_faixa(self):
        # O DecimalField confere os dígitos antes do max_value; acima da faixa, a mensagem é a dela.
        for valor in ("1000000", "1000000.00", "99999999.99", "123456789.5", 1000000):
            with self.subTest(valor=valor):
                erro = self.assertEnvelope(self.cobrar(valor=valor), 400, "validation_error")
                self.assertEqual(erro["details"], {"valor": [MENSAGEM_VALOR_FORA_DA_FAIXA]})
        self.assertNenhumaCobranca()

    def test_valores_nas_pontas_da_faixa_sao_aceitos(self):
        for indice, valor in enumerate(("10.00", "5000.00")):
            with self.subTest(valor=valor):
                consulta = self.nova_consulta(inicio=amanha_as(10, dias=12 + indice))
                response = self.cobrar(consulta, valor=valor)
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.json()["valor"], valor)

    def test_forma_invalida_400(self):
        for forma in ("cartao", "credit_card", "undefined", "PIX", ""):
            with self.subTest(forma=forma):
                erro = self.assertEnvelope(
                    self.cobrar(forma_pagamento=forma), 400, "validation_error"
                )
                self.assertEqual(erro["details"], {"forma_pagamento": [MENSAGEM_FORMA_INVALIDA]})
        self.assertNenhumaCobranca()

    def test_cpf_cnpj_invalido_400_sem_repetir_o_valor(self):
        for documento in ("52998224724", "111.111.111-11", "1122233300018", "529 982 247 25"):
            with self.subTest(documento=documento):
                response = self.cobrar(cpf_cnpj_pagador=documento)
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertEqual(
                    erro["details"], {"cpf_cnpj_pagador": [MENSAGEM_CPF_CNPJ_INVALIDO]}
                )
                self.assertNotIn(documento, response.content.decode("utf-8"))
        self.assertNenhumaCobranca()

    def test_campo_a_mais_ou_a_menos_400(self):
        erro = self.assertEnvelope(self.cobrar(observacao="x"), 400, "validation_error")
        self.assertEqual(
            erro["details"], {"non_field_errors": ["Campo não permitido: observacao."]}
        )
        for campo in ("consulta", "valor", "cpf_cnpj_pagador"):
            with self.subTest(falta=campo):
                dados = dados_cobranca(self.consulta)
                del dados[campo]
                response = self.client.post(URL_COBRANCAS, dados, format="json")
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertEqual(list(erro["details"]), [campo])
        self.assertNenhumaCobranca()

    def test_consulta_cancelada_409(self):
        consulta = self.nova_consulta(situacao="cancelada")
        erro = self.assertEnvelope(self.cobrar(consulta), 409, "conflict")
        self.assertEqual(erro["details"], {"consulta": [MENSAGEM_CONSULTA_CANCELADA_COBRANCA]})
        self.assertNenhumaCobranca()

    def test_consulta_iniciada_409(self):
        consulta = self.nova_consulta(inicio=timezone.now() - timedelta(minutes=10))
        erro = self.assertEnvelope(self.cobrar(consulta), 409, "conflict")
        self.assertEqual(erro["details"], {"consulta": [MENSAGEM_CONSULTA_INICIADA_COBRANCA]})
        self.assertNenhumaCobranca()

    def test_sem_conta_de_recebimento_409(self):
        consulta = consulta_no_banco(inicio=amanha_as(10, dias=10))
        erro = self.assertEnvelope(self.cobrar(consulta), 409, "conflict")
        self.assertEqual(erro["details"], {"consulta": [MENSAGEM_SEM_CONTA]})
        self.assertNenhumaCobranca()

    def test_cobranca_ativa_409_sem_nova_cobranca_na_porta(self):
        for indice, situacao in enumerate(("pendente", "paga")):
            with self.subTest(situacao=situacao):
                consulta = self.nova_consulta(inicio=amanha_as(10, dias=12 + indice))
                existente = cobranca_no_banco(consulta, situacao=situacao)
                with mock.patch.object(GatewayMock, "criar_cobranca") as criar:
                    erro = self.assertEnvelope(self.cobrar(consulta), 409, "conflict")
                self.assertEqual(criar.call_count, 0)
                self.assertEqual(erro["details"], {"consulta": [MENSAGEM_COBRANCA_ATIVA]})
                self.assertEqual(list(Cobranca.objects.filter(consulta=consulta)), [existente])

    def test_falha_recusa_e_tempo_esgotado_502_sem_gravar(self):
        falhas = (GatewayIndisponivel(), GatewayRecusou(status=400), GatewayTempoEsgotado())
        for falha in falhas:
            with self.subTest(falha=type(falha).__name__):
                with mock.patch.object(GatewayMock, "criar_cobranca", side_effect=falha):
                    response = self.cobrar()
                erro = self.assertEnvelope(response, 502, "payment_gateway_error")
                self.assertEqual(erro["message"], MENSAGENS["payment_gateway_error"])
                self.assertIsNone(erro["details"])
                # Sem o `request_id`: um UUID aleatório pode conter "400" (E-032).
                texto = json.dumps({**erro, "request_id": None}, ensure_ascii=False).lower()
                for proibido in ("asaas", "pay_", "cus_", "400", type(falha).__name__.lower()):
                    self.assertNotIn(proibido, texto)
                self.assertNenhumaCobranca()

    def test_sem_token_401(self):
        self.sem_credencial()
        self.assertEnvelope(self.cobrar(), 401, "not_authenticated")
        self.assertNenhumaCobranca()

    def test_agendar_consulta_continua_sem_criar_cobranca(self):
        response = self.client.post(URL_CONSULTAS, dados_consulta(self.profissional), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNenhumaCobranca()
