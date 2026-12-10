"""Consultas agendadas com uma pessoa profissional (spec 004, data-model.md, ADR 0020).

Da pessoa atendida, só o nome social (constituição P5): sem nome civil, documento, contato ou
texto livre sobre o atendimento. `fim` é gravado pelo serviço, que o recalcula sempre que
`inicio` ou `duracao_minutos` mudam (coluna gerada não é aceita pelo PostgreSQL para
`timestamptz + interval`). Sem `Meta.ordering`: a ordem é da lista.
"""

import uuid

from django.db import models
from django.db.models import F, Q

DURACAO_PADRAO = 50
DURACAO_MINIMA = 15
DURACAO_MAXIMA = 240


class SituacaoConsulta(models.TextChoices):
    AGENDADA = "agendada", "Agendada"
    CANCELADA = "cancelada", "Cancelada"


class Consulta(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # PROTECT: profissionais só têm exclusão lógica (ADR 0018); um apagamento físico acidental
    # é recusado em vez de levar as consultas junto.
    profissional = models.ForeignKey(
        "profissionais.Profissional", on_delete=models.PROTECT, related_name="consultas"
    )
    inicio = models.DateTimeField()
    duracao_minutos = models.PositiveSmallIntegerField(default=DURACAO_PADRAO)
    fim = models.DateTimeField()
    nome_social_pessoa_atendida = models.CharField(max_length=120)
    situacao = models.CharField(
        max_length=10, choices=SituacaoConsulta.choices, default=SituacaoConsulta.AGENDADA
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "consulta"
        verbose_name_plural = "consultas"
        constraints = [
            models.CheckConstraint(
                condition=Q(duracao_minutos__gte=DURACAO_MINIMA)
                & Q(duracao_minutos__lte=DURACAO_MAXIMA),
                name="consulta_duracao_entre_15_e_240",
            ),
            models.CheckConstraint(
                condition=Q(fim__gt=F("inicio")), name="consulta_fim_depois_do_inicio"
            ),
        ]
        indexes = [
            models.Index(fields=["profissional", "inicio"], name="consulta_prof_inicio_idx"),
            models.Index(fields=["inicio"], name="consulta_inicio_idx"),
        ]

    def __str__(self) -> str:
        # Só o identificador: o nome da pessoa atendida é dado de saúde e não pode ir para logs.
        return str(self.id)
