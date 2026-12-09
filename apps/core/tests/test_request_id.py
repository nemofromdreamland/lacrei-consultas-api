"""Identificador da requisição: validação, geração e filtro de log (FR-017 a FR-019)."""

import logging
import uuid

from rest_framework.test import APITestCase

from apps.core.logging import RequestIdFilter
from apps.core.request_id import (
    current_request_id,
    generate_request_id,
    get_request_id,
    is_valid_request_id,
)


class RequestIdUnitTests(APITestCase):
    def test_valor_valido_e_aceito(self):
        for valor in ("teste-123", "a.b_c-1", "a" * 128):
            with self.subTest(valor=valor):
                self.assertTrue(is_valid_request_id(valor))

    def test_valor_vazio_e_rejeitado(self):
        self.assertFalse(is_valid_request_id(""))
        self.assertFalse(is_valid_request_id(None))

    def test_valor_com_129_caracteres_e_rejeitado(self):
        self.assertFalse(is_valid_request_id("a" * 129))

    def test_valor_com_caracteres_proibidos_e_rejeitado(self):
        for valor in ("tem espaco", "a/b", "a:b", "linha\nnova", "ação"):
            with self.subTest(valor=valor):
                self.assertFalse(is_valid_request_id(valor))

    def test_identificador_gerado_e_uuid4_de_36_caracteres_e_passa_na_validacao(self):
        valor = generate_request_id()
        self.assertEqual(len(valor), 36)
        self.assertEqual(valor, valor.lower())
        self.assertEqual(uuid.UUID(valor).version, 4)
        self.assertTrue(is_valid_request_id(valor))

    def test_get_request_id_fora_de_requisicao_devolve_hifen(self):
        self.assertEqual(get_request_id(), "-")

    def test_filtro_de_log_injeta_request_id_atual(self):
        filtro = RequestIdFilter()
        registro = logging.LogRecord("api", logging.INFO, __file__, 1, "msg", None, None)
        token = current_request_id.set("teste-123")
        try:
            self.assertTrue(filtro.filter(registro))
        finally:
            current_request_id.reset(token)
        self.assertEqual(registro.request_id, "teste-123")
        fora = logging.LogRecord("api", logging.INFO, __file__, 1, "msg", None, None)
        filtro.filter(fora)
        self.assertEqual(fora.request_id, "-")
