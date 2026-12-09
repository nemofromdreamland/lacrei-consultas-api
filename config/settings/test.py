"""Testes: mesmo PostgreSQL do desenvolvimento, hasher rápido e console silencioso."""

import copy

from .development import *

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Console silencioso: os loggers continuam emitindo para handlers de captura dos testes.
LOGGING = copy.deepcopy(LOGGING)
LOGGING["handlers"]["console"] = {"class": "logging.NullHandler"}
