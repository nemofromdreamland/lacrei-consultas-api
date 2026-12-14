"""Rotas de contas de recebimento, de cobranças e o webhook da Asaas (contracts/).

Contas e cobranças usam o padrão global da spec 002 (JWT + IsAuthenticated). O webhook é a única
exceção (P3): sem JWT, com o token próprio da Asaas. As views só validam com serializer e chamam
os serviços de `apps/pagamentos/services.py`.
"""

from django.conf import settings
from django.core.exceptions import RequestDataTooBig
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.paginacao import PaginacaoPadrao
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.schema import exemplo_de_erro, resposta_de_erro
from apps.pagamentos.autenticacao import TokenWebhookAsaas
from apps.pagamentos.fields import MENSAGEM_CPF_CNPJ_INVALIDO
from apps.pagamentos.filtros import (
    MENSAGEM_SITUACAO_INVALIDA,
    MENSAGEM_UUID_INVALIDO,
    FiltroPagamentos,
    FiltrosCobrancasSerializer,
    FiltrosContasSerializer,
)
from apps.pagamentos.models import Cobranca, ContaRecebimento
from apps.pagamentos.serializers import (
    MENSAGEM_CAMPO_NAO_PERMITIDO,
    MENSAGEM_CARTEIRA_INVALIDA,
    MENSAGEM_FORMA_INVALIDA,
    MENSAGEM_PAGAMENTO_SEM_IDENTIFICADOR,
    MENSAGEM_VALOR_FORA_DA_FAIXA,
    CobrancaSerializer,
    ContaRecebimentoSerializer,
    EventoWebhookSerializer,
    PedidoCobrancaSerializer,
)
from apps.pagamentos.services import (
    MENSAGEM_CANCELAR_PAGA,
    MENSAGEM_COBRANCA_ATIVA,
    MENSAGEM_CONSULTA_CANCELADA_COBRANCA,
    MENSAGEM_CONSULTA_INEXISTENTE,
    MENSAGEM_CONSULTA_INICIADA_COBRANCA,
    MENSAGEM_CONTA_REPETIDA,
    MENSAGEM_JA_CANCELADA,
    MENSAGEM_PROFISSIONAL_IMUTAVEL,
    MENSAGEM_SEM_CONTA,
    alterar_conta,
    aplicar_evento,
    cadastrar_conta,
    cancelar_cobranca,
    criar_cobranca,
)

# Respostas de erro escritas à mão; as demais (401, 404, 415, 429, 500) vêm da AutoSchemaLacrei.
CAMPO_NAO_PERMITIDO = exemplo_de_erro(
    "Campo não permitido",
    "validation_error",
    {"non_field_errors": [MENSAGEM_CAMPO_NAO_PERMITIDO.format(nome="observacao")]},
    400,
)
CARTEIRA_INVALIDA = exemplo_de_erro(
    "Carteira fora do formato", "validation_error", {"carteira": [MENSAGEM_CARTEIRA_INVALIDA]}, 400
)
FILTRO_CONTAS_INVALIDO = resposta_de_erro(
    "Filtro inválido ou parâmetro repetido (`validation_error`). Parâmetro vazio é ignorado.",
    [
        exemplo_de_erro(
            "Pessoa profissional fora do formato",
            "validation_error",
            {"profissional": [MENSAGEM_UUID_INVALIDO]},
            400,
        ),
        exemplo_de_erro(
            "Parâmetro repetido",
            "validation_error",
            {"profissional": [MENSAGEM_PARAMETRO_REPETIDO]},
            400,
        ),
    ],
)
CONTA_INVALIDA = resposta_de_erro(
    "Dados inválidos (`validation_error`): formato, pessoa profissional inexistente ou inativa, "
    "carteira fora do formato UUID, campo não permitido; ou JSON ilegível.",
    [CARTEIRA_INVALIDA, CAMPO_NAO_PERMITIDO],
)
ALTERACAO_DE_CONTA_INVALIDA = resposta_de_erro(
    "Dados inválidos (`validation_error`): carteira fora do formato UUID, troca da pessoa "
    "profissional, campo não permitido; ou JSON ilegível.",
    [
        CARTEIRA_INVALIDA,
        exemplo_de_erro(
            "Troca da pessoa profissional",
            "validation_error",
            {"profissional": [MENSAGEM_PROFISSIONAL_IMUTAVEL]},
            400,
        ),
        CAMPO_NAO_PERMITIDO,
    ],
)
DESCRICAO_ALTERACAO = (
    "Só a carteira muda; `profissional` é opcional e, se vier, precisa ser a mesma pessoa "
    "profissional. Cobranças já criadas mantêm a carteira gravada nelas."
)


