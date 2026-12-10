"""PUT e PATCH /api/v1/consultas/<id>/ (US4, FR-006 a FR-009, FR-017)."""

import uuid
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.consultas.services import (
    MENSAGEM_CONSULTA_CANCELADA,
    MENSAGEM_CONSULTA_INICIADA,
    MENSAGEM_HORARIO_OCUPADO,
    MENSAGEM_INICIO_NO_PASSADO,
    MENSAGEM_PROFISSIONAL_INVALIDO,
)
from apps.consultas.tests.utils import amanha_as, consulta_no_banco, dados_validos, url_detalhe
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco


class RemarcarConsultaTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()
        # Amanhã, 10:00–10:50.
        self.consulta = consulta_no_banco(profissional=self.profissional, inicio=amanha_as(10))
        self.url = url_detalhe(self.consulta.pk)

    def patch(self, dados, url=None, **extras):
        return self.client.patch(url or self.url, dados, format="json", **extras)

    def assertNaoMudou(self):
        antes = (self.consulta.inicio, self.consulta.fim, self.consulta.profissional_id)
        self.consulta.refresh_from_db()
        self.assertEqual(
            (self.consulta.inicio, self.consulta.fim, self.consulta.profissional_id), antes
        )
        self.assertEqual(self.consulta.nome_social_pessoa_atendida, "Bruno Lima")

    def test_put_completo_retorna_200_atualizado(self):
        outra = criar_no_banco(nome_social="Carla Dias")
        dados = dados_validos(
            outra,
            inicio=amanha_as(14, dias=2).isoformat(),
            duracao_minutos=30,
            nome_social_pessoa_atendida="Bruna Lima",
        )
        response = self.client.put(self.url, dados, format="json")
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(corpo["profissional"], str(outra.pk))
        self.assertEqual(corpo["profissional_nome_social"], "Carla Dias")
        self.assertEqual(corpo["inicio"], amanha_as(14, dias=2).isoformat())
        self.assertEqual(corpo["fim"], amanha_as(14, 30, dias=2).isoformat())
        self.assertEqual(corpo["nome_social_pessoa_atendida"], "Bruna Lima")

    def test_put_sem_duracao_mantem_a_atual(self):
        self.consulta.duracao_minutos = 90
        self.consulta.fim = self.consulta.inicio + timedelta(minutes=90)
        self.consulta.save()
        dados = dados_validos(self.profissional, inicio=amanha_as(15).isoformat())
        del dados["duracao_minutos"]
        response = self.client.put(self.url, dados, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["duracao_minutos"], 90)
        self.assertEqual(response.json()["fim"], amanha_as(16, 30).isoformat())

    def test_put_com_o_mesmo_inicio_perto_do_inicio_corrige_o_nome(self):
        # M-018: o PUT sempre envia `inicio`; sem mudança de horário, a janela não é conferida.
        perto = consulta_no_banco(
            profissional=self.profissional, inicio=timezone.now() + timedelta(seconds=30)
        )
        dados = dados_validos(
            self.profissional,
            inicio=perto.inicio.isoformat(),
            nome_social_pessoa_atendida="Bruna Lima",
        )
        response = self.client.put(url_detalhe(perto.pk), dados, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nome_social_pessoa_atendida"], "Bruna Lima")

    def test_put_sem_obrigatorio_retorna_400_e_nao_muda(self):
        dados = dados_validos(self.profissional, inicio=amanha_as(15).isoformat())
        del dados["nome_social_pessoa_atendida"]
        erro = self.assertEnvelope(
            self.client.put(self.url, dados, format="json"), 400, "validation_error"
        )
        self.assertIn("nome_social_pessoa_atendida", erro["details"])
        self.assertNaoMudou()

    def test_patch_muda_so_o_campo_enviado_e_recalcula_fim(self):
        response = self.patch({"inicio": amanha_as(14, dias=2).isoformat()})
        self.assertEqual(response.status_code, 200)
        corpo = response.json()
        self.assertEqual(corpo["inicio"], amanha_as(14, dias=2).isoformat())
        self.assertEqual(corpo["fim"], amanha_as(14, 50, dias=2).isoformat())
        self.assertEqual(corpo["duracao_minutos"], 50)
        self.assertEqual(corpo["profissional"], str(self.profissional.pk))
        self.assertEqual(corpo["nome_social_pessoa_atendida"], "Bruno Lima")

    def test_patch_para_o_passado_retorna_400(self):
        inicio = (timezone.now() - timedelta(hours=1)).isoformat()
        erro = self.assertEnvelope(self.patch({"inicio": inicio}), 400, "validation_error")
        self.assertEqual(erro["details"], {"inicio": [MENSAGEM_INICIO_NO_PASSADO]})
        self.assertNaoMudou()

    def test_patch_para_profissional_inativo_ou_inexistente_retorna_400(self):
        casos = {
            "inexistente": str(uuid.uuid4()),
            "inativo": str(criar_no_banco(ativo=False).pk),
            "fora do formato": "abc",
        }
        for nome, valor in casos.items():
            with self.subTest(caso=nome):
                erro = self.assertEnvelope(
                    self.patch({"profissional": valor}), 400, "validation_error"
                )
                self.assertEqual(
                    erro["details"], {"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]}
                )
        self.assertNaoMudou()

    def test_patch_sobre_outra_consulta_retorna_409_e_nao_muda(self):
        consulta_no_banco(profissional=self.profissional, inicio=amanha_as(14))
        erro = self.assertEnvelope(
            self.patch({"inicio": amanha_as(14, 30).isoformat()}), 409, "conflict"
        )
        self.assertEqual(erro["details"], {"inicio": [MENSAGEM_HORARIO_OCUPADO]})
        self.assertNaoMudou()

    def test_patch_consulta_iniciada_retorna_409(self):
        iniciada = consulta_no_banco(
            profissional=self.profissional, inicio=timezone.now() - timedelta(minutes=10)
        )
        erro = self.assertEnvelope(
            self.patch({"nome_social_pessoa_atendida": "Outra"}, url=url_detalhe(iniciada.pk)),
            409,
            "conflict",
        )
        self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]})
        iniciada.refresh_from_db()
        self.assertEqual(iniciada.nome_social_pessoa_atendida, "Bruno Lima")

    def test_patch_consulta_cancelada_retorna_409(self):
        self.consulta.situacao = "cancelada"
        self.consulta.save()
        erro = self.assertEnvelope(
            self.patch({"inicio": amanha_as(15).isoformat()}), 409, "conflict"
        )
        self.assertEqual(erro["details"], {"non_field_errors": [MENSAGEM_CONSULTA_CANCELADA]})
        self.assertNaoMudou()

    def test_id_situacao_fim_e_datas_enviados_sao_ignorados(self):
        criado_em = self.consulta.criado_em
        response = self.patch(
            {
                "id": str(uuid.uuid4()),
                "situacao": "cancelada",
                "fim": amanha_as(23).isoformat(),
                "criado_em": "2020-01-01T00:00:00-03:00",
                "atualizado_em": "2020-01-01T00:00:00-03:00",
            }
        )
        self.assertEqual(response.status_code, 200)
        self.consulta.refresh_from_db()
        self.assertEqual(response.json()["id"], str(self.consulta.pk))
        self.assertEqual(self.consulta.situacao, "agendada")
        self.assertEqual(self.consulta.fim, amanha_as(10, 50))
        self.assertEqual(self.consulta.criado_em, criado_em)

    def test_patch_atualiza_atualizado_em_e_mantem_criado_em(self):
        criado_em, atualizado_em = self.consulta.criado_em, self.consulta.atualizado_em
        response = self.patch({"nome_social_pessoa_atendida": "Bruna Lima"})
        self.assertEqual(response.status_code, 200)
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.criado_em, criado_em)
        self.assertGreater(self.consulta.atualizado_em, atualizado_em)

    def test_atualizar_inexistente_retorna_404(self):
        for identificador in (uuid.uuid4(), "abc"):
            with self.subTest(id=identificador):
                self.assertEnvelope(
                    self.patch(
                        {"nome_social_pessoa_atendida": "X"}, url=url_detalhe(identificador)
                    ),
                    404,
                    "not_found",
                )

    def test_parametros_de_lista_sao_ignorados_na_atualizacao(self):
        response = self.client.patch(
            f"{self.url}?situacao=xyz&profissional=abc",
            {"nome_social_pessoa_atendida": "Bruna Lima"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nome_social_pessoa_atendida"], "Bruna Lima")

    def test_put_e_patch_sem_credencial_retornam_401(self):
        self.sem_credencial()
        casos = {
            "PUT": lambda: self.client.put(
                self.url, dados_validos(self.profissional), format="json"
            ),
            "PATCH": lambda: self.patch({"nome_social_pessoa_atendida": "Outra"}),
        }
        for metodo, requisitar in casos.items():
            with self.subTest(metodo=metodo):
                self.assertEnvelope(requisitar(), 401, "not_authenticated")
        self.assertNaoMudou()
