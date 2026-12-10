"""Rotas das consultas (FR-001, FR-002, FR-019).

Autenticação e permissão vêm do padrão global da spec 002 (JWT + IsAuthenticated). O queryset
traz todas as situações: consulta cancelada não é 404. As regras ficam nos serviços.
"""

from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from apps.consultas.filtros import (
    MENSAGEM_ORDEM_INVALIDA,
    MENSAGEM_PERIODO_INVALIDO,
    FiltroConsultas,
    FiltrosConsultasSerializer,
)
from apps.consultas.models import Consulta
from apps.consultas.serializers import ConsultaSerializer
from apps.consultas.services import (
    MENSAGEM_CONSULTA_CANCELADA,
    MENSAGEM_CONSULTA_INICIADA,
    MENSAGEM_HORARIO_OCUPADO,
    agendar_consulta,
    cancelar_consulta,
    remarcar_consulta,
)
from apps.core.paginacao import PaginacaoPadrao
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.schema import exemplo_de_erro, resposta_de_erro

# Respostas de erro escritas à mão (contracts/openapi.md da 005, contrato de erros da 004); as
# demais (401, 404, 415, 429, 500) vêm da AutoSchemaLacrei. Mensagens importadas dos serviços.
HORARIO_OCUPADO = exemplo_de_erro(
    "Horário ocupado", "conflict", {"inicio": [MENSAGEM_HORARIO_OCUPADO]}, 409
)
CONSULTA_INICIADA = exemplo_de_erro(
    "Consulta já começou", "conflict", {"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]}, 409
)
CONSULTA_CANCELADA = exemplo_de_erro(
    "Consulta cancelada", "conflict", {"non_field_errors": [MENSAGEM_CONSULTA_CANCELADA]}, 409
)
FILTRO_INVALIDO = resposta_de_erro(
    "Filtro, período ou ordem inválidos, ou parâmetro repetido (`validation_error`). Parâmetro "
    "vazio é ignorado.",
    [
        exemplo_de_erro(
            "Período inválido",
            "validation_error",
            {"inicio_ate": [MENSAGEM_PERIODO_INVALIDO]},
            400,
        ),
        exemplo_de_erro(
            "Ordem inválida", "validation_error", {"ordering": [MENSAGEM_ORDEM_INVALIDA]}, 400
        ),
        exemplo_de_erro(
            "Parâmetro repetido",
            "validation_error",
            {"situacao": [MENSAGEM_PARAMETRO_REPETIDO]},
            400,
        ),
    ],
)
DADOS_INVALIDOS = resposta_de_erro(
    "Dados inválidos (`validation_error`): formato, pessoa profissional inexistente ou inativa, "
    "início fora da janela; ou JSON ilegível."
)
REMARCACAO_RECUSADA = resposta_de_erro(
    "Horário que cruza outra consulta agendada, consulta que já começou ou consulta cancelada "
    "(`conflict`).",
    [HORARIO_OCUPADO, CONSULTA_INICIADA, CONSULTA_CANCELADA],
)


@extend_schema_view(
    list=extend_schema(
        summary="Listar e buscar consultas",
        description=(
            "Lista consultas agendadas e canceladas, 20 por página (`page_size` até 100), em "
            "ordem de início. Filtros: pessoa profissional (`profissional`), período do início "
            "(`inicio_de` e `inicio_ate`, datas inclusivas) e situação; `ordering` aceita "
            "`inicio`, `criado_em` e `atualizado_em`, com `-` para ordem decrescente."
        ),
        parameters=[FiltrosConsultasSerializer],
        responses={200: ConsultaSerializer, 400: FILTRO_INVALIDO},
    ),
    create=extend_schema(
        summary="Agendar consulta",
        description=(
            "Agenda uma consulta com uma pessoa profissional ativa, no futuro e em até 365 dias. "
            "O horário não pode cruzar outra consulta agendada da mesma pessoa profissional."
        ),
        responses={
            201: ConsultaSerializer,
            400: DADOS_INVALIDOS,
            409: resposta_de_erro(
                "Horário que cruza outra consulta agendada (`conflict`).", [HORARIO_OCUPADO]
            ),
        },
    ),
    retrieve=extend_schema(summary="Ver uma consulta"),
    update=extend_schema(
        summary="Remarcar ou corrigir uma consulta (todos os campos)",
        responses={200: ConsultaSerializer, 400: DADOS_INVALIDOS, 409: REMARCACAO_RECUSADA},
    ),
    partial_update=extend_schema(
        summary="Remarcar ou corrigir campos de uma consulta",
        responses={200: ConsultaSerializer, 400: DADOS_INVALIDOS, 409: REMARCACAO_RECUSADA},
    ),
    destroy=extend_schema(
        summary="Cancelar uma consulta",
        description=(
            "Cancelamento lógico: a consulta não é apagada, passa à situação `cancelada` e "
            "continua na lista e na busca."
        ),
        responses={
            204: OpenApiResponse(description="Consulta cancelada."),
            409: resposta_de_erro(
                "Consulta que já começou ou que já está cancelada (`conflict`).",
                [CONSULTA_INICIADA, CONSULTA_CANCELADA],
            ),
        },
    ),
)
class ConsultaViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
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

    def destroy(self, request, *args, **kwargs):
        # DELETE cancela (não apaga): a consulta continua na busca e na lista (FR-010, ADR 0022).
        cancelar_consulta(self.get_object().pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
