"""Entrada e saída do cadastro de profissionais (FR-004 a FR-007, R4).

Todo texto passa pelo SanitizedCharField (constituição P3). Exceção: `profissao` usa
ChoiceField, que só aceita os códigos da lista fechada (ADR 0016). Gravação e unicidade ficam
nos serviços, chamados pela view.
"""

from typing import Any

from django.core.validators import EmailValidator, RegexValidator
from rest_framework import serializers

from apps.core.fields import SanitizedCharField
from apps.profissionais.models import UF, Profissao, Profissional

MENSAGEM_CEP = "Informe o CEP com 8 dígitos, sem hífen."
MENSAGEM_TELEFONE = "Informe o telefone com DDD, só números (10 ou 11 dígitos)."
MENSAGEM_UF = "Informe a sigla de uma unidade da federação (ex.: SP)."


class CampoUF(SanitizedCharField):
    """Sigla de UF em qualquer caixa, devolvida em maiúsculas; fora das 27 siglas → 400."""

    default_error_messages = {"invalida": MENSAGEM_UF}

    def __init__(self, **kwargs: Any) -> None:
        kwargs["max_length"] = 2
        super().__init__(**kwargs)

    def to_internal_value(self, data: Any) -> str:
        valor = super().to_internal_value(data).upper()
        if valor not in UF.values:
            self.fail("invalida")
        return valor


class ProfissionalSerializer(serializers.ModelSerializer):
    nome_social = SanitizedCharField(max_length=120)
    pronomes = SanitizedCharField(max_length=30, required=False, allow_blank=True)
    profissao = serializers.ChoiceField(choices=Profissao.choices)
    registro_profissional = SanitizedCharField(max_length=30)
    logradouro = SanitizedCharField(max_length=200)
    numero = SanitizedCharField(max_length=20)
    complemento = SanitizedCharField(max_length=100, required=False, allow_blank=True)
    bairro = SanitizedCharField(max_length=100)
    cidade = SanitizedCharField(max_length=100)
    uf = CampoUF()
    cep = SanitizedCharField(max_length=8, validators=[RegexValidator(r"^[0-9]{8}$", MENSAGEM_CEP)])
    email = SanitizedCharField(max_length=254, validators=[EmailValidator()])
    telefone = SanitizedCharField(
        max_length=11,
        required=False,
        allow_blank=True,
        validators=[RegexValidator(r"^[0-9]{10,11}$", MENSAGEM_TELEFONE)],
    )

    class Meta:
        model = Profissional
        fields = (
            "id",
            "nome_social",
            "pronomes",
            "profissao",
            "registro_profissional",
            "logradouro",
            "numero",
            "complemento",
            "bairro",
            "cidade",
            "uf",
            "cep",
            "email",
            "telefone",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "criado_em", "atualizado_em")
