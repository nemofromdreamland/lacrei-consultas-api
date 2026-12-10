"""Obter e renovar tokens JWT (ADR 0010, contrato autenticacao.md).

Ajustes sobre o simplejwt: o nome de usuário passa pela regra de texto, a senha só tem tamanho
máximo (exceção da P3 desde a constituição 1.2.0) e a renovação de token de conta apagada vira
401 em vez de 500. As views herdam authentication_classes = () e permission_classes = () do
simplejwt: são as únicas rotas públicas além do health. O pedido de token tem limite próprio por
IP (escopo auth_token, ADR 0013); a renovação fica com o limite anônimo global.
"""

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.serializers import (
    PasswordField,
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.fields import SanitizedCharField

TAMANHO_MAXIMO_DO_USUARIO = 150
TAMANHO_MAXIMO_DA_SENHA = 128


class ObterTokenSerializer(TokenObtainPairSerializer):
    """Nome de usuário com a regra de texto; senha só com tamanho máximo e sem alteração."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields[self.username_field] = SanitizedCharField(
            max_length=TAMANHO_MAXIMO_DO_USUARIO, write_only=True
        )
        self.fields["password"] = PasswordField(
            max_length=TAMANHO_MAXIMO_DA_SENHA, trim_whitespace=False
        )


class RenovarTokenSerializer(TokenRefreshSerializer):
    """Conta apagada depois da emissão responde 401, como a inativa (o simplejwt daria 500)."""

    def validate(self, attrs: dict[str, Any]) -> dict[str, str]:
        try:
            return super().validate(attrs)
        except ObjectDoesNotExist:
            raise AuthenticationFailed() from None


class ObterTokenView(TokenObtainPairView):
    """POST /api/v1/auth/token/: troca usuário e senha por um par de tokens.

    Só o limite auth_token, por IP, no lugar dos globais. Ele é checado antes da senha, então
    tentativas com credenciais erradas também contam (força bruta).
    """

    serializer_class = ObterTokenSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_token"


class RenovarTokenView(TokenRefreshView):
    """POST /api/v1/auth/token/refresh/: troca o token de renovação por um novo de acesso."""

    serializer_class = RenovarTokenSerializer
