"""Testes: mesmo PostgreSQL do desenvolvimento, hasher rápido e console silencioso."""

import copy

from .development import *

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Console silencioso: os loggers continuam emitindo para handlers de captura dos testes.
LOGGING = copy.deepcopy(LOGGING)
LOGGING["handlers"]["console"] = {"class": "logging.NullHandler"}

# Limites de requisição nunca disparam nos testes: as taxas do DRF são lidas na importação
# (override_settings não as muda) e, com LocMemCache, a contagem anônima se acumularia entre
# todos os testes da suíte e passaria de 60/hora. Só test_limites.py liga o LocMemCache, com
# override_settings(CACHES=...) e as taxas trocadas por mock.patch.object (ADR 0013).
CACHES = {"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}

# Pagamentos (spec 006, FR-022 e research.md R4): a suíte usa sempre o mock da Asaas, mesmo com
# ASAAS_AMBIENTE=sandbox no .env local, e nunca chama a rede. O token do webhook é fictício,
# com 48 caracteres (a regra aceita de 32 a 255).
ASAAS_AMBIENTE = "mock"
ASAAS_API_KEY = ""
ASAAS_WEBHOOK_TOKEN = "token-de-teste-do-webhook-" + "x" * 22
