"""Modelo Profissional e restrições únicas parciais no banco (FR-003, FR-008, FR-012)."""

import uuid

from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.profissionais.models import Profissional


def criar(**sobrescritos) -> Profissional:
    dados = {
        "nome_social": "Ana Souza",
        "profissao": "psicologia",
        "registro_profissional": "CRP 06/12345",
        "logradouro": "Rua Augusta",
        "numero": "1500",
        "bairro": "Consolação",
        "cidade": "São Paulo",
        "uf": "SP",
        "cep": "01310100",
        "email": "ana@exemplo.org",
    }
    dados.update(sobrescritos)
    return Profissional.objects.create(**dados)


class ProfissionalModeloTests(TestCase):
    def test_id_e_uuid_gerado_automaticamente(self):
        profissional = criar()
        self.assertIsInstance(profissional.id, uuid.UUID)

    def test_opcionais_tem_texto_vazio_por_padrao(self):
        profissional = criar()
        profissional.refresh_from_db()
        self.assertEqual(profissional.pronomes, "")
        self.assertEqual(profissional.complemento, "")
        self.assertEqual(profissional.telefone, "")

    def test_cadastro_novo_e_ativo(self):
        self.assertTrue(criar().ativo)

    def test_banco_recusa_registro_repetido_com_outra_caixa_e_espacos(self):
        criar(registro_profissional="CRP 06/12345", email="a@exemplo.org")
        with self.assertRaises(IntegrityError), transaction.atomic():
            criar(registro_profissional="crp06/12345", email="b@exemplo.org")

    def test_banco_recusa_email_repetido_com_outra_caixa(self):
        criar(registro_profissional="CRP 1", email="ana@exemplo.org")
        with self.assertRaises(IntegrityError), transaction.atomic():
            criar(registro_profissional="CRP 2", email="ANA@Exemplo.org")

    def test_cadastro_inativo_nao_bloqueia_registro_nem_email(self):
        criar(ativo=False)
        segundo = criar()
        self.assertEqual(Profissional.objects.filter(ativo=True).get(), segundo)

    def test_registro_com_espaco_unicode_conta_como_diferente(self):
        # Limitação documentada (R2, ADR 0017): só o espaço comum U+0020 é ignorado.
        criar(registro_profissional="CRP 06/12345", email="a@exemplo.org")
        criar(registro_profissional="CRP 06/12345", email="b@exemplo.org")
        self.assertEqual(Profissional.objects.count(), 2)
