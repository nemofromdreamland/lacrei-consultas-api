"""Entrada e saída das contas de recebimento e das cobranças (contracts/; data-model.md).

Os serializers só validam o formato. Situação e unicidade ficam nos serviços, que a view chama.
A única existência conferida aqui é a da consulta do pedido de cobrança, porque o contrato a põe
entre os 400 de formato (o serviço confere de novo, já com a trava). Campo desconhecido no corpo
→ 400 em `non_field_errors`, com o nome do campo, para um erro de digitação não passar em
silêncio (US1, cenário 5).
"""

from collections.abc import Mapping
from typing import Any

from rest_framework import serializers
from rest_framework.settings import api_settings

from apps.consultas.models import Consulta
from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.pagamentos.constants import VALOR_MAXIMO, VALOR_MINIMO
from apps.pagamentos.fields import CpfCnpjField
from apps.pagamentos.models import Cobranca, ContaRecebimento, FormaPagamento
from apps.pagamentos.services import MENSAGEM_CONSULTA_INEXISTENTE

# Mensagens exatamente como em contracts/.
MENSAGEM_CAMPO_NAO_PERMITIDO = "Campo não permitido: {nome}."
MENSAGEM_CARTEIRA_INVALIDA = "Informe a carteira da Asaas (walletId) no formato UUID."
MENSAGEM_VALOR_FORA_DA_FAIXA = "O valor deve ficar entre R$ 10,00 e R$ 5.000,00."
MENSAGEM_FORMA_INVALIDA = "Forma de pagamento inválida. Use pix ou boleto."


class RecusaCamposDesconhecidosMixin:
    """Recusa, antes de validar os campos, qualquer chave que o serializer não declara.

    Campos só de leitura declarados (como `id`) são aceitos e ignorados, como no resto da API:
    devolver no `PUT` o que veio no `GET` não é erro.
    """

    def to_internal_value(self, data: Any) -> Any:
        if isinstance(data, Mapping):
            desconhecidos = sorted(set(data) - set(self.fields))
            if desconhecidos:
                raise serializers.ValidationError(
                    {
                        api_settings.NON_FIELD_ERRORS_KEY: [
                            MENSAGEM_CAMPO_NAO_PERMITIDO.format(nome=nome) for nome in desconhecidos
                        ]
                    }
                )
        return super().to_internal_value(data)


class UUIDEmTextoField(serializers.UUIDField):
    """UUID só como texto: o `UUIDField` do DRF aceita um número e o converte (`123` vira
    `00000000-0000-0000-0000-00000000007b`), o que gravaria uma carteira que ninguém informou."""

    def to_internal_value(self, data: Any) -> Any:
        if not isinstance(data, str):
            self.fail("invalid", value=data)
        return super().to_internal_value(data)


class ContaRecebimentoSerializer(RecusaCamposDesconhecidosMixin, serializers.ModelSerializer):
    """Carteira da Asaas (`walletId`) de uma pessoa profissional, usada na divisão das cobranças.

    `profissional` é obrigatório no cadastro; na alteração é opcional e, se vier, precisa ser a
    mesma pessoa profissional.
    """

    # Esta docstring vai para o schema OpenAPI (contracts/contas-recebimento.md). Formato inválido
    # de `profissional` recebe a mesma mensagem do inexistente e do inativo, como na 004.
    profissional = serializers.UUIDField(
        source="profissional_id", error_messages={"invalid": MENSAGEM_PROFISSIONAL_INVALIDO}
    )
    carteira = UUIDEmTextoField(error_messages={"invalid": MENSAGEM_CARTEIRA_INVALIDA})

    class Meta:
        model = ContaRecebimento
        fields = ("id", "profissional", "carteira", "criado_em", "atualizado_em")
        read_only_fields = ("id", "criado_em", "atualizado_em")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if isinstance(self.instance, ContaRecebimento):
            self.fields["profissional"].required = False

    def dados_do_servico(self) -> dict[str, Any]:
        """Dados validados com as chaves que os serviços esperam (`profissional`, `carteira`)."""
        dados = dict(self.validated_data)
        if "profissional_id" in dados:
            dados["profissional"] = dados.pop("profissional_id")
        return dados


class PedidoCobrancaSerializer(RecusaCamposDesconhecidosMixin, serializers.Serializer):
    """Pedido de cobrança de uma consulta. O CPF ou CNPJ só é enviado à Asaas: nunca é gravado
    nem devolvido."""

    # Esta docstring vai para o schema OpenAPI (contracts/cobrancas.md, "Corpo do pedido").
    # Formato inválido de `consulta` recebe a mesma mensagem da inexistente.
    consulta = UUIDEmTextoField(error_messages={"invalid": MENSAGEM_CONSULTA_INEXISTENTE})
    valor = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=VALOR_MINIMO,
        max_value=VALOR_MAXIMO,
        error_messages={
            "min_value": MENSAGEM_VALOR_FORA_DA_FAIXA,
            "max_value": MENSAGEM_VALOR_FORA_DA_FAIXA,
        },
    )
    forma_pagamento = serializers.ChoiceField(
        choices=FormaPagamento.choices,
        default=FormaPagamento.PIX,
        error_messages={
            "invalid_choice": MENSAGEM_FORMA_INVALIDA,
            "blank": MENSAGEM_FORMA_INVALIDA,
            "null": MENSAGEM_FORMA_INVALIDA,
        },
    )
    cpf_cnpj_pagador = CpfCnpjField()

    def validate_consulta(self, valor):
        # Sem trava: só o 400 do contrato. O serviço relê a consulta travada antes de decidir.
        if not Consulta.objects.filter(pk=valor).exists():
            raise serializers.ValidationError(MENSAGEM_CONSULTA_INEXISTENTE)
        return valor


class CobrancaSerializer(serializers.ModelSerializer):
    """Cobrança de uma consulta, com a divisão entre a pessoa profissional e a Lacrei Saúde.
    `valor_lacrei` é a parte bruta: a taxa da Asaas sai dela."""

    # Nunca aparecem: `asaas_cliente_id`, `referencia` nem o documento da pessoa pagadora (P5).
    class Meta:
        model = Cobranca
        fields = (
            "id",
            "consulta",
            "valor",
            "forma_pagamento",
            "percentual_profissional",
            "valor_profissional",
            "valor_lacrei",
            "carteira_profissional",
            "situacao",
            "vencimento",
            "link_pagamento",
            "asaas_id",
            "data_pagamento",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = fields
