"""Entrada e saída das contas de recebimento e das cobranças (contracts/; data-model.md).

Os serializers só validam o formato. Existência, situação e unicidade ficam nos serviços, que a
view chama. Campo desconhecido no corpo → 400 em `non_field_errors`, com o nome do campo, para
um erro de digitação não passar em silêncio (US1, cenário 5).
"""

from collections.abc import Mapping
from typing import Any

from rest_framework import serializers
from rest_framework.settings import api_settings

from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.pagamentos.models import ContaRecebimento

# Mensagens exatamente como em contracts/.
MENSAGEM_CAMPO_NAO_PERMITIDO = "Campo não permitido: {nome}."
MENSAGEM_CARTEIRA_INVALIDA = "Informe a carteira da Asaas (walletId) no formato UUID."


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
