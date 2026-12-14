"""Rotas de contas de recebimento (US5, FR-033, FR-034; contracts/contas-recebimento.md)."""

import uuid

from rest_framework.test import APITestCase

from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.pagamentos.filtros import MENSAGEM_UUID_INVALIDO
from apps.pagamentos.models import ContaRecebimento
from apps.pagamentos.serializers import MENSAGEM_CARTEIRA_INVALIDA
from apps.pagamentos.services import MENSAGEM_CONTA_REPETIDA, MENSAGEM_PROFISSIONAL_IMUTAVEL
from apps.pagamentos.tests.utils import (
    CARTEIRA_TESTE,
    URL_CONTAS,
    ClienteAutenticadoMixin,
    conta_no_banco,
    url_conta,
)
from apps.profissionais.tests.utils import criar_no_banco

OUTRA_CARTEIRA = uuid.UUID("00000000-0000-4000-8000-000000000007")

# Chaves da resposta da pessoa profissional na spec 003, escritas à mão: a conta não aparece lá.
CHAVES_DA_003 = {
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


class ContasRecebimentoTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()

    def cadastrar(self, **sobrescritos):
        dados = {"profissional": str(self.profissional.pk), "carteira": str(CARTEIRA_TESTE)}
        dados.update(sobrescritos)
        return self.client.post(URL_CONTAS, dados, format="json")

    def ids(self, response) -> list[str]:
        return [item["id"] for item in response.json()["results"]]

    def test_cria_conta_201(self):
        response = self.cadastrar()
        self.assertEqual(response.status_code, 201)
        conta = ContaRecebimento.objects.get()
        corpo = response.json()
        self.assertEqual(
            set(corpo), {"id", "profissional", "carteira", "criado_em", "atualizado_em"}
        )
        self.assertEqual(corpo["id"], str(conta.pk))
        self.assertEqual(corpo["profissional"], str(self.profissional.pk))
        self.assertEqual(corpo["carteira"], str(CARTEIRA_TESTE))
        self.assertEqual(conta.profissional_id, self.profissional.pk)
        self.assertEqual(conta.carteira, CARTEIRA_TESTE)

    def test_segunda_conta_409_com_motivo(self):
        conta_no_banco(self.profissional)
        erro = self.assertEnvelope(self.cadastrar(carteira=str(OUTRA_CARTEIRA)), 409, "conflict")
        self.assertEqual(erro["details"], {"profissional": [MENSAGEM_CONTA_REPETIDA]})
        self.assertEqual(ContaRecebimento.objects.get().carteira, CARTEIRA_TESTE)

    def test_profissional_inexistente_ou_inativo_400(self):
        inativo = criar_no_banco(ativo=False)
        for valor in (str(uuid.uuid4()), str(inativo.pk), "abc"):
            with self.subTest(profissional=valor):
                erro = self.assertEnvelope(
                    self.cadastrar(profissional=valor), 400, "validation_error"
                )
                self.assertEqual(
                    erro["details"], {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}
                )
        self.assertFalse(ContaRecebimento.objects.exists())

    def test_carteira_fora_do_formato_400(self):
        for valor in ("abc", "", "7bafd95a-e783-4a62-9be1", 123):
            with self.subTest(carteira=valor):
                erro = self.assertEnvelope(self.cadastrar(carteira=valor), 400, "validation_error")
                self.assertEqual(erro["details"], {"carteira": [MENSAGEM_CARTEIRA_INVALIDA]})
        self.assertFalse(ContaRecebimento.objects.exists())

    def test_campo_desconhecido_400(self):
        erro = self.assertEnvelope(self.cadastrar(observacao="x"), 400, "validation_error")
        self.assertEqual(
            erro["details"], {"non_field_errors": ["Campo não permitido: observacao."]}
        )
        self.assertFalse(ContaRecebimento.objects.exists())

    def test_busca_200_e_inexistente_404(self):
        conta = conta_no_banco(self.profissional)
        response = self.client.get(url_conta(conta.pk))
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(corpo["id"], str(conta.pk))
        self.assertEqual(corpo["profissional"], str(self.profissional.pk))
        self.assertEqual(corpo["carteira"], str(CARTEIRA_TESTE))
        for identificador in (uuid.uuid4(), "abc"):
            with self.subTest(id=identificador):
                self.assertEnvelope(self.client.get(url_conta(identificador)), 404, "not_found")

    def test_lista_paginada_e_filtrada_por_profissional(self):
        contas = [conta_no_banco(self.profissional)]
        contas += [conta_no_banco() for _ in range(2)]
        response = self.client.get(URL_CONTAS, {"page_size": 2})
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(corpo["count"], 3)
        self.assertIsNotNone(corpo["next"])
        self.assertEqual(self.ids(response), [str(conta.pk) for conta in contas[:2]])
        filtrada = self.client.get(URL_CONTAS, {"profissional": str(self.profissional.pk)})
        self.assertEqual(self.ids(filtrada), [str(contas[0].pk)])
        sem_conta = self.client.get(URL_CONTAS, {"profissional": str(uuid.uuid4())})
        self.assertEqual(sem_conta.json()["count"], 0)
        erro = self.assertEnvelope(
            self.client.get(URL_CONTAS, {"profissional": "abc"}), 400, "validation_error"
        )
        self.assertEqual(erro["details"], {"profissional": [MENSAGEM_UUID_INVALIDO]})

    def test_filtro_repetido_400_e_vazio_ignorado(self):
        conta = conta_no_banco(self.profissional)
        repetido = self.client.get(
            URL_CONTAS, {"profissional": [str(self.profissional.pk), str(uuid.uuid4())]}
        )
        erro = self.assertEnvelope(repetido, 400, "validation_error")
        self.assertEqual(erro["details"], {"profissional": [MENSAGEM_PARAMETRO_REPETIDO]})
        for vazio in ("", "   "):
            with self.subTest(valor=vazio):
                response = self.client.get(URL_CONTAS, {"profissional": vazio})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.ids(response), [str(conta.pk)])

    def test_put_e_patch_alteram_a_carteira(self):
        conta = conta_no_banco(self.profissional)
        casos = (
            ("put", {"carteira": str(OUTRA_CARTEIRA)}, OUTRA_CARTEIRA),
            (
                "put",
                {"profissional": str(self.profissional.pk), "carteira": str(CARTEIRA_TESTE)},
                CARTEIRA_TESTE,
            ),
            ("patch", {"carteira": str(OUTRA_CARTEIRA)}, OUTRA_CARTEIRA),
            ("patch", {"profissional": str(self.profissional.pk)}, OUTRA_CARTEIRA),
        )
        for metodo, dados, esperada in casos:
            with self.subTest(metodo=metodo, dados=dados):
                response = getattr(self.client, metodo)(url_conta(conta.pk), dados, format="json")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["carteira"], str(esperada))
                conta.refresh_from_db()
                self.assertEqual(conta.carteira, esperada)
                self.assertEqual(conta.profissional_id, self.profissional.pk)

    def test_put_sem_carteira_400(self):
        conta = conta_no_banco(self.profissional)
        response = self.client.put(
            url_conta(conta.pk), {"profissional": str(self.profissional.pk)}, format="json"
        )
        erro = self.assertEnvelope(response, 400, "validation_error")
        self.assertEqual(list(erro["details"]), ["carteira"])

    def test_trocar_profissional_400(self):
        conta = conta_no_banco(self.profissional)
        outra = criar_no_banco()
        for metodo in ("put", "patch"):
            with self.subTest(metodo=metodo):
                response = getattr(self.client, metodo)(
                    url_conta(conta.pk),
                    {"profissional": str(outra.pk), "carteira": str(OUTRA_CARTEIRA)},
                    format="json",
                )
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertEqual(
                    erro["details"], {"profissional": [MENSAGEM_PROFISSIONAL_IMUTAVEL]}
                )
                conta.refresh_from_db()
                self.assertEqual(conta.profissional_id, self.profissional.pk)
                self.assertEqual(conta.carteira, CARTEIRA_TESTE)

    def test_conta_de_profissional_inativo_continua_visivel_e_alteravel(self):
        conta = conta_no_banco(self.profissional)
        self.profissional.ativo = False
        self.profissional.save(update_fields=["ativo"])
        self.assertEqual(self.client.get(url_conta(conta.pk)).status_code, 200)
        response = self.client.patch(
            url_conta(conta.pk), {"carteira": str(OUTRA_CARTEIRA)}, format="json"
        )
        self.assertEqual(response.status_code, 200)

    def test_delete_405(self):
        conta = conta_no_banco(self.profissional)
        self.assertEnvelope(self.client.delete(url_conta(conta.pk)), 405, "method_not_allowed")
        self.assertTrue(ContaRecebimento.objects.filter(pk=conta.pk).exists())

    def test_sem_token_401_em_todas_as_rotas(self):
        conta = conta_no_banco(self.profissional)
        self.sem_credencial()
        chamadas = (
            ("get", URL_CONTAS),
            ("post", URL_CONTAS),
            ("get", url_conta(conta.pk)),
            ("put", url_conta(conta.pk)),
            ("patch", url_conta(conta.pk)),
            ("delete", url_conta(conta.pk)),
        )
        for metodo, url in chamadas:
            with self.subTest(metodo=metodo, url=url):
                response = getattr(self.client, metodo)(
                    url, {"carteira": str(OUTRA_CARTEIRA)}, format="json"
                )
                self.assertEnvelope(response, 401, "not_authenticated")
        conta.refresh_from_db()
        self.assertEqual(conta.carteira, CARTEIRA_TESTE)

    def test_rota_da_003_continua_igual(self):
        conta_no_banco(self.profissional)
        response = self.client.get(f"/api/v1/profissionais/{self.profissional.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), CHAVES_DA_003)
