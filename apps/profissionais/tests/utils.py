"""Ajudas compartilhadas pelos testes da app profissionais."""

import itertools

from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.profissionais.models import Profissional

User = get_user_model()

_contador = itertools.count(1)


def dados_validos(**sobrescritos) -> dict:
    """Corpo válido como o exemplo do contrato; registro e e-mail únicos a cada chamada."""
    numero = next(_contador)
    dados = {
        "nome_social": "Ana Souza",
        "pronomes": "ela/dela",
        "profissao": "psicologia",
        "registro_profissional": f"CRP 06/{numero:05d}",
        "logradouro": "Rua Augusta",
        "numero": "1500",
        "complemento": "sala 12",
        "bairro": "Consolação",
        "cidade": "São Paulo",
        "uf": "SP",
        "cep": "01310100",
        "email": f"pessoa{numero}@exemplo.org",
        "telefone": "11999990000",
    }
    dados.update(sobrescritos)
    return dados


SENHA_DE_TESTE = "senha-de-teste-1234"


class ClienteAutenticadoMixin:
    """Mixin para APITestCase: conta da API e token real obtido pela rota da spec 002."""

    def setUp(self):
        super().setUp()
        User.objects.create_user(username="equipe-profissionais", password=SENHA_DE_TESTE)
        resposta = self.client.post(
            reverse("token_obter"),
            {"username": "equipe-profissionais", "password": SENHA_DE_TESTE},
            format="json",
        )
        self.access = resposta.json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")

    def sem_credencial(self) -> None:
        self.client.credentials()


def criar_no_banco(**sobrescritos) -> Profissional:
    """Cadastro gravado direto pelo ORM, com os dados válidos do contrato."""
    return Profissional.objects.create(**dados_validos(**sobrescritos))
