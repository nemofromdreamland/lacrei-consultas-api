"""Leitura de variáveis de ambiente e do arquivo .env (ADR 0002).

Sem dependência externa: o .env é um arquivo simples de linhas CHAVE=valor.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

# A escolha do módulo de settings é do manage.py ou do compose, nunca do arquivo .env.
IGNORED_FILE_KEYS = frozenset({"DJANGO_SETTINGS_MODULE"})

TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
FALSE_VALUES = frozenset({"0", "false", "no", "off"})


def load_env_file(path: str | Path) -> None:
    """Carrega CHAVE=valor do arquivo sem sobrescrever variáveis já definidas no ambiente."""
    file_path = Path(path)
    if not file_path.is_file():
        return
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key in IGNORED_FILE_KEYS:
            continue
        os.environ.setdefault(key, value.strip())


def env_str(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    normalized = value.strip().lower()
    if normalized in TRUE_VALUES:
        return True
    if normalized in FALSE_VALUES:
        return False
    raise ImproperlyConfigured(f"{name} deve ser True ou False.")


def env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        raise ImproperlyConfigured(f"{name} deve ser um número inteiro.") from None


def env_list(name: str, default: list[str] | None = None) -> list[str]:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return list(default or [])
    return [item.strip() for item in value.split(",") if item.strip()]


def require_env(*names: str) -> None:
    """Falha listando, em ordem alfabética, as variáveis ausentes ou vazias (nunca os valores)."""
    missing = sorted(name for name in names if not os.environ.get(name, "").strip())
    if missing:
        raise ImproperlyConfigured(
            "Variáveis de ambiente obrigatórias ausentes: " + ", ".join(missing)
        )
