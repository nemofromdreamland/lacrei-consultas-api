"""Filtros das listas de contas de recebimento e de cobranças (FR-033; contracts/).

Mesmo padrão das listas de profissionais e consultas (ADR 0019, ADR 0025): a query string passa
por serializer, sem django-filter. Parâmetro vazio ou só com espaços é ignorado e parâmetro
repetido dá 400 (`apps/core/parametros.py`). A ordem da lista fica no `get_queryset` da view.
"""

from typing import Any

from django.db.models import QuerySet
from rest_framework import serializers
from rest_framework.filters import BaseFilterBackend
from rest_framework.request import Request

from apps.core.parametros import validar_parametros_da_lista
from apps.pagamentos.models import SituacaoCobranca

# Mensagens exatamente como em contracts/cobrancas.md (filtros da lista).
MENSAGEM_UUID_INVALIDO = "Informe um UUID válido."
_SITUACOES = [valor for valor, _ in SituacaoCobranca.choices]
MENSAGEM_SITUACAO_INVALIDA = (
    f"Situação inválida. Use {', '.join(_SITUACOES[:-1])} ou {_SITUACOES[-1]}."
)

# Parâmetro da query string → campo do modelo.
CAMPOS_FILTRADOS = {
    "profissional": "profissional_id",
    "consulta": "consulta_id",
    "situacao": "situacao",
}


class FiltrosContasSerializer(serializers.Serializer):
    profissional = serializers.UUIDField(
        required=False, error_messages={"invalid": MENSAGEM_UUID_INVALIDO}
    )


class FiltrosCobrancasSerializer(serializers.Serializer):
    consulta = serializers.UUIDField(
        required=False, error_messages={"invalid": MENSAGEM_UUID_INVALIDO}
    )
    situacao = serializers.ChoiceField(
        choices=SituacaoCobranca.choices,
        required=False,
        error_messages={"invalid_choice": MENSAGEM_SITUACAO_INVALIDA},
    )


class FiltroPagamentos(BaseFilterBackend):
    """Valida a query string com o `filtros_serializer` da view e aplica os filtros.

    Só vale na lista (armadilha 7): o `get_object` do DRF também passa pelos filtros, e na
    busca, na alteração e no cancelamento os parâmetros da lista são ignorados. Sem olhar se a
    pessoa profissional está ativa ou se a consulta existe: inexistente → lista vazia.
    """

    def filter_queryset(self, request: Request, queryset: QuerySet, view: Any) -> QuerySet:
        if getattr(view, "action", None) != "list":
            return queryset
        dados = validar_parametros_da_lista(view.filtros_serializer, request.query_params)
        filtros = {CAMPOS_FILTRADOS[parametro]: valor for parametro, valor in dados.items()}
        return queryset.filter(**filtros)
