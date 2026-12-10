"""Peças do schema OpenAPI (spec 005, research.md R10, contracts/openapi.md).

Os serializers daqui só documentam: nunca validam entrada nem montam resposta. As mensagens dos
exemplos vêm de `apps/core/exceptions.py` (`mensagem_para`), nunca redigitadas.
"""

from typing import Any

from django.conf import settings
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import ComponentRegistry
from drf_spectacular.utils import OpenApiExample, OpenApiResponse
from rest_framework import serializers
from rest_framework.permissions import AllowAny

from apps.core.exceptions import MENSAGENS, mensagem_para

# Identificador fictício nos exemplos; o real vem no cabeçalho X-Request-ID de cada resposta.
REQUEST_ID_DE_EXEMPLO = "00000000-0000-4000-8000-000000000000"
METODOS_COM_CORPO = ("POST", "PUT", "PATCH")


class ErroSerializer(serializers.Serializer):
    """Conteúdo de `error` no envelope (ADR 0004)."""

    code = serializers.ChoiceField(
        choices=sorted(MENSAGENS), help_text="Código estável do erro, para tratar no cliente."
    )
    message = serializers.CharField(help_text="Mensagem em português para a pessoa usuária.")
    details = serializers.DictField(
        allow_null=True,
        help_text="Detalhes por campo (listas de mensagens) ou motivo do conflito; null se não há.",
    )
    request_id = serializers.CharField(
        help_text="Mesmo valor do cabeçalho X-Request-ID; liga a resposta ao log."
    )


class ErroEnvelopeSerializer(serializers.Serializer):
    """Envelope de toda resposta de erro (P4), componente `ErroEnvelope`."""

    error = ErroSerializer()


class SaudeSerializer(serializers.Serializer):
    """Corpo do health, igual no 200 e no 503 (exceção da P4), componente `Saude`."""

    status = serializers.ChoiceField(choices=["ok", "unavailable"])
    database = serializers.ChoiceField(choices=["ok", "unavailable"])
    environment = serializers.ChoiceField(choices=list(settings.APP_ENV_CHOICES))
    version = serializers.CharField(help_text="Commit publicado; `dev` fora da CI e do Render.")


class TokenObtidoSerializer(serializers.Serializer):
    """Resposta 200 de `POST /api/v1/auth/token/`."""

    access = serializers.CharField(help_text="Token de acesso, enviado como Bearer.")
    refresh = serializers.CharField(help_text="Token de renovação.")


class TokenRenovadoSerializer(serializers.Serializer):
    """Resposta 200 de `POST /api/v1/auth/token/refresh/`."""

    access = serializers.CharField(help_text="Novo token de acesso.")


def exemplo_de_erro(
    nome: str, code: str, details: dict[str, Any] | None, status: int
) -> OpenApiExample:
    """Exemplo de envelope com a mensagem da tabela de `apps/core/exceptions.py`."""
    return OpenApiExample(
        nome,
        value={
            "error": {
                "code": code,
                "message": mensagem_para(code, status),
                "details": details,
                "request_id": REQUEST_ID_DE_EXEMPLO,
            }
        },
        response_only=True,
        status_codes=[str(status)],
    )


def resposta_de_erro(
    descricao: str, exemplos: list[OpenApiExample] | None = None
) -> OpenApiResponse:
    """Resposta de erro com o componente `ErroEnvelope` e exemplos opcionais."""
    return OpenApiResponse(
        response=ErroEnvelopeSerializer, description=descricao, examples=exemplos or []
    )


class AutoSchemaLacrei(AutoSchema):
    """Acrescenta a cada operação as respostas de erro que ela pode dar, no envelope (FR-022).

    Só preenche o que a view não declarou com `@extend_schema` (as declaradas ficam). As regras
    saem da própria view: 401 com autenticação e permissão que não é `AllowAny`; 429 com classe
    de limite; 400 com corpo ou em lista com filtros; 404 com `{id}` no caminho ou em lista
    paginada; 415 com corpo; 500 sempre. O 405 fica na descrição geral do schema.
    """

    def get_operation(
        self,
        path: str,
        path_regex: str,
        path_prefix: str,
        method: str,
        registry: ComponentRegistry,
    ) -> dict[str, Any] | None:
        operation = super().get_operation(path, path_regex, path_prefix, method, registry)
        if operation is None:
            return None
        respostas = operation["responses"]
        for status, descricao in self._erros_da_operacao():
            respostas.setdefault(str(status), self._resposta_no_envelope(descricao))
        return operation

    def _erros_da_operacao(self) -> list[tuple[int, str]]:
        tem_corpo = self.method in METODOS_COM_CORPO
        lista = self.method == "GET" and self._is_list_view()
        erros: list[tuple[int, str]] = []
        if tem_corpo or (lista and getattr(self.view, "filter_backends", None)):
            erros.append(
                (400, "Dados ou parâmetros inválidos (`validation_error`, `parse_error`).")
            )
        if self._exige_token():
            erros.append(
                (
                    401,
                    "Sem token, token inválido ou expirado (`not_authenticated`, "
                    "`token_not_valid`, `authentication_failed`).",
                )
            )
        if "{" in self.path or (lista and self._get_paginator() is not None):
            erros.append((404, "Registro ou página inexistente (`not_found`)."))
        if tem_corpo:
            erros.append((415, "Corpo em formato diferente de JSON (`unsupported_media_type`)."))
        if self.view.get_throttles():
            erros.append((429, "Limite de requisições excedido (`throttled`); ver Retry-After."))
        erros.append((500, "Erro interno (`internal_error`), sem detalhe técnico."))
        return erros

    def _exige_token(self) -> bool:
        if not self.view.get_authenticators():
            return False
        return any(not isinstance(p, AllowAny) for p in self.view.get_permissions())

    def _resposta_no_envelope(self, descricao: str) -> dict[str, Any]:
        componente = self.resolve_serializer(ErroEnvelopeSerializer, "response")
        return {
            "description": descricao,
            "content": {"application/json": {"schema": componente.ref}},
        }
