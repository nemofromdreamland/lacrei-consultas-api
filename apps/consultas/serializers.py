"""Entrada e saída das consultas (FR-004, FR-005, FR-007; research.md R4, R5).

O único texto livre (`nome_social_pessoa_atendida`) passa pelo SanitizedCharField (constituição
P3). `profissional` é um UUID simples, sem consultar o cadastro: quem confere existência e
situação é o serviço, já com a trava (R2), e o formato inválido recebe a mesma mensagem do
inexistente e do inativo (FR-007). Gravação e regras ficam nos serviços, chamados pela view.
"""

from rest_framework import serializers

from apps.consultas.models import DURACAO_MAXIMA, DURACAO_MINIMA, Consulta
from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.core.fields import SanitizedCharField


class ConsultaSerializer(serializers.ModelSerializer):
    profissional = serializers.UUIDField(
        source="profissional_id", error_messages={"invalid": MENSAGEM_PROFISSIONAL_INVALIDO}
    )
    profissional_nome_social = serializers.CharField(
        source="profissional.nome_social", read_only=True
    )
    # Sem fuso, o DRF interpreta no fuso atual (America/Sao_Paulo) e responde com -03:00 (R4).
    inicio = serializers.DateTimeField()
    duracao_minutos = serializers.IntegerField(
        min_value=DURACAO_MINIMA, max_value=DURACAO_MAXIMA, required=False
    )
    nome_social_pessoa_atendida = SanitizedCharField(max_length=120)

    class Meta:
        model = Consulta
        fields = (
            "id",
            "profissional",
            "profissional_nome_social",
            "inicio",
            "duracao_minutos",
            "fim",
            "nome_social_pessoa_atendida",
            "situacao",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "fim", "situacao", "criado_em", "atualizado_em")
