"""Rotas de contas de recebimento e de cobranças (contracts/).

Autenticação e permissão vêm do padrão global da spec 002 (JWT + IsAuthenticated). As views só
validam com serializer e chamam os serviços de `apps/pagamentos/services.py`.
"""

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from apps.core.paginacao import PaginacaoPadrao
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.schema import exemplo_de_erro, resposta_de_erro
from apps.pagamentos.fields import MENSAGEM_CPF_CNPJ_INVALIDO
from apps.pagamentos.filtros import (
    MENSAGEM_UUID_INVALIDO,
    FiltroPagamentos,
    FiltrosContasSerializer,
)
from apps.pagamentos.models import Cobranca, ContaRecebimento
from apps.pagamentos.serializers import (
    MENSAGEM_CAMPO_NAO_PERMITIDO,
    MENSAGEM_CARTEIRA_INVALIDA,
    MENSAGEM_FORMA_INVALIDA,
    MENSAGEM_VALOR_FORA_DA_FAIXA,
    CobrancaSerializer,
    ContaRecebimentoSerializer,
    PedidoCobrancaSerializer,
)
from apps.pagamentos.services import (
    MENSAGEM_COBRANCA_ATIVA,
    MENSAGEM_CONSULTA_CANCELADA_COBRANCA,
    MENSAGEM_CONSULTA_INEXISTENTE,
    MENSAGEM_CONSULTA_INICIADA_COBRANCA,
    MENSAGEM_CONTA_REPETIDA,
    MENSAGEM_PROFISSIONAL_IMUTAVEL,
    MENSAGEM_SEM_CONTA,
    alterar_conta,
    cadastrar_conta,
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
FALHA_DA_ASAAS = resposta_de_erro(
    "A Asaas não respondeu em 10 s, respondeu com erro ou recusou o pedido "
    "(`payment_gateway_error`). `details` é `null` e nada muda na API.",
    [exemplo_de_erro("Falha da Asaas", "payment_gateway_error", None, 502)],
)


@extend_schema_view(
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
)
class CobrancaViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    # Sem PUT e PATCH (405): para mudar valor ou forma, cancele e peça outra cobrança.
    serializer_class = CobrancaSerializer
    queryset = Cobranca.objects.all()

    def create(self, request, *args, **kwargs):
        pedido = PedidoCobrancaSerializer(data=request.data)
        pedido.is_valid(raise_exception=True)
        cobranca = criar_cobranca(pedido.validated_data)
        return Response(CobrancaSerializer(cobranca).data, status=status.HTTP_201_CREATED)
