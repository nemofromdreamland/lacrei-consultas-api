"""Regras de negócio dos pagamentos (spec 006; data-model.md "Serviços").

Funções testáveis sem HTTP, com `agora` injetável (padrão `timezone.now()`). Valores sempre em
`Decimal`, com a conta feita em centavos inteiros (nunca `float`).
"""

from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.pagamentos.constants import DIAS_ATE_VENCIMENTO

# Fuso das datas de vencimento e pagamento (research.md R12).
FUSO_VENCIMENTO = ZoneInfo("America/Sao_Paulo")

_CENTAVO = Decimal("0.01")


def calcular_divisao(valor: Decimal, percentual: int) -> tuple[Decimal, Decimal]:
    """Divide `valor` entre a pessoa profissional e a Lacrei Saúde (FR-011, research.md R5).

    A parte da pessoa profissional é `percentual`% do valor, arredondada para baixo ao centavo;
    o resto fica com a Lacrei Saúde. As duas partes somam exatamente o valor. Devolve
    `(valor_profissional, valor_lacrei)`, as duas com 2 casas.
    """
    valor_centavos = int(valor.quantize(_CENTAVO) * 100)
    parte_profissional = valor_centavos * percentual // 100
    parte_lacrei = valor_centavos - parte_profissional
    return Decimal(parte_profissional).scaleb(-2), Decimal(parte_lacrei).scaleb(-2)


def calcular_vencimento(inicio_consulta: datetime, agora: datetime) -> date:
    """Vencimento da cobrança (FR-037, research.md R12).

    `DIAS_ATE_VENCIMENTO` dias corridos depois do pedido, limitado à data da consulta e nunca
    antes do dia do pedido; as datas são as de `America/Sao_Paulo`.
    """
    hoje = timezone.localdate(agora, timezone=FUSO_VENCIMENTO)
    dia_da_consulta = timezone.localdate(inicio_consulta, timezone=FUSO_VENCIMENTO)
    vencimento = min(hoje + timedelta(days=DIAS_ATE_VENCIMENTO), dia_da_consulta)
    return max(vencimento, hoje)
