"""POST /api/v1/profissionais/ (US1, FR-001 a FR-007, SC-002 a SC-004)."""

import uuid

from django.urls import reverse
from rest_framework.test import APITestCase

from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, dados_validos

URL_LISTA = "/api/v1/profissionais/"
CAMPOS_DO_CONTRATO = {
    "id",
    "nome_social",
    "pronomes",
    "profissao",
    "registro_profissional",
    "logradouro",
    "numero",
    "complemento",
    "bairro",
    "cidade",
    "uf",
    "cep",
    "email",
    "telefone",
    "criado_em",
    "atualizado_em",
}


class CriarProfissionalTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def criar(self, dados):
        return self.client.post(URL_LISTA, dados, format="json")

    def test_rota_da_lista_e_api_v1_profissionais(self):
        self.assertEqual(reverse("profissional-list"), URL_LISTA)

    def test_cria_com_dados_validos_retorna_201_com_id_uuid(self):
        dados = dados_validos()
        response = self.criar(dados)
        self.assertEqual(response.status_code, 201)
        corpo = response.json()
        self.assertEqual(set(corpo), CAMPOS_DO_CONTRATO)
        uuid.UUID(corpo["id"])
        for campo, valor in dados.items():
            self.assertEqual(corpo[campo], valor, campo)
        self.assertTrue(Profissional.objects.filter(pk=corpo["id"], ativo=True).exists())

    def test_cria_remove_espacos_e_guarda_uf_em_maiusculas(self):
        response = self.criar(dados_validos(nome_social="  Ana Souza  ", uf="sp"))
        self.assertEqual(response.status_code, 201)
        guardado = Profissional.objects.get(pk=response.json()["id"])
        self.assertEqual(guardado.nome_social, "Ana Souza")
        self.assertEqual(guardado.uf, "SP")
        self.assertEqual(response.json()["uf"], "SP")

    def test_cria_com_opcionais_ausentes_devolve_texto_vazio(self):
        dados = dados_validos()
        for campo in ("pronomes", "complemento", "telefone"):
            del dados[campo]
        corpo = self.criar(dados).json()
        self.assertEqual((corpo["pronomes"], corpo["complemento"], corpo["telefone"]), ("", "", ""))

    def test_resposta_nao_tem_ativo_nem_nome_civil(self):
        corpo = self.criar(dados_validos(nome_civil="Nome civil")).json()
        self.assertNotIn("ativo", corpo)
        self.assertNotIn("nome_civil", corpo)

    def test_nome_civil_e_campos_desconhecidos_nao_sao_gravados(self):
        response = self.criar(dados_validos(nome_civil="Nome Civil Secreto", cpf="12345678900"))
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("Nome Civil Secreto", response.content.decode())
        guardado = Profissional.objects.filter(pk=response.json()["id"]).values().get()
        self.assertNotIn("nome_civil", guardado)
        self.assertNotIn("Nome Civil Secreto", str(guardado))
        self.assertNotIn("12345678900", str(guardado))

    def test_id_e_datas_enviados_sao_ignorados(self):
        enviado = "00000000-0000-0000-0000-000000000000"
        response = self.criar(
            dados_validos(id=enviado, criado_em="2000-01-01T00:00:00Z", ativo=False)
        )
        corpo = response.json()
        self.assertNotEqual(corpo["id"], enviado)
        self.assertFalse(corpo["criado_em"].startswith("2000"))
        self.assertTrue(Profissional.objects.get(pk=corpo["id"]).ativo)

    def test_cria_sem_campo_obrigatorio_retorna_400_validation_error(self):
        dados = dados_validos()
        del dados["nome_social"]
        erro = self.assertEnvelope(self.criar(dados), 400, "validation_error")
        self.assertIn("nome_social", erro["details"])
        self.assertEqual(Profissional.objects.count(), 0)

    def test_cria_com_html_retorna_400(self):
        erro = self.assertEnvelope(
            self.criar(dados_validos(nome_social="<b>Ana</b>")), 400, "validation_error"
        )
        self.assertIn("nome_social", erro["details"])
        self.assertEqual(Profissional.objects.count(), 0)

    def test_corpo_que_nao_e_json_retorna_400_parse_error(self):
        response = self.client.post(URL_LISTA, "{nao e json", content_type="application/json")
        self.assertEnvelope(response, 400, "parse_error")

    def test_corpo_lista_retorna_400(self):
        response = self.client.post(URL_LISTA, [dados_validos()], format="json")
        self.assertEnvelope(response, 400, "validation_error")
        self.assertEqual(Profissional.objects.count(), 0)

    def test_cria_sem_credencial_retorna_401_e_nao_grava(self):
        self.sem_credencial()
        self.assertEnvelope(self.criar(dados_validos()), 401, "not_authenticated")
        self.assertEqual(Profissional.objects.count(), 0)

    def test_cria_com_token_invalido_retorna_401_token_not_valid(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer nao-e-um-token")
        self.assertEnvelope(self.criar(dados_validos()), 401, "token_not_valid")
        self.assertEqual(Profissional.objects.count(), 0)
