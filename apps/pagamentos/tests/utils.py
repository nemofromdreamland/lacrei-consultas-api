"""Utilitários dos testes de pagamentos.

Todos os documentos e identificadores são fictícios: os CPFs e CNPJs só passam na conta dos
dígitos verificadores e não pertencem a ninguém.
"""

import itertools
import uuid
from datetime import timedelta
from decimal import ROUND_FLOOR, Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.consultas.models import Consulta
from apps.consultas.tests.utils import consulta_no_banco
from apps.pagamentos.models import Cobranca, ContaRecebimento
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import criar_no_banco

User = get_user_model()

# CPF fictício com dígitos válidos, sem e com máscara.
CPFS_VALIDOS = ("52998224725", "529.982.247-25")

# CNPJ fictício com dígitos válidos, sem e com máscara.
CNPJS_VALIDOS = ("11222333000181", "11.222.333/0001-81")

# Carteira (walletId) fictícia da pessoa profissional.
CARTEIRA_TESTE = uuid.UUID("00000000-0000-4000-8000-000000000006")

# Token fictício do webhook, o mesmo de config/settings/test.py.
TOKEN_WEBHOOK_TESTE = settings.ASAAS_WEBHOOK_TOKEN

URL_COBRANCAS = "/api/v1/cobrancas/"
URL_CONTAS = "/api/v1/contas-recebimento/"
URL_WEBHOOK = "/api/v1/webhooks/asaas/"

SENHA_DE_TESTE = "senha-de-teste-1234"

_contador = itertools.count(1)


def url_cobranca(identificador) -> str:
    return f"{URL_COBRANCAS}{identificador}/"


def url_conta(identificador) -> str:
    return f"{URL_CONTAS}{identificador}/"


def conta_no_banco(
    profissional: Profissional | None = None, carteira: uuid.UUID = CARTEIRA_TESTE
) -> ContaRecebimento:
    """Conta de recebimento gravada direto pelo ORM."""
    if profissional is None:
        profissional = criar_no_banco()
    return ContaRecebimento.objects.create(profissional=profissional, carteira=carteira)


def cobranca_no_banco(
    consulta: Consulta | None = None,
    situacao: str = "pendente",
    valor: Decimal = Decimal("150.00"),
    percentual: int = 80,
    **campos,
) -> Cobranca:
    """Cobrança gravada direto pelo ORM, com a divisão calculada como a do serviço.

    Referência `"<consulta>.<n>"`; `asaas_id` e `asaas_cliente_id` únicos e de mentira. `campos`
    sobrescreve qualquer coluna (inclusive as partes, para testar as restrições do banco).
    """
    if consulta is None:
        consulta = consulta_no_banco()
    numero = next(_contador)
    valor_profissional = (valor * percentual / 100).quantize(Decimal("0.01"), ROUND_FLOOR)
    dados = {
        "consulta": consulta,
        "referencia": f"{consulta.pk}.{Cobranca.objects.filter(consulta=consulta).count() + 1}",
        "valor": valor,
        "forma_pagamento": "pix",
        "percentual_profissional": percentual,
        "valor_profissional": valor_profissional,
        "valor_lacrei": valor - valor_profissional,
        "carteira_profissional": CARTEIRA_TESTE,
        "situacao": situacao,
        "vencimento": timezone.localdate() + timedelta(days=1),
        "link_pagamento": f"https://pagamento.mock.invalid/i/pay_teste_{numero}",
        "asaas_id": f"pay_teste_{numero:012d}",
        "asaas_cliente_id": f"cus_teste_{numero:012d}",
    }
    dados.update(campos)
    return Cobranca.objects.create(**dados)


def dados_cobranca(consulta: Consulta, /, **sobrescritos) -> dict:
    """Corpo válido do `POST /api/v1/cobrancas/`, como o exemplo do contrato."""
    dados = {
        "consulta": str(consulta.pk),
        "valor": "150.00",
        "forma_pagamento": "pix",
        "cpf_cnpj_pagador": CPFS_VALIDOS[0],
    }
    dados.update(sobrescritos)
    return dados


def evento(tipo: str, asaas_id: str | None = None, referencia: str | None = None, **pagamento):
    """Corpo de uma notificação do webhook no formato da Asaas (research.md R1.5)."""
    corpo_pagamento = {
        "object": "payment",
        "id": asaas_id or f"pay_teste_{next(_contador):012d}",
        "externalReference": referencia,
        "status": "PENDING",
    }
    corpo_pagamento.update(pagamento)
    return {
        "id": f"evt_teste_{uuid.uuid4().hex}",
        "event": tipo,
        "dateCreated": timezone.localtime().strftime("%Y-%m-%d %H:%M:%S"),
        "account": {"id": "acc_teste"},
        "payment": corpo_pagamento,
    }


class ClienteAutenticadoMixin:
    """Mixin para APITestCase: conta da API e token real obtido pela rota da spec 002."""

    def setUp(self):
        super().setUp()
        User.objects.create_user(username="equipe-pagamentos", password=SENHA_DE_TESTE)
        resposta = self.client.post(
            reverse("token_obter"),
            {"username": "equipe-pagamentos", "password": SENHA_DE_TESTE},
            format="json",
        )
        self.access = resposta.json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")

    def sem_credencial(self) -> None:
        self.client.credentials()
