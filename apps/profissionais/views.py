"""Rotas do cadastro de profissionais (FR-001, FR-002).

Autenticação e permissão vêm do padrão global da spec 002 (JWT + IsAuthenticated). Cadastros
inativos ficam fora do queryset, então respondem 404 em todas as rotas (FR-012).
"""

from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from apps.consultas.services import MENSAGEM_EXCLUSAO_COM_CONSULTA
from apps.core.paginacao import PaginacaoPadrao
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.schema import exemplo_de_erro, resposta_de_erro
from apps.profissionais.filtros import (
    MENSAGEM_ORDEM_INVALIDA,
    FiltroProfissionais,
    FiltrosProfissionaisSerializer,
)
from apps.profissionais.models import Profissional
from apps.profissionais.serializers import ProfissionalSerializer
from apps.profissionais.services import (
    MENSAGEM_EMAIL_EM_USO,
    MENSAGEM_REGISTRO_EM_USO,
    atualizar_profissional,
    criar_profissional,
    excluir_profissional,
)

# Respostas de erro escritas à mão (contracts/openapi.md da 005, contrato de erros da 003); as
# demais (401, 404, 415, 429, 500) vêm da AutoSchemaLacrei. Mensagens importadas dos serviços.
FILTRO_INVALIDO = resposta_de_erro(
    "Filtro ou ordem inválidos, ou parâmetro repetido (`validation_error`). Parâmetro vazio é "
    "ignorado.",
    [
        exemplo_de_erro(
            "Ordem inválida", "validation_error", {"ordering": [MENSAGEM_ORDEM_INVALIDA]}, 400
        ),
        exemplo_de_erro(
            "Parâmetro repetido",
            "validation_error",
            {"uf": [MENSAGEM_PARAMETRO_REPETIDO]},
            400,
        ),
    ],
)
DADOS_INVALIDOS = resposta_de_erro("Dados inválidos (`validation_error`) ou JSON ilegível.")
CADASTRO_EM_USO = resposta_de_erro(
    "Registro profissional ou e-mail já usado por outro cadastro ativo (`conflict`).",
    [
        exemplo_de_erro(
            "E-mail já cadastrado", "conflict", {"email": [MENSAGEM_EMAIL_EM_USO]}, 409
        ),
        exemplo_de_erro(
            "Registro já cadastrado",
            "conflict",
            {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]},
            409,
        ),
    ],
)


@extend_schema_view(
    list=extend_schema(
        summary="Listar pessoas profissionais",
        description=(
            "Lista os cadastros ativos, 20 por página (`page_size` até 100), em ordem de nome "
            "social. Filtros: profissão, UF, cidade e busca livre `q`; `ordering` aceita "
            "`nome_social`, `criado_em` e `atualizado_em`, com `-` para ordem decrescente."
        ),
        parameters=[FiltrosProfissionaisSerializer],
        responses={200: ProfissionalSerializer, 400: FILTRO_INVALIDO},
    ),
    create=extend_schema(
        summary="Cadastrar pessoa profissional",
        description="O nome social é o campo principal de identificação.",
        responses={201: ProfissionalSerializer, 400: DADOS_INVALIDOS, 409: CADASTRO_EM_USO},
    ),
    retrieve=extend_schema(summary="Ver uma pessoa profissional"),
    update=extend_schema(
        summary="Atualizar um cadastro (todos os campos)",
        responses={200: ProfissionalSerializer, 400: DADOS_INVALIDOS, 409: CADASTRO_EM_USO},
    ),
    partial_update=extend_schema(
        summary="Atualizar campos de um cadastro",
        responses={200: ProfissionalSerializer, 400: DADOS_INVALIDOS, 409: CADASTRO_EM_USO},
    ),
    destroy=extend_schema(
        summary="Excluir um cadastro",
        description=(
            "Exclusão lógica: o cadastro sai das listas e passa a responder 404. Recusada "
            "enquanto houver consulta agendada que ainda não terminou."
        ),
        responses={
            204: OpenApiResponse(description="Cadastro excluído."),
            409: resposta_de_erro(
                "Há consulta agendada que ainda não terminou (`conflict`).",
                [
                    exemplo_de_erro(
                        "Consulta que ainda não terminou",
                        "conflict",
                        {"non_field_errors": [MENSAGEM_EXCLUSAO_COM_CONSULTA]},
                        409,
                    )
                ],
            ),
        },
    ),
)
class ProfissionalViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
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

    def destroy(self, request, *args, **kwargs):
        # get_object garante 404 para inexistente, inativo ou id fora do formato.
        excluir_profissional(self.get_object().pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
