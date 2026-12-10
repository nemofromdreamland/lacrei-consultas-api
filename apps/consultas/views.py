"""Rotas das consultas (FR-001, FR-002, FR-019).

Autenticação e permissão vêm do padrão global da spec 002 (JWT + IsAuthenticated). O queryset
traz todas as situações: consulta cancelada não é 404. As regras ficam nos serviços.
"""

from rest_framework import mixins, viewsets

from apps.consultas.filtros import FiltroConsultas
from apps.consultas.models import Consulta
from apps.consultas.serializers import ConsultaSerializer
from apps.consultas.services import agendar_consulta, remarcar_consulta
from apps.core.paginacao import PaginacaoPadrao


class ConsultaViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ConsultaSerializer
    filter_backends = [FiltroConsultas]
    pagination_class = PaginacaoPadrao

    def get_queryset(self):
        # select_related não trava nada aqui: as releituras travadas ficam nos serviços (R2).
        return Consulta.objects.select_related("profissional")

    def perform_create(self, serializer):
        serializer.instance = agendar_consulta(serializer.validated_data)

    def perform_update(self, serializer):
        # get_object já deu 404 para inexistente ou id fora do formato; o serviço relê com trava.
        serializer.instance = remarcar_consulta(serializer.instance.pk, serializer.validated_data)
