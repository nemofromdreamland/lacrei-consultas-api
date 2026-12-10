"""Cadastro de profissionais de saúde (spec 003, data-model.md, ADRs 0016 a 0018).

O nome social é o campo principal de identificação; não existe campo de nome civil
(constituição P5). Sem `Meta.ordering`: a ordem é da lista, com collation ICU (ADR 0019).
"""

import uuid

from django.db import models
from django.db.models import Q, Value
from django.db.models.functions import Lower, Replace

RESTRICAO_REGISTRO = "profissional_registro_unico_ativo"
RESTRICAO_EMAIL = "profissional_email_unico_ativo"


class Profissao(models.TextChoices):
    MEDICINA = "medicina", "Medicina"
    PSICOLOGIA = "psicologia", "Psicologia"
    ENFERMAGEM = "enfermagem", "Enfermagem"
    NUTRICAO = "nutricao", "Nutrição"
    FISIOTERAPIA = "fisioterapia", "Fisioterapia"
    ODONTOLOGIA = "odontologia", "Odontologia"
    FONOAUDIOLOGIA = "fonoaudiologia", "Fonoaudiologia"
    TERAPIA_OCUPACIONAL = "terapia_ocupacional", "Terapia ocupacional"
    SERVICO_SOCIAL = "servico_social", "Serviço social"
    OUTRA = "outra", "Outra"


class UF(models.TextChoices):
    AC = "AC", "AC"
    AL = "AL", "AL"
    AP = "AP", "AP"
    AM = "AM", "AM"
    BA = "BA", "BA"
    CE = "CE", "CE"
    DF = "DF", "DF"
    ES = "ES", "ES"
    GO = "GO", "GO"
    MA = "MA", "MA"
    MT = "MT", "MT"
    MS = "MS", "MS"
    MG = "MG", "MG"
    PA = "PA", "PA"
    PB = "PB", "PB"
    PR = "PR", "PR"
    PE = "PE", "PE"
    PI = "PI", "PI"
    RJ = "RJ", "RJ"
    RN = "RN", "RN"
    RS = "RS", "RS"
    RO = "RO", "RO"
    RR = "RR", "RR"
    SC = "SC", "SC"
    SP = "SP", "SP"
    SE = "SE", "SE"
    TO = "TO", "TO"


class Profissional(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome_social = models.CharField(max_length=120)
    pronomes = models.CharField(max_length=30, blank=True, default="")
    profissao = models.CharField(max_length=30, choices=Profissao.choices)
    registro_profissional = models.CharField(max_length=30)
    logradouro = models.CharField(max_length=200)
    numero = models.CharField(max_length=20)
    complemento = models.CharField(max_length=100, blank=True, default="")
    bairro = models.CharField(max_length=100)
    cidade = models.CharField(max_length=100)
    uf = models.CharField(max_length=2, choices=UF.choices)
    cep = models.CharField(max_length=8)
    email = models.CharField(max_length=254)
    telefone = models.CharField(max_length=11, blank=True, default="")
    # Interno: só a exclusão lógica muda para False; nunca exposto na API (FR-012, ADR 0018).
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "profissional"
        verbose_name_plural = "profissionais"
        constraints = [
            # Registro sem diferença de caixa e de espaços comuns (U+0020), só entre ativos.
            models.UniqueConstraint(
                Lower(Replace("registro_profissional", Value(" "), Value(""))),
                condition=Q(ativo=True),
                name=RESTRICAO_REGISTRO,
            ),
            # E-mail sem diferença de caixa, só entre ativos (FR-008, ADR 0017).
            models.UniqueConstraint(
                Lower("email"),
                condition=Q(ativo=True),
                name=RESTRICAO_EMAIL,
            ),
        ]

    def __str__(self) -> str:
        return self.nome_social
