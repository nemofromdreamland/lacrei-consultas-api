"""Entrypoint da imagem migra só com a variável, e o compose a liga (spec 005: FR-006, M-005).

Os testes leem os arquivos; não sobem Docker.
"""

from pathlib import Path

import yaml
from django.conf import settings
from rest_framework.test import APITestCase

RAIZ = Path(settings.BASE_DIR)
CONDICAO_DO_MIGRATE = 'if [ "${RUN_MIGRATIONS_ON_START:-false}" = "true" ]; then'


def linhas_de_comando(caminho: Path) -> list[str]:
    """Linhas do script sem comentários nem linhas vazias, sem espaços nas pontas."""
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    return [
        linha.strip() for linha in linhas if linha.strip() and not linha.strip().startswith("#")
    ]


class EntrypointTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.entrypoint = RAIZ / "docker" / "entrypoint.sh"
        self.linhas = linhas_de_comando(self.entrypoint)

    def test_entrypoint_so_migra_com_run_migrations_on_start(self):
        inicio = self.linhas.index(CONDICAO_DO_MIGRATE)
        fim = self.linhas.index("fi", inicio)
        dentro_do_if = self.linhas[inicio + 1 : fim]
        fora_do_if = self.linhas[:inicio] + self.linhas[fim + 1 :]
        self.assertEqual(dentro_do_if, ["python manage.py migrate --noinput"])
        self.assertFalse([linha for linha in fora_do_if if "migrate" in linha])

    def test_entrypoint_sempre_espera_o_banco_e_entrega_para_o_cmd(self):
        inicio = self.linhas.index(CONDICAO_DO_MIGRATE)
        self.assertIn("python manage.py wait_for_db", self.linhas[:inicio])
        self.assertEqual(self.linhas[-1], 'exec "$@"')

    def test_entrypoint_tem_fim_de_linha_lf(self):
        self.assertNotIn(b"\r", self.entrypoint.read_bytes())

    def test_compose_liga_as_migrations_na_subida_do_web(self):
        with (RAIZ / "docker-compose.yml").open(encoding="utf-8") as arquivo:
            compose = yaml.safe_load(arquivo)
        self.assertEqual(
            compose["services"]["web"]["environment"]["RUN_MIGRATIONS_ON_START"], "true"
        )
