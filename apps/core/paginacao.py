"""Paginação por número de página reutilizada pelas listas da API (spec 003, FR-009, ADR 0019)."""

from rest_framework.pagination import PageNumberPagination


class PaginacaoPadrao(PageNumberPagination):
    """20 itens por página; `page_size` escolhido pela pessoa cliente até 100.

    Comportamento do DRF 3.18 (R5 da spec 003): `page_size` que não é inteiro positivo cai no
    padrão, acima de 100 vira 100, e página inexistente ou fora do formato levanta `NotFound`,
    que o handler de exceções põe no envelope como `not_found` (404).
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
