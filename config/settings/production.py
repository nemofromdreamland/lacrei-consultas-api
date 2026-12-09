"""Homologação e produção (APP_ENV staging ou production)."""

from django.core.exceptions import ImproperlyConfigured

from config.env import env_list, env_str, require_env

from .base import *

# Primeiro todas as variáveis obrigatórias de uma vez, para uma única mensagem com os nomes.
require_env(
    "DJANGO_SECRET_KEY",
    "DJANGO_ALLOWED_HOSTS",
    "APP_ENV",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_HOST",
)

if APP_ENV not in ("staging", "production"):
    raise ImproperlyConfigured(
        "APP_ENV inválido para production.py. Valores aceitos: staging, production."
    )

DEBUG = False
SECRET_KEY = env_str("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
