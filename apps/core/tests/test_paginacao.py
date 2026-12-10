"""Paginação padrão sem banco: tamanhos, teto e página inválida (FR-009 da spec 003)."""

from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory, APITestCase

from apps.core.paginacao import PaginacaoPadrao

fabrica = APIRequestFactory()


def paginar(itens: list[int], **parametros: str) -> list[int]:
    request = Request(fabrica.get("/lista/", parametros))
    return PaginacaoPadrao().paginate_queryset(itens, request)


class PaginacaoPadraoTests(APITestCase):
    def test_pagina_padrao_tem_20_itens(self):
        self.assertEqual(paginar(list(range(45))), list(range(20)))

    def test_page_size_escolhido_e_respeitado(self):
        self.assertEqual(paginar(list(range(45)), page_size="7", page="2"), list(range(7, 14)))

    def test_page_size_acima_de_100_vira_100(self):
        self.assertEqual(len(paginar(list(range(150)), page_size="500")), 100)

    def test_page_size_invalido_usa_o_padrao(self):
        for valor in ("0", "-1", "abc"):
            with self.subTest(page_size=valor):
                self.assertEqual(len(paginar(list(range(45)), page_size=valor)), 20)

    def test_pagina_inexistente_levanta_not_found(self):
        for valor in ("99", "abc"):
            with self.subTest(page=valor), self.assertRaises(NotFound):
                paginar(list(range(45)), page=valor)
