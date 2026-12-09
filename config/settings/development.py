"""Desenvolvimento local e docker compose."""

from config.env import env_bool, env_list, env_str

from .base import *

DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])
SECRET_KEY = env_str("DJANGO_SECRET_KEY")
