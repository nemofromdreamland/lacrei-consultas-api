"""Obter e renovar tokens JWT (ADR 0010, contrato autenticacao.md).

Ajustes sobre o simplejwt: o nome de usuário passa pela regra de texto, a senha só tem tamanho
máximo (exceção da P3 desde a constituição 1.2.0) e a renovação de token de conta apagada vira
401 em vez de 500. As views herdam authentication_classes = () e permission_classes = () do
simplejwt: são as únicas rotas públicas além do health. O pedido de token tem limite próprio por
IP (escopo auth_token, ADR 0013); a renovação fica com o limite anônimo global.
"""

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.serializers import (
    PasswordField,
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.fields import SanitizedCharField
from apps.core.schema import (
    TokenObtidoSerializer,
    TokenRenovadoSerializer,
    exemplo_de_erro,
    resposta_de_erro,
)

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


LIMITE_EXCEDIDO = resposta_de_erro(
    "Limite de requisições excedido (`throttled`); ver o cabeçalho Retry-After.",
    [exemplo_de_erro("Limite excedido", "throttled", None, 429)],
)


# O suporte do drf-spectacular ao simplejwt só reconhece as classes do próprio simplejwt, não as
# herdadas daqui; por isso o pedido e a resposta 200 são declarados.
@extend_schema_view(
    post=extend_schema(
        summary="Obter token",
        description=(
            "Troca usuário e senha por um token de acesso (15 min) e um de renovação (1 dia). "
            "Limite de 5 pedidos por minuto por IP, contando também as senhas erradas."
        ),
        auth=[],
        request=ObterTokenSerializer,
        responses={
            200: TokenObtidoSerializer,
            401: resposta_de_erro(
                "Usuário inexistente, senha errada ou conta inativa, com a mesma mensagem "
                "nos três casos (`authentication_failed`).",
                [exemplo_de_erro("Credenciais recusadas", "authentication_failed", None, 401)],
            ),
            429: LIMITE_EXCEDIDO,
        },
    )
)
class ObterTokenView(TokenObtainPairView):
    """POST /api/v1/auth/token/: troca usuário e senha por um par de tokens.

    Só o limite auth_token, por IP, no lugar dos globais. Ele é checado antes da senha, então
    tentativas com credenciais erradas também contam (força bruta).
    """

    serializer_class = ObterTokenSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_token"


@extend_schema_view(
    post=extend_schema(
        summary="Renovar token de acesso",
        description="Troca o token de renovação por um novo token de acesso.",
        auth=[],
        request=RenovarTokenSerializer,
        responses={
            200: TokenRenovadoSerializer,
            401: resposta_de_erro(
                "Token de renovação expirado, adulterado ou de acesso (`token_not_valid`); "
                "conta inativa ou apagada depois da emissão (`authentication_failed`).",
                [
                    exemplo_de_erro("Token inválido", "token_not_valid", None, 401),
                    exemplo_de_erro("Conta inativa", "authentication_failed", None, 401),
                ],
            ),
            429: LIMITE_EXCEDIDO,
        },
    )
)
class RenovarTokenView(TokenRefreshView):
    """POST /api/v1/auth/token/refresh/: troca o token de renovação por um novo de acesso."""

    serializer_class = RenovarTokenSerializer
