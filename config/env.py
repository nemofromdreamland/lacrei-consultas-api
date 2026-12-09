"""Leitura de variáveis de ambiente e do arquivo .env (ADR 0002).

Sem dependência externa: o .env é um arquivo simples de linhas CHAVE=valor.
"""

import os
import re
from pathlib import Path
from urllib.parse import urlsplit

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


def env_positive_int(name: str, default: int, *, minimo: int = 1) -> int:
    """Inteiro maior ou igual a `minimo`; abaixo disso a inicialização falha com o nome."""
    value = env_int(name, default)
    if value < minimo:
        raise ImproperlyConfigured(f"{name} deve ser um número inteiro maior ou igual a {minimo}.")
    return value


# Lista fechada de unidades: o DRF aceitaria qualquer palavra que comece com s, m, h ou d.
_PADRAO_TAXA = re.compile(r"[1-9][0-9]*/(s|sec|m|min|h|hour|d|day)")


def env_rate(name: str, default: str) -> str:
    """Taxa de limite no formato <número>/<unidade>; a mensagem de erro não repete o valor."""
    value = env_str(name, "").strip() or default
    if _PADRAO_TAXA.fullmatch(value) is None:
        raise ImproperlyConfigured(
            f"{name} deve ter o formato <número>/<unidade>, com unidade s, sec, m, min, h, "
            "hour, d ou day."
        )
    return value


def env_origins(name: str = "CORS_ALLOWED_ORIGINS") -> list[str]:
    """Origens CORS como esquema://host[:porta]; '*' e caminhos impedem a inicialização."""
    origens = env_list(name)
    if any("*" in item for item in origens):
        raise ImproperlyConfigured("CORS_ALLOWED_ORIGINS não aceita '*'. Liste as origens.")
    for item in origens:
        partes = urlsplit(item)
        valida = (
            partes.scheme in ("http", "https")
            and partes.netloc != ""
            and "@" not in partes.netloc
            and partes.path == ""
            and partes.query == ""
            and partes.fragment == ""
            # "?" ou "#" sem conteúdo passam pelas checagens acima; a origem tem de ser exata.
            and item == f"{partes.scheme}://{partes.netloc}"
        )
        if not valida:
            raise ImproperlyConfigured(
                f"{name} tem uma origem inválida: '{item}'. Use esquema://host[:porta], "
                "sem caminho nem barra final."
            )
    return origens


def require_env(*names: str) -> None:
    """Falha listando, em ordem alfabética, as variáveis ausentes ou vazias (nunca os valores)."""
    missing = sorted(name for name in names if not os.environ.get(name, "").strip())
    if missing:
        raise ImproperlyConfigured(
            "Variáveis de ambiente obrigatórias ausentes: " + ", ".join(missing)
        )
