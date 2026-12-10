"""Filtros e ordem da lista de consultas (FR-011 a FR-014; research.md R6, ADR 0023).

Mesmo padrão da lista de profissionais (ADR 0019): a query string passa por serializer, sem
django-filter e sem o OrderingFilter do DRF, que ignora campo inválido em silêncio (a spec pede
400). O nome da pessoa atendida não é filtro: dado de saúde fora da URL.
"""

from datetime import date, datetime, time, timedelta
from typing import Any

from django.db.models import F, QuerySet
from django.db.models.expressions import Combinable
from django.utils import timezone
from rest_framework import serializers
from rest_framework.filters import BaseFilterBackend
from rest_framework.request import Request

from apps.consultas.models import SituacaoConsulta
from apps.core.fields import SanitizedCharField

CAMPOS_DE_ORDEM: dict[str, Combinable] = {
    "inicio": F("inicio"),
    "criado_em": F("criado_em"),
    "atualizado_em": F("atualizado_em"),
}
ORDEM_PADRAO = "inicio"
MENSAGEM_ORDEM_INVALIDA = (
    "Ordem inválida. Use inicio, criado_em ou atualizado_em, com '-' para ordem decrescente."
)
MENSAGEM_PERIODO_INVALIDO = "A data final precisa ser igual ou posterior à data inicial."


class FiltrosConsultasSerializer(serializers.Serializer):
    profissional = serializers.UUIDField(required=False)
    inicio_de = serializers.DateField(required=False)
    inicio_ate = serializers.DateField(required=False)
    situacao = serializers.ChoiceField(choices=SituacaoConsulta.choices, required=False)
    ordering = SanitizedCharField(max_length=100, required=False)

    def validate_ordering(self, valor: str) -> list[str]:
        """Termos `campo` ou `-campo`, separados por vírgula, só com campos permitidos."""
        termos = [termo.strip() for termo in valor.split(",")]
        for termo in termos:
            if termo.removeprefix("-") not in CAMPOS_DE_ORDEM:
                raise serializers.ValidationError(MENSAGEM_ORDEM_INVALIDA)
        return termos

    def validate(self, dados: dict[str, Any]) -> dict[str, Any]:
        inicio_de, inicio_ate = dados.get("inicio_de"), dados.get("inicio_ate")
        if inicio_de and inicio_ate and inicio_de > inicio_ate:
            raise serializers.ValidationError({"inicio_ate": [MENSAGEM_PERIODO_INVALIDO]})
        return dados


def _meia_noite(dia: date) -> datetime:
    """00:00 do dia no fuso atual (America/Sao_Paulo)."""
    return timezone.make_aware(datetime.combine(dia, time.min))


def _expressao_de_ordem(termo: str) -> Any:
    expressao = CAMPOS_DE_ORDEM[termo.removeprefix("-")]
    return expressao.desc() if termo.startswith("-") else expressao.asc()


class FiltroConsultas(BaseFilterBackend):
    """Valida a query string e aplica filtros e ordem.

    Só vale na lista: o `get_object` do DRF também passa pelos filtros, e na busca, atualização
    e cancelamento os parâmetros da lista são ignorados. Parâmetro vazio é ignorado antes da
    validação, porque `UUIDField` e `DateField` recusam texto vazio com 400 (R6).
    """

    def filter_queryset(self, request: Request, queryset: QuerySet, view: Any) -> QuerySet:
        if getattr(view, "action", None) != "list":
            return queryset
        preenchidos = {chave: valor for chave, valor in request.query_params.items() if valor != ""}
        filtros = FiltrosConsultasSerializer(data=preenchidos)
        filtros.is_valid(raise_exception=True)
        dados = filtros.validated_data

        if "profissional" in dados:
            # Sem olhar `ativo`: o histórico de quem saiu continua disponível; inexistente → vazio.
            queryset = queryset.filter(profissional_id=dados["profissional"])
        if "inicio_de" in dados:
            queryset = queryset.filter(inicio__gte=_meia_noite(dados["inicio_de"]))
        # Com a maior data do Python não há dia seguinte (OverflowError, E-017), e o limite não
        # filtraria nada: toda consulta começa antes do fim de 31/12/9999.
        if "inicio_ate" in dados and dados["inicio_ate"] < date.max:
            # Antes da meia-noite do dia seguinte: a data final entra inteira.
            queryset = queryset.filter(
                inicio__lt=_meia_noite(dados["inicio_ate"] + timedelta(days=1))
            )
        if "situacao" in dados:
            queryset = queryset.filter(situacao=dados["situacao"])

        termos = dados.get("ordering") or [ORDEM_PADRAO]
        # Sempre termina em id: desempate estável para a paginação não repetir nem pular.
        return queryset.order_by(*[_expressao_de_ordem(termo) for termo in termos], "id")
