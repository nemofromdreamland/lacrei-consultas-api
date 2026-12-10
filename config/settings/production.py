"""Homologação e produção (APP_ENV staging ou production)."""

from django.core.exceptions import ImproperlyConfigured

from config.env import env_database_url, env_list, env_positive_int, env_str, require_env

from .base import *

# Primeiro todas as variáveis obrigatórias de uma vez, para uma única mensagem com os nomes.
require_env(
    "DJANGO_SECRET_KEY",
    "DJANGO_ALLOWED_HOSTS",
    "APP_ENV",
    "DATABASE_URL",
)

if APP_ENV not in ("staging", "production"):
    raise ImproperlyConfigured(
        "APP_ENV inválido para production.py. Valores aceitos: staging, production."
    )

DEBUG = False
SECRET_KEY = env_str("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")

# Banco só pela DATABASE_URL, com TLS obrigatório (FR-004, research.md R5 da spec 005): sem
# sslmode require, verify-ca ou verify-full, a inicialização falha sem repetir a URL.
DATABASES["default"].update(env_database_url(exigir_tls=True))

# Endurecimento (ADR 0015); `check --deploy --fail-level WARNING` sem alertas e nada silenciado.

# HTTPS obrigatório: HTTP recebe 301 para https:// no mesmo caminho, exceto o health, que o
# monitoramento da plataforma pode chamar por HTTP interno.
SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]

# O proxy da plataforma termina o HTTPS e avisa pelo X-Forwarded-Proto; sem isso o
# redirecionamento entraria em loop. Supõe um proxy que sempre define ou sobrescreve o cabeçalho.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# HSTS de 1 ano por padrão, com subdomínios e preload (W004, W005, W021). O preload só autoriza a
# inclusão na lista dos navegadores, que exige um envio manual.
SECURE_HSTS_SECONDS = env_positive_int("DJANGO_SECURE_HSTS_SECONDS", 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Cookies só por HTTPS (W012, W016). Hoje a API não emite cookies; vale se algum surgir.
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
