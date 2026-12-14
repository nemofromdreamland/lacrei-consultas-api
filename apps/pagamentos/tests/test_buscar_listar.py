"""GET /api/v1/cobrancas/ e /<id>/ e métodos recusados (US1, US3; contracts/cobrancas.md)."""

import uuid
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.consultas.tests.utils import amanha_as, consulta_no_banco
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.pagamentos.filtros import MENSAGEM_SITUACAO_INVALIDA, MENSAGEM_UUID_INVALIDO
from apps.pagamentos.models import Cobranca
from apps.pagamentos.serializers import CobrancaSerializer
from apps.pagamentos.tests.utils import (
    URL_COBRANCAS,
    ClienteAutenticadoMixin,
    cobranca_no_banco,
    conta_no_banco,
    dados_cobranca,
    url_cobranca,
)
from apps.profissionais.tests.utils import criar_no_banco


class BuscarCobrancaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def test_busca_200_com_os_mesmos_dados_da_criacao(self):
        profissional = criar_no_banco()
        conta_no_banco(profissional)
        consulta = consulta_no_banco(profissional=profissional, inicio=amanha_as(10, dias=10))
        criada = self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")
        self.assertEqual(criada.status_code, 201)
        response = self.client.get(url_cobranca(criada.json()["id"]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), criada.json())

    def test_busca_cobranca_cancelada_200(self):
        cobranca = cobranca_no_banco(situacao="cancelada")
        response = self.client.get(url_cobranca(cobranca.pk))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["situacao"], "cancelada")

    def test_busca_inexistente_ou_id_fora_do_formato_404(self):
        for identificador in (uuid.uuid4(), "abc", "123"):
            with self.subTest(id=identificador):
                self.assertEnvelope(self.client.get(url_cobranca(identificador)), 404, "not_found")

    def test_busca_sem_token_401(self):
        cobranca = cobranca_no_banco()
        self.sem_credencial()
        self.assertEnvelope(self.client.get(url_cobranca(cobranca.pk)), 401, "not_authenticated")

    def test_put_e_patch_405(self):
        cobranca = cobranca_no_banco()
        for metodo in ("put", "patch"):
            with self.subTest(metodo=metodo):
                response = getattr(self.client, metodo)(
                    url_cobranca(cobranca.pk), {"valor": "200.00"}, format="json"
                )
                self.assertEnvelope(response, 405, "method_not_allowed")
        cobranca.refresh_from_db()
        self.assertEqual(str(cobranca.valor), "150.00")


def com_criado_em(cobranca: Cobranca, horas_atras: int) -> Cobranca:
    """Fixa `criado_em` (auto_now_add) direto no banco, para a ordem não depender do relógio."""
    momento = timezone.now() - timedelta(hours=horas_atras)
    Cobranca.objects.filter(pk=cobranca.pk).update(criado_em=momento)
    cobranca.refresh_from_db()
    return cobranca


class ListarCobrancasTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def ids(self, response) -> list[str]:
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.json()["results"]]

    def test_lista_paginada_no_formato_da_003_e_004(self):
        for _ in range(3):
            cobranca_no_banco()
        response = self.client.get(URL_COBRANCAS, {"page_size": 2})
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(set(corpo), {"count", "next", "previous", "results"})
        self.assertEqual(corpo["count"], 3)
        self.assertIsNotNone(corpo["next"])
        self.assertIsNone(corpo["previous"])
        self.assertEqual(len(corpo["results"]), 2)
        self.assertEqual(set(corpo["results"][0]), set(CobrancaSerializer.Meta.fields))
        segunda = self.client.get(URL_COBRANCAS, {"page_size": 2, "page": 2}).json()
        self.assertEqual(len(segunda["results"]), 1)
        self.assertIsNotNone(segunda["previous"])

    def test_ordem_mais_recente_primeiro(self):
        antiga = com_criado_em(cobranca_no_banco(), horas_atras=3)
        recente = com_criado_em(cobranca_no_banco(), horas_atras=1)
        meio = com_criado_em(cobranca_no_banco(), horas_atras=2)
        # Mesmo criado_em: o id desempata, em ordem crescente.
        empate = cobranca_no_banco()
        Cobranca.objects.filter(pk=empate.pk).update(criado_em=meio.criado_em)
        do_meio = sorted([str(meio.pk), str(empate.pk)])
        esperado = [str(recente.pk), *do_meio, str(antiga.pk)]
        self.assertEqual(self.ids(self.client.get(URL_COBRANCAS)), esperado)

    def test_filtra_por_consulta_e_por_situacao(self):
        consulta = consulta_no_banco()
        pendente = cobranca_no_banco(consulta)
        cancelada = cobranca_no_banco(consulta, situacao="cancelada")
        paga = cobranca_no_banco(situacao="paga")
        casos = {
            "consulta": ({"consulta": str(consulta.pk)}, {pendente, cancelada}),
            "situação": ({"situacao": "paga"}, {paga}),
            "os dois": ({"consulta": str(consulta.pk), "situacao": "cancelada"}, {cancelada}),
            "consulta sem cobrança": ({"consulta": str(uuid.uuid4())}, set()),
        }
        for nome, (parametros, esperadas) in casos.items():
            with self.subTest(filtro=nome):
                ids = self.ids(self.client.get(URL_COBRANCAS, parametros))
                self.assertCountEqual(ids, [str(c.pk) for c in esperadas])

    def test_filtro_invalido_ou_repetido_400_e_vazio_ignorado(self):
        cobranca_no_banco()
        casos = {
            "consulta=abc": {"consulta": [MENSAGEM_UUID_INVALIDO]},
            "situacao=aberta": {"situacao": [MENSAGEM_SITUACAO_INVALIDA]},
            "situacao=paga&situacao=pendente": {"situacao": [MENSAGEM_PARAMETRO_REPETIDO]},
            "consulta=abc&consulta=def": {"consulta": [MENSAGEM_PARAMETRO_REPETIDO]},
        }
        for query, details in casos.items():
            with self.subTest(query=query):
                response = self.client.get(f"{URL_COBRANCAS}?{query}")
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertEqual(erro["details"], details)
        vazio = self.client.get(f"{URL_COBRANCAS}?consulta=&situacao=")
        self.assertEqual(vazio.status_code, 200)
        self.assertEqual(vazio.json()["count"], 1)

    def test_busca_ignora_os_filtros_da_lista(self):
        cobranca = cobranca_no_banco()
        response = self.client.get(url_cobranca(cobranca.pk), {"situacao": "invalida"})
        self.assertEqual(response.status_code, 200)

    def test_cancelada_aparece_na_lista_e_na_busca(self):
        cancelada = cobranca_no_banco(situacao="cancelada")
        self.assertEqual(self.ids(self.client.get(URL_COBRANCAS)), [str(cancelada.pk)])
        busca = self.client.get(url_cobranca(cancelada.pk))
        self.assertEqual(busca.status_code, 200)
        self.assertEqual(busca.json()["situacao"], "cancelada")

    def test_pagina_inexistente_404(self):
        cobranca_no_banco()
        self.assertEnvelope(self.client.get(URL_COBRANCAS, {"page": 99}), 404, "not_found")

    def test_lista_sem_token_401(self):
        self.sem_credencial()
        self.assertEnvelope(self.client.get(URL_COBRANCAS), 401, "not_authenticated")

    def test_lista_nao_tem_documento_cliente_nem_referencia(self):
        cobranca = cobranca_no_banco()
        response = self.client.get(URL_COBRANCAS)
        item = response.json()["results"][0]
        for campo in ("asaas_cliente_id", "referencia", "cpf_cnpj_pagador"):
            with self.subTest(campo=campo):
                self.assertNotIn(campo, item)
        texto = response.content.decode("utf-8")
        self.assertNotIn(cobranca.asaas_cliente_id, texto)
        self.assertNotIn(cobranca.referencia, texto)
