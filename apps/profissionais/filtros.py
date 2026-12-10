"""Filtros e ordem da lista de profissionais (FR-009a, FR-010, FR-011, R6, R7).

A query string passa por serializer e pela regra de texto (constituição P3). Sem django-filter
e sem o OrderingFilter do DRF, que ignora campo inválido em silêncio (a spec pede 400).
"""

from typing import Any

from django.db.models import F, QuerySet
from django.db.models.expressions import Combinable
from django.db.models.functions import Collate
from rest_framework import serializers
from rest_framework.filters import BaseFilterBackend
from rest_framework.request import Request

from apps.core.fields import SanitizedCharField
from apps.core.parametros import validar_parametros_da_lista
from apps.profissionais.models import Profissao
from apps.profissionais.serializers import CampoUF

# Nome social com a collation ICU pt-BR: "Álvaro, ana, Ana, Bruno, carla, Zé" (ADR 0019). A
# collation padrão do banco (libc do Alpine) ordenaria por byte.
CAMPOS_DE_ORDEM: dict[str, Combinable] = {
    "nome_social": Collate(F("nome_social"), "pt-BR-x-icu"),
    "criado_em": F("criado_em"),
    "atualizado_em": F("atualizado_em"),
}
ORDEM_PADRAO = "nome_social"
MENSAGEM_ORDEM_INVALIDA = (
    "Ordem inválida. Use nome_social, criado_em ou atualizado_em, com '-' para ordem decrescente."
)


class FiltrosProfissionaisSerializer(serializers.Serializer):
    profissao = serializers.ChoiceField(choices=Profissao.choices, required=False, allow_blank=True)
    uf = CampoUF(required=False, allow_blank=True)
    cidade = SanitizedCharField(max_length=100, required=False, allow_blank=True)
    q = SanitizedCharField(max_length=120, required=False, allow_blank=True)
    ordering = SanitizedCharField(max_length=100, required=False, allow_blank=True)

    def validate_ordering(self, valor: str) -> list[str]:
        """Termos `campo` ou `-campo`, separados por vírgula, só com campos permitidos.

        Valor vazio não chega aqui: `validar_parametros_da_lista` o descarta antes (ADR 0025).
        """
        termos = [termo.strip() for termo in valor.split(",")]
        for termo in termos:
            if termo.removeprefix("-") not in CAMPOS_DE_ORDEM:
                raise serializers.ValidationError(MENSAGEM_ORDEM_INVALIDA)
        return termos


def _expressao_de_ordem(termo: str) -> Any:
    campo = termo.removeprefix("-")
    expressao = CAMPOS_DE_ORDEM[campo]
    return expressao.desc() if termo.startswith("-") else expressao.asc()


class FiltroProfissionais(BaseFilterBackend):
    """Valida a query string e aplica filtros e ordem.

    Parâmetro vazio ou só com espaços é ignorado; parâmetro repetido dá 400 (ADR 0025).

    Só vale na lista: o `get_object` do DRF também passa pelos filtros, e na busca, atualização
    e exclusão os parâmetros da lista são ignorados, como qualquer parâmetro desconhecido.
    """

    def filter_queryset(self, request: Request, queryset: QuerySet, view: Any) -> QuerySet:
        if getattr(view, "action", None) != "list":
            return queryset
        dados = validar_parametros_da_lista(FiltrosProfissionaisSerializer, request.query_params)

        if dados.get("profissao"):
            queryset = queryset.filter(profissao=dados["profissao"])
        if dados.get("uf"):
            queryset = queryset.filter(uf=dados["uf"])
        if dados.get("cidade"):
            queryset = queryset.filter(cidade__iexact=dados["cidade"])
        if dados.get("q"):
            queryset = queryset.filter(nome_social__icontains=dados["q"])

        termos = dados.get("ordering") or [ORDEM_PADRAO]
        # Sempre termina em id: desempate estável para a paginação não repetir nem pular.
        return queryset.order_by(*[_expressao_de_ordem(termo) for termo in termos], "id")