@extend_schema_view(
    list=extend_schema(
        summary="Listar contas de recebimento",
        description=(
            "Lista as contas de recebimento, 20 por página (`page_size` até 100), em ordem de "
            "criação. Filtro: pessoa profissional (`profissional`)."
        ),
        parameters=[FiltrosContasSerializer],
        responses={200: ContaRecebimentoSerializer, 400: FILTRO_CONTAS_INVALIDO},
    ),
    create=extend_schema(
        summary="Cadastrar conta de recebimento",
        description=(
            "Registra a carteira da Asaas (`walletId`) de uma pessoa profissional ativa, para "
            "a divisão das cobranças. Uma conta por pessoa profissional; a API não confere na "
            "Asaas se a carteira existe."
        ),
        responses={
            201: ContaRecebimentoSerializer,
            400: CONTA_INVALIDA,
            409: resposta_de_erro(
                "A pessoa profissional já tem conta de recebimento (`conflict`).",
                [
                    exemplo_de_erro(
                        "Conta repetida",
                        "conflict",
                        {"profissional": [MENSAGEM_CONTA_REPETIDA]},
                        409,
                    )
                ],
            ),
        },
    ),
    retrieve=extend_schema(summary="Ver uma conta de recebimento"),
    update=extend_schema(
        summary="Trocar a carteira de uma conta de recebimento (todos os campos)",
        description=DESCRICAO_ALTERACAO,
        responses={200: ContaRecebimentoSerializer, 400: ALTERACAO_DE_CONTA_INVALIDA},
    ),
    partial_update=extend_schema(
        summary="Trocar a carteira de uma conta de recebimento",
        description=DESCRICAO_ALTERACAO,
        responses={200: ContaRecebimentoSerializer, 400: ALTERACAO_DE_CONTA_INVALIDA},
    ),
)
class ContaRecebimentoViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    # Sem `DELETE` (405): a conta não é apagada nesta spec (FR-034). Sem docstring de propósito:
    # ela viraria a descrição das operações no schema.
    serializer_class = ContaRecebimentoSerializer
    filter_backends = [FiltroPagamentos]
    filtros_serializer = FiltrosContasSerializer
    pagination_class = PaginacaoPadrao
    # Sempre termina em id: desempate estável para a paginação não repetir nem pular.
    queryset = ContaRecebimento.objects.order_by("criado_em", "id")

    def perform_create(self, serializer):
        serializer.instance = cadastrar_conta(serializer.dados_do_servico())

    def perform_update(self, serializer):
        # get_object já deu 404 para inexistente ou id fora do formato.
        serializer.instance = alterar_conta(serializer.instance, serializer.dados_do_servico())


PEDIDO_INVALIDO = resposta_de_erro(
    "Dados inválidos (`validation_error`): consulta inexistente, valor fora da faixa ou com mais "
    "de duas casas, forma de pagamento inválida, CPF ou CNPJ inválido, campo obrigatório "
    "ausente ou campo não permitido; ou JSON ilegível.",
    [
        exemplo_de_erro(
            "Consulta inexistente",
            "validation_error",
            {"consulta": [MENSAGEM_CONSULTA_INEXISTENTE]},
            400,
        ),
        exemplo_de_erro(
            "Valor fora da faixa",
            "validation_error",
            {"valor": [MENSAGEM_VALOR_FORA_DA_FAIXA]},
            400,
        ),
        exemplo_de_erro(
            "Forma de pagamento inválida",
            "validation_error",
            {"forma_pagamento": [MENSAGEM_FORMA_INVALIDA]},
            400,
        ),
        exemplo_de_erro(
            "CPF ou CNPJ inválido",
            "validation_error",
            {"cpf_cnpj_pagador": [MENSAGEM_CPF_CNPJ_INVALIDO]},
            400,
        ),
        CAMPO_NAO_PERMITIDO,
    ],
)
COBRANCA_RECUSADA = resposta_de_erro(
    "A consulta não pode receber cobrança agora (`conflict`): cancelada, já começou, pessoa "
    "profissional sem conta de recebimento ou cobrança pendente ou paga. Nada é enviado à Asaas.",
    [
        exemplo_de_erro(
            "Consulta cancelada",
            "conflict",
            {"consulta": [MENSAGEM_CONSULTA_CANCELADA_COBRANCA]},
            409,
        ),
        exemplo_de_erro(
            "Consulta já começou",
            "conflict",
            {"consulta": [MENSAGEM_CONSULTA_INICIADA_COBRANCA]},
            409,
        ),
        exemplo_de_erro(
            "Sem conta de recebimento", "conflict", {"consulta": [MENSAGEM_SEM_CONTA]}, 409
        ),
        exemplo_de_erro("Cobrança ativa", "conflict", {"consulta": [MENSAGEM_COBRANCA_ATIVA]}, 409),
    ],
)
FILTRO_COBRANCAS_INVALIDO = resposta_de_erro(
    "Filtro inválido ou parâmetro repetido (`validation_error`). Parâmetro vazio é ignorado.",
    [
        exemplo_de_erro(
            "Consulta fora do formato",
            "validation_error",
            {"consulta": [MENSAGEM_UUID_INVALIDO]},
            400,
        ),
        exemplo_de_erro(
            "Situação inválida",
            "validation_error",
            {"situacao": [MENSAGEM_SITUACAO_INVALIDA]},
            400,
        ),
        exemplo_de_erro(
            "Parâmetro repetido",
            "validation_error",
            {"situacao": [MENSAGEM_PARAMETRO_REPETIDO]},
            400,
        ),
    ],
)
FALHA_DA_ASAAS = resposta_de_erro(
    "A Asaas não respondeu em 10 s, respondeu com erro ou recusou o pedido "
    "(`payment_gateway_error`). `details` é `null` e nada muda na API.",
    [exemplo_de_erro("Falha da Asaas", "payment_gateway_error", None, 502)],
)


