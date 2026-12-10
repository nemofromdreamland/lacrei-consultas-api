"""Rotas do cadastro de profissionais (FR-001, FR-002).

Autenticação e permissão vêm do padrão global da spec 002 (JWT + IsAuthenticated). Cadastros
inativos ficam fora do queryset, então respondem 404 em todas as rotas (FR-012).
"""

from rest_framework import mixins, viewsets

from apps.core.paginacao import PaginacaoPadrao
from apps.profissionais.filtros import FiltroProfissionais
from apps.profissionais.models import Profissional
from apps.profissionais.serializers import ProfissionalSerializer
from apps.profissionais.services import atualizar_profissional, criar_profissional


class ProfissionalViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ProfissionalSerializer
    filter_backends = [FiltroProfissionais]
    pagination_class = PaginacaoPadrao

    def get_queryset(self):
        return Profissional.objects.filter(ativo=True)

    def perform_create(self, serializer):
        serializer.instance = criar_profissional(serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = atualizar_profissional(serializer.instance, serializer.validated_data)
