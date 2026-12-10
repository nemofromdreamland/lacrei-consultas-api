"""Regras de negócio do cadastro de profissionais (FR-008, FR-012, FR-013, FR-016).

Funções testáveis sem HTTP. Nenhum log aqui: o registro de acesso da spec 002 já cobre cada
operação, e um log de domínio exigiria dado do cadastro (R11).
"""

import uuid
from typing import Any

from django.db import IntegrityError, transaction
from django.db.models import F, Value
from django.db.models.functions import Lower, Replace
from rest_framework.exceptions import NotFound

from apps.consultas.services import (
    MENSAGEM_EXCLUSAO_COM_CONSULTA,
    tem_consulta_que_impede_exclusao,
)
from apps.core.exceptions import ConflictError
from apps.profissionais.models import RESTRICAO_EMAIL, RESTRICAO_REGISTRO, Profissional

MENSAGEM_REGISTRO_EM_USO = "Já existe um cadastro ativo com este registro profissional."
MENSAGEM_EMAIL_EM_USO = "Já existe um cadastro ativo com este e-mail."

_CAMPO_DA_RESTRICAO = {
    RESTRICAO_REGISTRO: ("registro_profissional", MENSAGEM_REGISTRO_EM_USO),
    RESTRICAO_EMAIL: ("email", MENSAGEM_EMAIL_EM_USO),
}


def _registro_normalizado(expressao: F | Value) -> Lower:
    """Mesma expressão da restrição no banco: sem espaços comuns e em minúsculas."""
    return Lower(Replace(expressao, Value(" "), Value("")))


def conflitos_de_unicidade(
    registro: str, email: str, ignorar_id: uuid.UUID | None = None
) -> dict[str, list[str]]:
    """Campos em conflito com outro cadastro ativo, comparados no banco como as restrições.

    A normalização é feita pelo PostgreSQL (e não com `str.lower`), para nunca divergir do
    índice único. Devolve `{}` quando não há conflito.
    """
    ativos = Profissional.objects.filter(ativo=True)
    if ignorar_id is not None:
        ativos = ativos.exclude(pk=ignorar_id)

    conflitos: dict[str, list[str]] = {}
    registro_em_uso = (
        ativos.annotate(
            _registro=_registro_normalizado(F("registro_profissional")),
            _registro_enviado=_registro_normalizado(Value(registro)),
        )
        .filter(_registro=F("_registro_enviado"))
        .exists()
    )
    if registro_em_uso:
        conflitos["registro_profissional"] = [MENSAGEM_REGISTRO_EM_USO]

    email_em_uso = (
        ativos.annotate(_email=Lower(F("email")), _email_enviado=Lower(Value(email)))
        .filter(_email=F("_email_enviado"))
        .exists()
    )
    if email_em_uso:
        conflitos["email"] = [MENSAGEM_EMAIL_EM_USO]
    return conflitos


def _conflito_da_restricao(exc: IntegrityError) -> ConflictError | None:
    """Converte a violação de uma das restrições únicas em ConflictError; senão, None."""
    diag = getattr(exc.__cause__, "diag", None)
    nome = getattr(diag, "constraint_name", None)
    if nome not in _CAMPO_DA_RESTRICAO:
        return None
    campo, mensagem = _CAMPO_DA_RESTRICAO[nome]
    return ConflictError({campo: [mensagem]})


def criar_profissional(dados: dict[str, Any]) -> Profissional:
    """Cria um cadastro ativo; registro ou e-mail de outro cadastro ativo → ConflictError (409).

    Dois pedidos simultâneos podem passar juntos pela verificação prévia; o banco recusa o
    segundo e a violação vira o mesmo 409.
    """
    conflitos = conflitos_de_unicidade(dados["registro_profissional"], dados["email"])
    if conflitos:
        raise ConflictError(conflitos)
    try:
        with transaction.atomic():
            return Profissional.objects.create(**dados)
    except IntegrityError as exc:
        conflito = _conflito_da_restricao(exc)
        if conflito is None:
            raise
        raise conflito from None


def atualizar_profissional(profissional: Profissional, dados: dict[str, Any]) -> Profissional:
    """Aplica `dados` (completos ou parciais), com a mesma regra de unicidade da criação.

    Manter o próprio registro ou e-mail não é conflito.

    A linha é relida com trava (`select_for_update`) e só se ainda estiver ativa: uma exclusão
    feita entre a leitura da view e esta gravação vira NotFound, em vez de o `save` regravar
    `ativo=True`. Só as colunas enviadas são gravadas, para dois pedidos simultâneos em campos
    diferentes não desfazerem um ao outro.
    """
    try:
        with transaction.atomic():
            atual = (
                Profissional.objects.select_for_update()
                .filter(pk=profissional.pk, ativo=True)
                .first()
            )
            if atual is None:
                raise NotFound()
            registro = dados.get("registro_profissional", atual.registro_profissional)
            email = dados.get("email", atual.email)
            conflitos = conflitos_de_unicidade(registro, email, ignorar_id=atual.pk)
            if conflitos:
                raise ConflictError(conflitos)
            for campo, valor in dados.items():
                setattr(atual, campo, valor)
            atual.save(update_fields=[*dados, "atualizado_em"])
    except IntegrityError as exc:
        conflito = _conflito_da_restricao(exc)
        if conflito is None:
            raise
        raise conflito from None
    return atual


def excluir_profissional(profissional_id: uuid.UUID) -> None:
    """Exclusão lógica: marca o cadastro como inativo; inexistente ou já inativo → NotFound.

    Ponto único da regra de exclusão. Recusada com ConflictError (409) enquanto houver consulta
    agendada do cadastro que ainda não terminou (FR-015 da spec 004, FR-013 da 003, ADR 0018).
    A linha é travada (`select_for_update`) antes de olhar as consultas: um agendamento
    simultâneo espera a trava e, se a exclusão vencer, relê o cadastro já inativo e recebe 400
    (FR-016 da 004, ADR 0021).
    """
    with transaction.atomic():
        profissional = (
            Profissional.objects.select_for_update().filter(pk=profissional_id, ativo=True).first()
        )
        if profissional is None:
            raise NotFound()
        if tem_consulta_que_impede_exclusao(profissional.pk):
            raise ConflictError({"non_field_errors": [MENSAGEM_EXCLUSAO_COM_CONSULTA]})
        profissional.ativo = False
        profissional.save(update_fields=["ativo", "atualizado_em"])
