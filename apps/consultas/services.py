"""Regras de negócio das consultas (FR-006 a FR-010, FR-015, FR-019; research.md R2, R3, R7).

Funções testáveis sem HTTP, com `agora` injetável (padrão `timezone.now()`). Nenhum log aqui: o
registro de acesso da spec 002 já cobre cada operação, e um log de domínio exigiria dado da
consulta (R11).

Travas (R2, ADR 0021): agendar e excluir pessoa profissional travam só a linha da pessoa
profissional; remarcar trava a consulta e depois só a pessoa profissional de destino; cancelar
trava só a consulta. Nenhum caminho trava duas pessoas profissionais nem uma pessoa profissional
antes de uma consulta, então não há impasse.
"""

import uuid
from datetime import datetime, timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.consultas.models import DURACAO_PADRAO, Consulta, SituacaoConsulta
from apps.core.exceptions import ConflictError
from apps.profissionais.models import Profissional

MENSAGEM_PROFISSIONAL_INVALIDO = "Pessoa profissional não encontrada ou inativa."
MENSAGEM_INICIO_NO_PASSADO = "O início da consulta precisa estar no futuro."
MENSAGEM_INICIO_MUITO_DISTANTE = "O início da consulta pode ser no máximo 365 dias à frente."
MENSAGEM_HORARIO_OCUPADO = "Esta pessoa profissional já tem consulta agendada neste horário."
MENSAGEM_CONSULTA_INICIADA = "Esta consulta já começou e não pode ser alterada nem cancelada."
MENSAGEM_CONSULTA_CANCELADA = "Esta consulta está cancelada e não pode ser alterada nem cancelada."
# Consulta em andamento também impede a exclusão e não pode ser cancelada (E-020).
MENSAGEM_EXCLUSAO_COM_CONSULTA = (
    "Há consulta agendada com esta pessoa profissional que ainda não terminou. "
    "Cancele ou remarque as futuras e aguarde o término das que estão em andamento "
    "antes de excluir o cadastro."
)

ANTECEDENCIA_MINIMA = timedelta(minutes=1)
HORIZONTE_MAXIMO = timedelta(days=365)


def validar_inicio(inicio: datetime, agora: datetime | None = None) -> None:
    """Início de `agora + 1 min` a `agora + 365 dias` (FR-006); fora → ValidationError (400)."""
    agora = agora or timezone.now()
    if inicio < agora + ANTECEDENCIA_MINIMA:
        raise ValidationError({"inicio": [MENSAGEM_INICIO_NO_PASSADO]})
    if inicio > agora + HORIZONTE_MAXIMO:
        raise ValidationError({"inicio": [MENSAGEM_INICIO_MUITO_DISTANTE]})


def _travar_profissional(profissional_id: uuid.UUID) -> Profissional | None:
    """Trava a linha da pessoa profissional ativa; inexistente ou inativa → `None`.

    No *read committed*, depois de esperar a trava, o PostgreSQL reavalia `ativo=True` na versão
    nova da linha: um cadastro excluído enquanto este pedido esperava vira `None`.
    """
    return Profissional.objects.select_for_update().filter(pk=profissional_id, ativo=True).first()


