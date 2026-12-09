"""Ajudas compartilhadas pelos testes da app core."""

import json

TEXTOS_PROIBIDOS = ("Traceback", 'File "', "SELECT", "/app", "apps/core", ".py")


class EnvelopeAssertionsMixin:
    """Mixin para APITestCase com a verificação completa do envelope de erro (SC-003, SC-004)."""

    def assertEnvelope(self, response, status: int, code: str) -> dict:
        self.assertEqual(response.status_code, status)
        self.assertEqual(response["Content-Type"], "application/json")
        texto = response.content.decode("utf-8")
        corpo = json.loads(texto)
        self.assertEqual(set(corpo), {"error"})
        erro = corpo["error"]
        self.assertEqual(set(erro), {"code", "message", "details", "request_id"})
        self.assertEqual(erro["code"], code)
        self.assertEqual(erro["request_id"], response["X-Request-ID"])
        for proibido in TEXTOS_PROIBIDOS:
            self.assertNotIn(proibido, texto)
        return erro
