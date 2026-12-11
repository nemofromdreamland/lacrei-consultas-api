"""Conta de recebimento e cobrança de consultas (spec 006, data-model.md).

Nenhuma tabela guarda CPF, CNPJ, nome da pessoa pagadora, chave, token, corpo de evento ou dado
de cartão (constituição P3 e P5): da pessoa pagadora, só o `id` do cliente na Asaas. Sem
`Meta.ordering`: a ordem é da lista.
"""

import uuid

from django.db import models
from django.db.models import F, Q


class SituacaoCobranca(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    PAGA = "paga", "Paga"
    VENCIDA = "vencida", "Vencida"
    CANCELADA = "cancelada", "Cancelada"
    ESTORNADA = "estornada", "Estornada"


# Situações que contam como cobrança ativa: no máximo uma por consulta (FR-002).
SITUACOES_ATIVAS = (SituacaoCobranca.PENDENTE, SituacaoCobranca.PAGA)


class FormaPagamento(models.TextChoices):
    PIX = "pix", "PIX"
    BOLETO = "boleto", "Boleto"


class ContaRecebimento(models.Model):
    """Carteira (`walletId`) da Asaas de uma pessoa profissional (FR-033, FR-034)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # PROTECT: profissionais só têm exclusão lógica; um apagamento físico acidental é recusado.
    profissional = models.OneToOneField(
        "profissionais.Profissional", on_delete=models.PROTECT, related_name="conta_recebimento"
    )
    carteira = models.UUIDField()
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "conta de recebimento"
        verbose_name_plural = "contas de recebimento"

    def __str__(self) -> str:
        return str(self.id)


class Cobranca(models.Model):
    """Pedido de pagamento de uma consulta, com a divisão entre a pessoa profissional e a Lacrei."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # PROTECT: consultas só têm cancelamento lógico; a cobrança é registro financeiro.
    consulta = models.ForeignKey(
        "consultas.Consulta", on_delete=models.PROTECT, related_name="cobrancas"
    )
    referencia = models.CharField(max_length=64, unique=True)
    valor = models.DecimalField(max_digits=8, decimal_places=2)
    forma_pagamento = models.CharField(max_length=10, choices=FormaPagamento.choices)
    percentual_profissional = models.PositiveSmallIntegerField()
    valor_profissional = models.DecimalField(max_digits=8, decimal_places=2)
    valor_lacrei = models.DecimalField(max_digits=8, decimal_places=2)
    carteira_profissional = models.UUIDField()
    situacao = models.CharField(
        max_length=10, choices=SituacaoCobranca.choices, default=SituacaoCobranca.PENDENTE
    )
    vencimento = models.DateField()
    # Nunca em log: o link abre a página de pagamento da pessoa pagadora.
    link_pagamento = models.URLField(max_length=500)
    asaas_id = models.CharField(max_length=64, unique=True)
    asaas_cliente_id = models.CharField(max_length=64)
    data_pagamento = models.DateField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "cobrança"
        verbose_name_plural = "cobranças"
        constraints = [
            models.UniqueConstraint(
                fields=["consulta"],
                condition=Q(situacao__in=[s.value for s in SITUACOES_ATIVAS]),
                name="cobranca_uma_ativa_por_consulta",
            ),
            models.CheckConstraint(
                condition=Q(valor_profissional=F("valor") - F("valor_lacrei")),
                name="cobranca_partes_somam_valor",
            ),
            models.CheckConstraint(
                condition=Q(percentual_profissional__gte=1) & Q(percentual_profissional__lte=99),
                name="cobranca_percentual_entre_1_e_99",
            ),
            models.CheckConstraint(
                condition=Q(valor__gt=0) & Q(valor_profissional__gte=0) & Q(valor_lacrei__gte=0),
                name="cobranca_valor_positivo",
            ),
        ]
        indexes = [
            models.Index(fields=["situacao", "criado_em"], name="cobranca_situacao_criado_idx"),
        ]

    def __str__(self) -> str:
        # Só o identificador: valor, link e consulta não vão para logs.
        return str(self.id)
