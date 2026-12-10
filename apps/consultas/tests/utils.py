"""Ajudas compartilhadas pelos testes da app consultas."""

from datetime import datetime, timedelta

from django.utils import timezone

from apps.consultas.models import Consulta
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import criar_no_banco

URL_LISTA = "/api/v1/consultas/"


def url_detalhe(identificador) -> str:
    return f"{URL_LISTA}{identificador}/"


def amanha_as(hora: int, minuto: int = 0, dias: int = 1) -> datetime:
    """`dias` à frente de hoje, na hora indicada do horário local (Brasília), com fuso."""
    data = timezone.localdate() + timedelta(days=dias)
    return timezone.make_aware(datetime(data.year, data.month, data.day, hora, minuto))


def consulta_no_banco(
    profissional: Profissional | None = None,
    inicio: datetime | None = None,
    duracao_minutos: int = 50,
    situacao: str = "agendada",
    nome_social_pessoa_atendida: str = "Bruno Lima",
) -> Consulta:
    """Consulta gravada direto pelo ORM, com `fim` calculado.

    Serve para criar consultas que a API recusaria (no passado, em andamento, já canceladas).
    """
    if profissional is None:
        profissional = criar_no_banco()
    if inicio is None:
        inicio = (timezone.now() + timedelta(days=1)).replace(second=0, microsecond=0)
    return Consulta.objects.create(
        profissional=profissional,
        inicio=inicio,
        duracao_minutos=duracao_minutos,
        fim=inicio + timedelta(minutes=duracao_minutos),
        situacao=situacao,
        nome_social_pessoa_atendida=nome_social_pessoa_atendida,
    )


def dados_validos(profissional: Profissional, /, **sobrescritos) -> dict:
    """Corpo válido como o exemplo do contrato: amanhã às 10:00 (Brasília), 50 minutos."""
    dados = {
        "profissional": str(profissional.pk),
        "inicio": amanha_as(10).isoformat(),
        "duracao_minutos": 50,
        "nome_social_pessoa_atendida": "Bruno Lima",
    }
    dados.update(sobrescritos)
    return dados
