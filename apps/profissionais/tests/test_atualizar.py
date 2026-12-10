"""PUT e PATCH em /api/v1/profissionais/<id>/ (US3, FR-001, FR-007)."""

import uuid
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco, dados_validos


def url_detalhe(identificador) -> str:
    return f"/api/v1/profissionais/{identificador}/"


class AtualizarProfissionalTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco(nome_social="Ana Souza", cidade="São Paulo")
        self.url = url_detalhe(self.profissional.pk)

    def put(self, dados):
        return self.client.put(self.url, dados, format="json")

    def patch(self, dados):
        return self.client.patch(self.url, dados, format="json")

    def test_put_completo_retorna_200_atualizado(self):
        novos = dados_validos(nome_social="Ana Lima", cidade="Recife", uf="pe")
        response = self.put(novos)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nome_social"], "Ana Lima")
        self.assertEqual(response.json()["uf"], "PE")
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.cidade, "Recife")
        self.assertEqual(self.profissional.email, novos["email"])

    def test_put_sem_obrigatorio_retorna_400_e_nao_muda(self):
        novos = dados_validos(nome_social="Outro Nome")
        del novos["email"]
        erro = self.assertEnvelope(self.put(novos), 400, "validation_error")
        self.assertIn("email", erro["details"])
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.nome_social, "Ana Souza")

    def test_put_omitindo_opcional_mantem_o_valor(self):
        novos = dados_validos()
        del novos["complemento"]
        self.assertEqual(self.put(novos).status_code, 200)
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.complemento, "sala 12")

    def test_patch_muda_so_o_campo_enviado(self):
        antes = Profissional.objects.filter(pk=self.profissional.pk).values().get()
        response = self.patch({"telefone": "1133334444"})
        self.assertEqual(response.status_code, 200)
        depois = Profissional.objects.filter(pk=self.profissional.pk).values().get()
        mudou = {campo for campo in antes if antes[campo] != depois[campo]}
        self.assertEqual(mudou, {"telefone", "atualizado_em"})

    def test_patch_apaga_opcional_com_texto_vazio(self):
        self.assertEqual(self.patch({"pronomes": ""}).json()["pronomes"], "")
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.pronomes, "")

    def test_patch_invalido_retorna_400_e_nao_muda(self):
        erro = self.assertEnvelope(
            self.patch({"cep": "01310-100", "cidade": "Recife"}), 400, "validation_error"
        )
        self.assertIn("cep", erro["details"])
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.cidade, "São Paulo")

    def test_patch_atualiza_atualizado_em_e_mantem_criado_em(self):
        antes = timezone.now() - timedelta(minutes=5)
        Profissional.objects.filter(pk=self.profissional.pk).update(
            criado_em=antes, atualizado_em=antes
        )
        self.patch({"cidade": "Recife"})
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.criado_em, antes)
        self.assertGreater(self.profissional.atualizado_em, antes)

    def test_id_datas_e_ativo_enviados_sao_ignorados(self):
        criado_em = self.profissional.criado_em
        response = self.patch(
            {
                "id": str(uuid.uuid4()),
                "criado_em": "2000-01-01T00:00:00Z",
                "atualizado_em": "2000-01-01T00:00:00Z",
                "ativo": False,
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], str(self.profissional.pk))
        self.profissional.refresh_from_db()
        self.assertTrue(self.profissional.ativo)
        self.assertEqual(self.profissional.criado_em, criado_em)
        self.assertNotEqual(self.profissional.atualizado_em.year, 2000)

    def test_atualizar_inexistente_retorna_404(self):
        response = self.client.patch(url_detalhe(uuid.uuid4()), {"cidade": "X"}, format="json")
        self.assertEnvelope(response, 404, "not_found")

    def test_atualizar_inativo_retorna_404(self):
        inativo = criar_no_banco(ativo=False)
        for metodo in (self.client.put, self.client.patch):
            with self.subTest(metodo=metodo.__name__):
                response = metodo(url_detalhe(inativo.pk), dados_validos(), format="json")
                self.assertEnvelope(response, 404, "not_found")
        inativo.refresh_from_db()
        self.assertFalse(inativo.ativo)

    def test_put_e_patch_sem_credencial_retornam_401(self):
        self.sem_credencial()
        for metodo in (self.client.put, self.client.patch):
            with self.subTest(metodo=metodo.__name__):
                response = metodo(self.url, dados_validos(nome_social="X"), format="json")
                self.assertEnvelope(response, 401, "not_authenticated")
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.nome_social, "Ana Souza")
