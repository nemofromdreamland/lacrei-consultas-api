"""Leitura de variáveis de ambiente e do arquivo .env (ADR 0002).

Sem dependência externa: o .env é um arquivo simples de linhas CHAVE=valor.
"""

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

# A escolha do módulo de settings é do manage.py ou do compose, nunca do arquivo .env.
IGNORED_FILE_KEYS = frozenset({"DJANGO_SETTINGS_MODULE"})

TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
FALSE_VALUES = frozenset({"0", "false", "no", "off"})


def _tirar_aspas_simples(value: str) -> str:
    """Tira um par de aspas simples em volta do valor inteiro, como o docker compose faz.

    O conteúdo entre as aspas fica literal, com `$` e tudo: as chaves da Asaas começam com `$`
    (research.md R4 da spec 006, conferido no T004). Aspas só de um lado, no meio ou duplas
    ficam como estão.
    """
    if len(value) >= 2 and value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    return value


def load_env_file(path: str | Path) -> None:
    """Carrega CHAVE=valor do arquivo sem sobrescrever variáveis já definidas no ambiente.

    Um valor entre aspas simples perde as aspas e mantém o conteúdo literal (spec 006, R4).
    """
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
        os.environ.setdefault(key, _tirar_aspas_simples(value.strip()))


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


def env_int_faixa(name: str, default: int, *, minimo: int, maximo: int) -> int:
    """Inteiro de `minimo` a `maximo`; ausente ou vazio vale `default` (spec 006, R4).

    Fora da faixa ou texto não numérico impedem a inicialização com uma mensagem que nomeia a
    variável e a faixa, sem repetir o valor.
    """
    mensagem = f"{name} deve ser um número inteiro de {minimo} a {maximo}."
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    try:
        numero = int(value)
    except ValueError:
        raise ImproperlyConfigured(mensagem) from None
    if not minimo <= numero <= maximo:
        raise ImproperlyConfigured(mensagem)
    return numero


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


_ESQUEMAS_POSTGRES = frozenset({"postgres", "postgresql"})
# Únicos parâmetros da URL repassados ao psycopg; o connect_timeout fica fixo em 3 s (ADR 0006).
_PARAMETROS_DA_URL = ("sslmode", "channel_binding")
_SSLMODES_COM_TLS = frozenset({"require", "verify-ca", "verify-full"})
_MENSAGEM_URL_INVALIDA = "DATABASE_URL inválida. Use postgres://usuario:senha@host:porta/banco."
_MENSAGEM_SEM_TLS = "DATABASE_URL precisa de sslmode=require, verify-ca ou verify-full em produção."


def env_database_url(
    name: str = "DATABASE_URL", *, exigir_tls: bool = False
) -> dict[str, Any] | None:
    """Converte a URL de conexão do PostgreSQL nas chaves de `DATABASES["default"]`.

    Devolve None se a variável estiver ausente ou vazia. Formato aceito:
    postgres[ql]://usuario:senha@host[:porta]/banco[?sslmode=...&channel_binding=...].
    Com `exigir_tls`, o `sslmode` precisa ser require, verify-ca ou verify-full. Nenhuma
    mensagem de erro repete a URL, que contém a senha (research.md R5 da spec 005).
    """
    valor = os.environ.get(name, "").strip()
    if not valor:
        return None
    try:
        partes = urlsplit(valor)
        porta = partes.port or 5432
    except ValueError:
        # Porta não numérica ou fora da faixa; `from None` descarta a mensagem original.
        raise ImproperlyConfigured(_MENSAGEM_URL_INVALIDA) from None
    banco = unquote(partes.path.removeprefix("/"))
    if partes.scheme not in _ESQUEMAS_POSTGRES or not partes.hostname or not banco:
        raise ImproperlyConfigured(_MENSAGEM_URL_INVALIDA)

    parametros = dict(parse_qsl(partes.query))
    opcoes: dict[str, Any] = {
        chave: parametros[chave] for chave in _PARAMETROS_DA_URL if parametros.get(chave)
    }
    if exigir_tls and opcoes.get("sslmode") not in _SSLMODES_COM_TLS:
        raise ImproperlyConfigured(_MENSAGEM_SEM_TLS)
    opcoes["connect_timeout"] = 3

    return {
        "NAME": banco,
        "USER": unquote(partes.username or ""),
        "PASSWORD": unquote(partes.password or ""),
        "HOST": partes.hostname,
        "PORT": porta,
        "OPTIONS": opcoes,
    }


def require_env(*names: str) -> None:
    """Falha listando, em ordem alfabética, as variáveis ausentes ou vazias (nunca os valores)."""
    missing = sorted(name for name in names if not os.environ.get(name, "").strip())
    if missing:
        raise ImproperlyConfigured(
            "Variáveis de ambiente obrigatórias ausentes: " + ", ".join(missing)
        )
