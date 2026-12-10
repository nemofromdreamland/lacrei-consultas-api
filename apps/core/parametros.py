"""Query string das listas antes do serializer de filtros (ADR 0025).

Regra comum às listas de profissionais e de consultas, para os parâmetros que o serializer de
filtros conhece (os desconhecidos continuam ignorados):

- repetido (`?uf=SP&uf=RJ`) → 400 com o parâmetro em `details`; sem esta checagem, o `QueryDict`
  usaria só o último valor, em silêncio (M-019);
- vazio ou só com espaços (`?uf=`, `?uf=%20`) → ignorado, como se não tivesse sido enviado
  (M-020); `UUIDField`, `DateField` e `ChoiceField` recusariam o texto vazio com 400.
"""

from typing import Any

from django.http import QueryDict
from rest_framework import serializers

MENSAGEM_PARAMETRO_REPETIDO = "Informe este parâmetro uma única vez."


def validar_parametros_da_lista(
    serializer_class: type[serializers.Serializer], query_params: QueryDict
) -> dict[str, Any]:
    """Valida os filtros da query string e devolve os dados validados (400 se inválidos)."""
    conhecidos = serializer_class().fields
    repetidos = {
        chave: [MENSAGEM_PARAMETRO_REPETIDO]
        for chave in conhecidos
        if len(query_params.getlist(chave)) > 1
    }
    if repetidos:
        raise serializers.ValidationError(repetidos)
    preenchidos = {
        chave: query_params[chave]
        for chave in conhecidos
        if chave in query_params and query_params[chave].strip() != ""
    }
    filtros = serializer_class(data=preenchidos)
    filtros.is_valid(raise_exception=True)
    return filtros.validated_data