@extend_schema_view(
    list=extend_schema(
        summary="Listar cobranças",
        description=(
            "Lista as cobranças, inclusive as canceladas, 20 por página (`page_size` até 100), "
            "da mais recente para a mais antiga. Filtros: consulta (`consulta`) e situação "
            "(`situacao`: `pendente`, `paga`, `vencida`, `cancelada` ou `estornada`)."
        ),
        parameters=[FiltrosCobrancasSerializer],
        responses={200: CobrancaSerializer, 400: FILTRO_COBRANCAS_INVALIDO},
    ),
    create=extend_schema(
        summary="Gerar a cobrança de uma consulta",
        description=(
            "Cria a cobrança na Asaas (PIX ou boleto), com a divisão entre a pessoa "
            "profissional e a Lacrei Saúde, e devolve o link de pagamento. A consulta precisa "
            "estar agendada, não ter começado, ter pessoa profissional com conta de recebimento "
            "e não ter cobrança pendente ou paga. O CPF ou CNPJ da pessoa pagadora só é enviado "
            "à Asaas: nunca é gravado nem devolvido."
        ),
        request=PedidoCobrancaSerializer,
        responses={
            201: CobrancaSerializer,
            400: PEDIDO_INVALIDO,
            409: COBRANCA_RECUSADA,
            502: FALHA_DA_ASAAS,
        },
    ),
    retrieve=extend_schema(
        summary="Ver uma cobrança",
        description="Cobrança cancelada também é encontrada, com `situacao` igual a `cancelada`.",
    ),
    destroy=extend_schema(
        summary="Cancelar uma cobrança",
        description=(
            "Cancela na Asaas uma cobrança `pendente` ou `vencida` e, com a confirmação, grava "
            "`cancelada` (não apaga: continua na lista e na busca). Se a Asaas já não tem a "
            "cobrança (removida no painel), também cancela. Cobrança paga não é cancelada aqui: "
            "o estorno é feito no painel da Asaas. Não muda a consulta."
        ),
        responses={
            204: OpenApiResponse(description="Cobrança cancelada."),
            409: resposta_de_erro(
                "Cobrança paga, cancelada ou estornada (`conflict`). Nada é enviado à Asaas.",
                [
                    exemplo_de_erro(
                        "Cobrança paga",
                        "conflict",
                        {"non_field_errors": [MENSAGEM_CANCELAR_PAGA]},
                        409,
                    ),
                    exemplo_de_erro(
                        "Cobrança já cancelada ou estornada",
                        "conflict",
                        {"non_field_errors": [MENSAGEM_JA_CANCELADA]},
                        409,
                    ),
                ],
            ),
            502: FALHA_DA_ASAAS,
        },
    ),
)
class CobrancaViewSet(
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    # Sem PUT e PATCH (405): para mudar valor ou forma, cancele e peça outra cobrança.
    serializer_class = CobrancaSerializer
    filter_backends = [FiltroPagamentos]
    filtros_serializer = FiltrosCobrancasSerializer
    pagination_class = PaginacaoPadrao
    # Mais recente primeiro; o id desempata, para a paginação não repetir nem pular.
    queryset = Cobranca.objects.order_by("-criado_em", "id")

    def create(self, request, *args, **kwargs):
        pedido = PedidoCobrancaSerializer(data=request.data)
        pedido.is_valid(raise_exception=True)
        cobranca = criar_cobranca(pedido.validated_data)
        return Response(CobrancaSerializer(cobranca).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        # DELETE cancela (não apaga), como o da consulta na 004 (research.md R6). get_object dá o
        # 404 de inexistente ou id fora do formato; o serviço relê com trava e decide.
        cancelar_cobranca(self.get_object().pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


def _tamanho_declarado(request: Request) -> int:
    """`Content-Length` do pedido; ausente ou ilegível conta como 0, como no Django e no DRF."""
    try:
        return int(request.META.get("CONTENT_LENGTH") or 0)
    except (TypeError, ValueError):
        return 0


EVENTO_INVALIDO = resposta_de_erro(
    "Corpo sem `event` ou sem `payment.id` e `payment.externalReference`, data fora do formato "
    "`AAAA-MM-DD` ou texto com controle ou HTML (`validation_error`); corpo que não é JSON "
    "(`parse_error`); `Content-Length` acima de 2,5 MB (`bad_request`, conferido antes de ler "
    "o corpo).",
    [
        exemplo_de_erro(
            "Sem identificador da cobrança",
            "validation_error",
            {"payment": {"non_field_errors": [MENSAGEM_PAGAMENTO_SEM_IDENTIFICADOR]}},
            400,
        ),
        exemplo_de_erro("Corpo que não é JSON", "parse_error", None, 400),
        exemplo_de_erro("Corpo grande demais", "bad_request", None, 400),
    ],
)


class WebhookAsaasView(APIView):
    # Única rota sem JWT (exceção da P3 e do AGENTS.md): só o token próprio da Asaas, no
    # cabeçalho `asaas-access-token`; um JWT no `Authorization` nem é lido. Fora do limite
    # anônimo (FR-019): a proteção é o token. Sem docstring de propósito (viraria descrição no
    # schema). O log do evento é o de `aplicar_evento` (id do evento, tipo, cobrança ou
    # "desconhecida", resultado); a view não registra um segundo.
    authentication_classes = [TokenWebhookAsaas]
    permission_classes = [AllowAny]
    throttle_classes = []
    http_method_names = ["post"]

    @extend_schema(
        summary="Receber aviso da Asaas (webhook)",
        description=(
            "Chamada pela Asaas quando uma cobrança muda: paga (`PAYMENT_RECEIVED`, "
            "`PAYMENT_CONFIRMED`), vencida (`PAYMENT_OVERDUE`), removida (`PAYMENT_DELETED`) "
            "ou estornada (`PAYMENT_REFUNDED`). Não usa o token de acesso da API: exige o "
            "cabeçalho `asaas-access-token` com o token cadastrado no painel da Asaas. "
            "Responde 200 também para evento repetido, fora de ordem, de outro tipo ou de "
            "cobrança desconhecida, sem mudar nada: receber o mesmo aviso várias vezes tem o "
            "efeito de recebê-lo uma vez. Campos do corpo que a API não usa são ignorados."
        ),
        auth=[],
        parameters=[
            OpenApiParameter(
                "asaas-access-token",
                OpenApiTypes.STR,
                OpenApiParameter.HEADER,
                required=True,
                description="Token do webhook cadastrado no painel da Asaas.",
            )
        ],
        request=EventoWebhookSerializer,
        responses={
            200: inline_serializer(
                "WebhookRecebido", {"recebido": serializers.BooleanField(default=True)}
            ),
            400: EVENTO_INVALIDO,
            401: resposta_de_erro(
                "Sem o cabeçalho `asaas-access-token`, com valor diferente do configurado ou "
                "sem token configurado no ambiente (`authentication_failed`). Token no corpo, "
                "na query string ou no `Authorization` não é lido.",
                [
                    exemplo_de_erro(
                        "Token do webhook ausente ou errado", "authentication_failed", None, 401
                    )
                ],
            ),
        },
        examples=[
            OpenApiExample(
                "Pagamento recebido",
                value={
                    "id": "evt_05b708f961d739ea7eba7e4db318f621",
                    "event": "PAYMENT_RECEIVED",
                    "payment": {
                        "id": "pay_080225913252",
                        "externalReference": "3f6c1a52-8d0e-4b7a-9c61-2f5e8a1d4b90.1",
                        "paymentDate": "2026-12-14",
                    },
                },
                request_only=True,
            ),
            OpenApiExample("Recebido", value={"recebido": True}, response_only=True),
        ],
    )
    def post(self, request: Request) -> Response:
        # A autenticação já rodou (o 401 vem antes deste ponto). O limite do Django
        # (DATA_UPLOAD_MAX_MEMORY_SIZE) não vale para o JSON lido pelo DRF; por isso o tamanho
        # declarado é conferido antes de ler o corpo (research.md R9). RequestDataTooBig vira
        # 400 `bad_request` no envelope, pelo handler da spec 001.
        if _tamanho_declarado(request) > settings.DATA_UPLOAD_MAX_MEMORY_SIZE:
            raise RequestDataTooBig()
        evento = EventoWebhookSerializer(data=request.data)
        evento.is_valid(raise_exception=True)
        aplicar_evento(evento.validated_data)
        return Response({"recebido": True})