def _exigir_profissional(profissional: Profissional | None) -> Profissional:
    """Pessoa profissional inexistente, fora do formato ou inativa → 400 (FR-007)."""
    if profissional is None:
        raise ValidationError({"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]})
    return profissional


def _calcular_fim(inicio: datetime, duracao_minutos: int) -> datetime:
    return inicio + timedelta(minutes=duracao_minutos)


def _verificar_horario_livre(
    profissional_id: uuid.UUID,
    inicio: datetime,
    fim: datetime,
    ignorar_id: uuid.UUID | None = None,
) -> None:
    """Intervalos `[inicio, fim)` de consultas agendadas não se cruzam (FR-008) → 409.

    Encostadas não se cruzam; canceladas não contam; `ignorar_id` tira a própria consulta. O
    `details` não traz nada da outra consulta (FR-017).
    """
    sobrepostas = Consulta.objects.filter(
        profissional_id=profissional_id,
        situacao=SituacaoConsulta.AGENDADA,
        inicio__lt=fim,
        fim__gt=inicio,
    )
    if ignorar_id is not None:
        sobrepostas = sobrepostas.exclude(pk=ignorar_id)
    if sobrepostas.exists():
        raise ConflictError({"inicio": [MENSAGEM_HORARIO_OCUPADO]})


def agendar_consulta(dados: dict[str, Any], agora: datetime | None = None) -> Consulta:
    """Cria uma consulta agendada (FR-006 a FR-008).

    Ordem dos erros (contracts/erros.md): pessoa profissional (400), janela (400), horário (409).
    A trava na pessoa profissional serializa agendamentos da mesma pessoa e a exclusão do
    cadastro (R2). O relógio é lido depois da trava: a espera por ela não conta a favor (E-018).
    """
    with transaction.atomic():
        profissional = _exigir_profissional(_travar_profissional(dados["profissional_id"]))
        agora = agora or timezone.now()
        inicio = dados["inicio"]
        validar_inicio(inicio, agora)
        # Um PUT ou POST sem duração não traz o padrão do modelo em validated_data.
        duracao = dados.get("duracao_minutos", DURACAO_PADRAO)
        fim = _calcular_fim(inicio, duracao)
        _verificar_horario_livre(profissional.pk, inicio, fim)
        return Consulta.objects.create(
            profissional=profissional,
            inicio=inicio,
            duracao_minutos=duracao,
            fim=fim,
            nome_social_pessoa_atendida=dados["nome_social_pessoa_atendida"],
        )


def _verificar_alteravel(consulta: Consulta, agora: datetime) -> None:
    """Só consulta agendada que ainda não começou pode mudar (FR-009); senão 409 com o motivo."""
    if consulta.situacao == SituacaoConsulta.CANCELADA:
        raise ConflictError({"non_field_errors": [MENSAGEM_CONSULTA_CANCELADA]})
    if consulta.inicio <= agora:
        raise ConflictError({"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]})


def _travar_consulta(consulta_id: uuid.UUID) -> Consulta:
    """Relê a consulta com trava; inexistente → NotFound (404).

    Sem `select_related`: no PostgreSQL, `FOR UPDATE` sem `OF` travaria também a linha da pessoa
    profissional e quebraria a ordem das travas (R2).
    """
    consulta = Consulta.objects.select_for_update().filter(pk=consulta_id).first()
    if consulta is None:
        raise NotFound()
    return consulta


def remarcar_consulta(
    consulta_id: uuid.UUID, dados: dict[str, Any], agora: datetime | None = None
) -> Consulta:
    """Aplica `dados` (completos ou parciais) a uma consulta alterável (FR-006, FR-008, FR-009).

    Ordem: 404, 409 de estado, 400 da pessoa profissional, 400 da janela (só se o início ou a
    pessoa profissional mudam: corrigir o nome de uma consulta a 30 s do início não pode falhar
    pela janela, nem por `PUT`, que sempre reenvia o início; ADR 0024), 409 de horário, sem
    contar a própria consulta. Só as colunas enviadas (e `fim`) são gravadas.

    As duas travas vêm antes do relógio: uma consulta que começa enquanto o pedido espera por
    qualquer uma delas já conta como iniciada (E-018).
    """
    with transaction.atomic():
        consulta = _travar_consulta(consulta_id)
        destino = _travar_profissional(dados.get("profissional_id", consulta.profissional_id))
        agora = agora or timezone.now()
        _verificar_alteravel(consulta, agora)
        profissional = _exigir_profissional(destino)
        inicio = dados.get("inicio", consulta.inicio)
        # Início novo ou pessoa profissional nova é horário novo na agenda de alguém (E-019).
        if inicio != consulta.inicio or profissional.pk != consulta.profissional_id:
            validar_inicio(inicio, agora)
        # PUT sem duração mantém a atual (o padrão do modelo só vale no agendamento).
        duracao = dados.get("duracao_minutos", consulta.duracao_minutos)
        fim = _calcular_fim(inicio, duracao)
        _verificar_horario_livre(profissional.pk, inicio, fim, ignorar_id=consulta.pk)

        for campo, valor in dados.items():
            setattr(consulta, campo, valor)
        consulta.fim = fim
        campos = ["profissional" if campo == "profissional_id" else campo for campo in dados]
        consulta.save(update_fields=[*campos, "fim", "atualizado_em"])
    return consulta


def cancelar_consulta(consulta_id: uuid.UUID, agora: datetime | None = None) -> None:
    """Cancelamento lógico (FR-009, FR-010): a consulta fica `cancelada` e continua visível.

    Trava só a linha da consulta. Já iniciada ou já cancelada → 409; inexistente → 404. O
    relógio é lido depois da trava (E-018).
    """
    with transaction.atomic():
        consulta = _travar_consulta(consulta_id)
        agora = agora or timezone.now()
        _verificar_alteravel(consulta, agora)
        consulta.situacao = SituacaoConsulta.CANCELADA
        consulta.save(update_fields=["situacao", "atualizado_em"])


def tem_consulta_que_impede_exclusao(
    profissional_id: uuid.UUID, agora: datetime | None = None
) -> bool:
    """Existe consulta agendada da pessoa profissional que ainda não terminou? (FR-015)."""
    agora = agora or timezone.now()
    return Consulta.objects.filter(
        profissional_id=profissional_id,
        situacao=SituacaoConsulta.AGENDADA,
        fim__gt=agora,
    ).exists()
