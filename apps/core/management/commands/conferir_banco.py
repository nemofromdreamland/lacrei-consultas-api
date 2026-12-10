"""Confere, antes do tráfego, que o banco tem a collation da lista de profissionais por nome.

Roda no job de deploy da CI, depois do `migrate` e do `createcachetable` e antes do gancho do
Render (spec 005: FR-005, M-010, research.md R3 e R4). Só pelo ORM, sem SQL próprio (P3).
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import ProgrammingError, transaction
from django.db.models import F
from django.db.models.functions import Collate

from apps.profissionais.models import Profissional

# A mesma collation da ordem por nome social em apps/profissionais/filtros.py (ADR 0019).
COLLATION_DOS_NOMES = "pt-BR-x-icu"
# Código do PostgreSQL para objeto inexistente (undefined_object), o da collation ausente.
SQLSTATE_OBJETO_INEXISTENTE = "42704"


class Command(BaseCommand):
    help = "Confere que a collation pt-BR-x-icu existe no banco; sai com código 1 se não existir."

    def handle(self, *args, **options) -> None:
        try:
            # Collation inexistente faz o PostgreSQL recusar a consulta mesmo com a tabela vazia
            # e invalida a transação em curso: o atomic() isola a falha num ponto de salvamento.
            with transaction.atomic():
                list(
                    Profissional.objects.order_by(
                        Collate(F("nome_social"), COLLATION_DOS_NOMES)
                    ).values_list("pk", flat=True)[:1]
                )
        except ProgrammingError as erro:
            # Collation inexistente chega como ProgrammingError com SQLSTATE 42704 (objeto
            # inexistente). Falha de conexão ou de senha (OperationalError) não é capturada, e
            # outro ProgrammingError (permissão negada, tabela ausente) sobe como veio: nenhum dos
            # dois pode ser lido como collation ausente (E-023, E-024). Só a mensagem da collation
            # esconde a do banco (from None); os outros erros sobem com a própria mensagem.
            if getattr(erro.__cause__, "sqlstate", None) != SQLSTATE_OBJETO_INEXISTENTE:
                raise
            raise CommandError(
                f"A collation {COLLATION_DOS_NOMES} não existe no banco. A lista de "
                "profissionais ordenada por nome falharia. Veja research.md R4 da spec 005."
            ) from None
        self.stdout.write(f"Banco conferido: collation {COLLATION_DOS_NOMES} disponível.")
