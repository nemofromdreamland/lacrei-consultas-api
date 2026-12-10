"""Campos de serializer compartilhados pelas apps (constituição P3)."""

from typing import Any

from rest_framework import serializers

from apps.core.sanitizers import contem_controle, contem_html


class SanitizedCharField(serializers.CharField):
    """Texto de entrada: remove espaços nas pontas e recusa controle, HTML e excesso de tamanho.

    Recusa em vez de limpar: o texto nunca é alterado além dos espaços nas pontas. O tamanho é
    validado pelo MaxLengthValidator do DRF depois desta regra, com a mensagem do limite.
    """

    default_error_messages = {
        "controle": "Este campo não pode conter caracteres de controle.",
        "html": "Este campo não pode conter HTML.",
    }

    def __init__(self, *, multilinha: bool = False, **kwargs: Any) -> None:
        if kwargs.get("max_length") is None:
            raise TypeError("SanitizedCharField exige max_length.")
        kwargs.setdefault("trim_whitespace", True)
        self.multilinha = multilinha
        super().__init__(**kwargs)

    def to_internal_value(self, data: Any) -> str:
        valor = super().to_internal_value(data)
        if contem_controle(valor, self.multilinha):
            self.fail("controle")
        if contem_html(valor):
            self.fail("html")
        return valor
