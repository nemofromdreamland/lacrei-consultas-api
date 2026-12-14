"""Campo de CPF ou CNPJ da pessoa pagadora (research.md R10, FR-032).

O documento só é lido para ser enviado à Asaas na criação do cliente: o campo é só de escrita,
nunca é guardado e nenhuma recusa repete o valor recebido (constituição P3 e P5).
"""

import re
from typing import Any

from rest_framework import serializers

MENSAGEM_CPF_CNPJ_INVALIDO = "CPF ou CNPJ inválido."

TAMANHO_CPF = 11
TAMANHO_CNPJ = 14

# Só dígitos ASCII e a pontuação das máscaras; `\d` aceitaria dígitos de outros alfabetos.
_FORMATO_ACEITO = re.compile(r"[0-9./-]+")

_PESOS_CNPJ = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _digito_verificador(digitos: str, pesos: tuple[int, ...]) -> int:
    """Dígito pelo módulo 11: resto menor que 2 vira 0; senão, 11 menos o resto."""
    resto = sum(int(digito) * peso for digito, peso in zip(digitos, pesos, strict=True)) % 11
    return 0 if resto < 2 else 11 - resto


def cpf_valido(digitos: str) -> bool:
    """Confere os dois dígitos verificadores de um CPF de 11 dígitos."""
    primeiro = _digito_verificador(digitos[:9], tuple(range(10, 1, -1)))
    segundo = _digito_verificador(digitos[:10], tuple(range(11, 1, -1)))
    return digitos[9:] == f"{primeiro}{segundo}"


def cnpj_valido(digitos: str) -> bool:
    """Confere os dois dígitos verificadores de um CNPJ de 14 dígitos."""
    primeiro = _digito_verificador(digitos[:12], _PESOS_CNPJ)
    segundo = _digito_verificador(digitos[:13], (6, *_PESOS_CNPJ))
    return digitos[12:] == f"{primeiro}{segundo}"


class CpfCnpjField(serializers.CharField):
    """CPF (11 dígitos) ou CNPJ (14), com ou sem `.`, `-` e `/`; devolve só os dígitos.

    Recusa qualquer outro caractere (inclusive espaço, sem aparar), tamanho diferente de 11 e
    14 dígitos, sequência de um só dígito repetido e dígito verificador errado, sempre com a
    mesma mensagem fixa, que nunca repete o valor.
    """

    def __init__(self, **kwargs: Any) -> None:
        kwargs["write_only"] = True
        kwargs.setdefault("max_length", 18)
        kwargs["trim_whitespace"] = False
        kwargs["error_messages"] = {
            **kwargs.get("error_messages", {}),
            "invalid": MENSAGEM_CPF_CNPJ_INVALIDO,
            "blank": MENSAGEM_CPF_CNPJ_INVALIDO,
            "max_length": MENSAGEM_CPF_CNPJ_INVALIDO,
            "null_characters_not_allowed": MENSAGEM_CPF_CNPJ_INVALIDO,
            "surrogate_characters_not_allowed": MENSAGEM_CPF_CNPJ_INVALIDO,
        }
        super().__init__(**kwargs)

    def to_internal_value(self, data: Any) -> str:
        if not isinstance(data, str) or len(data) > self.max_length:
            self.fail("invalid")
        if not _FORMATO_ACEITO.fullmatch(data):
            self.fail("invalid")
        digitos = re.sub(r"[^0-9]", "", data)
        if len(digitos) not in (TAMANHO_CPF, TAMANHO_CNPJ) or len(set(digitos)) == 1:
            self.fail("invalid")
        valido = cpf_valido(digitos) if len(digitos) == TAMANHO_CPF else cnpj_valido(digitos)
        if not valido:
            self.fail("invalid")
        return digitos
