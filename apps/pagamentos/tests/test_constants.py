from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from apps.pagamentos.constants import ASAAS_URL_SANDBOX

# Montado em partes para este arquivo não casar com a própria busca.
HOST_DE_PRODUCAO = "api" + ".asaas.com"
HOST_DO_SANDBOX = "api-sandbox" + ".asaas.com"


class ConstantesTests(SimpleTestCase):
    def test_url_do_asaas_e_so_a_do_sandbox(self):
        self.assertEqual(ASAAS_URL_SANDBOX, "https://" + HOST_DO_SANDBOX + "/v3")
        raiz = Path(settings.BASE_DIR)
        encontrados = []
        for pasta in ("apps", "config"):
            for arquivo in (raiz / pasta).rglob("*.py"):
                texto = arquivo.read_text(encoding="utf-8").replace(HOST_DO_SANDBOX, "")
                if HOST_DE_PRODUCAO in texto:
                    encontrados.append(str(arquivo.relative_to(raiz)))
        self.assertEqual(encontrados, [])
