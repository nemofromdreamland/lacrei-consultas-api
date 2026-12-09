#!/usr/bin/env python
"""Utilitário de linha de comando do Django.

Escolhe o módulo de settings olhando só o ambiente real (antes de ler o .env) e depois carrega
o .env da raiz, sem sobrescrever variáveis já definidas e ignorando DJANGO_SETTINGS_MODULE
vinda do arquivo.
"""

import os
import sys
from pathlib import Path


def main() -> None:
    if "DJANGO_SETTINGS_MODULE" not in os.environ:
        is_test = len(sys.argv) > 1 and sys.argv[1] == "test"
        os.environ["DJANGO_SETTINGS_MODULE"] = (
            "config.settings.test" if is_test else "config.settings.development"
        )

    from config.env import load_env_file

    load_env_file(Path(__file__).resolve().parent / ".env")

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
