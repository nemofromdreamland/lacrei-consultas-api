"""Serviços de unicidade e exclusão lógica, sem HTTP (FR-008, FR-012, FR-016)."""

import uuid
from datetime import timedelta
from unittest import mock

from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import NotFound

from apps.core.exceptions import ConflictError
from apps.profissionais import services
from apps.profissionais.models import Profissional
from apps.profissionais.services import (
    MENSAGEM_EMAIL_EM_USO,
    MENSAGEM_REGISTRO_EM_USO,
    atualizar_profissional,
    conflitos_de_unicidade,
    criar_profissional,
    excluir_profissional,
)
from apps.profissionais.tests.test_modelo import criar


def dados(**sobrescritos) -> dict:
    base = {
        "nome_social": "Bia Lima",
        "profissao": "medicina",
        "registro_profissional": "CRM 99",
        "logradouro": "Rua B",
        "numero": "2",
        "bairro": "Centro",
        "cidade": "Recife",
        "uf": "PE",
        "cep": "50000000",
        "email": "bia@exemplo.org",
    }
    base.update(sobrescritos)
    return base


class ConflitosDeUnicidadeTests(TestCase):
    def setUp(self):
        self.existente = criar(registro_profissional="CRP 06/12345", email="ana@exemplo.org")

    def test_sem_conflito_devolve_dicionario_vazio(self):
        self.assertEqual(conflitos_de_unicidade("CRM 1", "outra@exemplo.org"), {})

    def test_conflito_de_registro_ignora_caixa_e_espacos(self):
        for registro in ("crp06/12345", "CRP 06/12345", " c r p 0 6 / 1 2 3 4 5"):
            with self.subTest(registro=registro):
                self.assertEqual(
                    conflitos_de_unicidade(registro, "outra@exemplo.org"),
                    {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]},
                )

    def test_conflito_de_email_ignora_caixa(self):
        self.assertEqual(
            conflitos_de_unicidade("CRM 1", "ANA@Exemplo.ORG"),
            {"email": [MENSAGEM_EMAIL_EM_USO]},
        )

    def test_conflito_nos_dois_campos_traz_os_dois(self):
        self.assertEqual(
            set(conflitos_de_unicidade("crp06/12345", "ana@exemplo.org")),
            {"registro_profissional", "email"},
        )

    def test_conflito_ignora_cadastro_inativo(self):
        Profissional.objects.filter(pk=self.existente.pk).update(ativo=False)
        self.assertEqual(conflitos_de_unicidade("CRP 06/12345", "ana@exemplo.org"), {})

    def test_conflito_ignora_o_proprio_cadastro_na_atualizacao(self):
        self.assertEqual(
            conflitos_de_unicidade("CRP 06/12345", "ana@exemplo.org", ignorar_id=self.existente.pk),
            {},
        )


class CriarProfissionalTests(TestCase):
    def test_criar_com_conflito_levanta_conflict_error_e_nao_grava(self):
        criar(registro_profissional="CRP 1", email="a@exemplo.org")
        with self.assertRaises(ConflictError) as contexto:
            criar_profissional(dados(registro_profissional="crp1"))
        self.assertEqual(
            contexto.exception.details, {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]}
        )
        self.assertEqual(Profissional.objects.count(), 1)

    def test_criar_quando_o_banco_recusa_converte_em_conflict_error(self):
        criar(registro_profissional="CRP 1", email="a@exemplo.org")
        casos = {
            "registro_profissional": dados(registro_profissional="CRP 1"),
            "email": dados(email="A@exemplo.org"),
        }
        for campo, enviado in casos.items():
            with (
                self.subTest(campo=campo),
                mock.patch.object(services, "conflitos_de_unicidade", return_value={}),
                self.assertRaises(ConflictError) as contexto,
            ):
                criar_profissional(enviado)
            self.assertEqual(list(contexto.exception.details), [campo])
        self.assertEqual(Profissional.objects.count(), 1)

    def test_integrity_error_de_outra_restricao_e_relancada(self):
        sem_diag = IntegrityError("outra falha")
        with (
            mock.patch.object(services, "conflitos_de_unicidade", return_value={}),
            mock.patch.object(Profissional.objects, "create", side_effect=sem_diag),
            self.assertRaises(IntegrityError),
        ):
            criar_profissional(dados())

    def test_criar_sem_conflito_grava_ativo(self):
        profissional = criar_profissional(dados())
        self.assertTrue(Profissional.objects.get(pk=profissional.pk).ativo)


class AtualizarProfissionalTests(TestCase):
    def setUp(self):
        self.primeiro = criar(registro_profissional="CRP 1", email="a@exemplo.org")
        self.segundo = criar(registro_profissional="CRP 2", email="b@exemplo.org")

    def test_atualizar_com_registro_de_outro_levanta_conflict_error(self):
        with self.assertRaises(ConflictError):
            atualizar_profissional(self.segundo, {"registro_profissional": "crp 1"})
        self.segundo.refresh_from_db()
        self.assertEqual(self.segundo.registro_profissional, "CRP 2")

    def test_atualizar_mantendo_os_proprios_valores_funciona(self):
        atualizado = atualizar_profissional(
            self.segundo, {"registro_profissional": "crp2", "cidade": "Olinda"}
        )
        atualizado.refresh_from_db()
        self.assertEqual(atualizado.cidade, "Olinda")
        self.assertEqual(atualizado.registro_profissional, "crp2")

    def test_atualizar_quando_o_banco_recusa_converte_em_conflict_error(self):
        with (
            mock.patch.object(services, "conflitos_de_unicidade", return_value={}),
            self.assertRaises(ConflictError) as contexto,
        ):
            atualizar_profissional(self.segundo, {"email": "A@exemplo.org"})
        self.assertEqual(contexto.exception.details, {"email": [MENSAGEM_EMAIL_EM_USO]})

    def test_atualizar_cadastro_excluido_depois_da_leitura_levanta_not_found(self):
        # A view já leu o cadastro quando outra requisição o exclui.
        lido_pela_view = Profissional.objects.get(pk=self.segundo.pk)
        excluir_profissional(self.segundo.pk)
        with self.assertRaises(NotFound):
            atualizar_profissional(lido_pela_view, {"cidade": "Olinda"})
        self.segundo.refresh_from_db()
        self.assertFalse(self.segundo.ativo)
        self.assertNotEqual(self.segundo.cidade, "Olinda")

    def test_atualizar_parcial_nao_desfaz_campo_gravado_por_outro_pedido(self):
        lido_pela_view = Profissional.objects.get(pk=self.segundo.pk)
        Profissional.objects.filter(pk=self.segundo.pk).update(bairro="Boa Vista")
        atualizar_profissional(lido_pela_view, {"cidade": "Olinda"})
        self.segundo.refresh_from_db()
        self.assertEqual(self.segundo.cidade, "Olinda")
        self.assertEqual(self.segundo.bairro, "Boa Vista")


class ExcluirProfissionalTests(TestCase):
    def test_excluir_marca_inativo_e_atualiza_data(self):
        profissional = criar()
        antes = timezone.now() - timedelta(seconds=1)
        Profissional.objects.filter(pk=profissional.pk).update(atualizado_em=antes)
        excluir_profissional(profissional.pk)
        profissional.refresh_from_db()
        self.assertFalse(profissional.ativo)
        self.assertGreater(profissional.atualizado_em, antes)

    def test_excluir_inativo_ou_inexistente_levanta_not_found(self):
        inativo = criar(ativo=False)
        for identificador in (inativo.pk, uuid.uuid4()):
            with self.subTest(id=identificador), self.assertRaises(NotFound):
                excluir_profissional(identificador)
