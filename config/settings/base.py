"""Configuração comum a todos os ambientes (ADR 0001)."""

from datetime import timedelta
from pathlib import Path

from corsheaders.defaults import default_headers
from django.core.exceptions import ImproperlyConfigured

from config.env import env_int, env_origins, env_positive_int, env_rate, env_str

BASE_DIR = Path(__file__).resolve().parent.parent.parent

APP_ENV_CHOICES = ("development", "staging", "production")
APP_ENV = env_str("APP_ENV", "") or "development"
if APP_ENV not in APP_ENV_CHOICES:
    raise ImproperlyConfigured(
        "APP_ENV inválido. Valores aceitos: " + ", ".join(APP_ENV_CHOICES) + "."
    )

APP_VERSION = env_str("APP_VERSION", "") or "dev"

DB_WAIT_TIMEOUT = env_int("DB_WAIT_TIMEOUT", 60)
if DB_WAIT_TIMEOUT <= 0:
    raise ImproperlyConfigured("DB_WAIT_TIMEOUT deve ser um número inteiro positivo.")

DEBUG = False
ALLOWED_HOSTS: list[str] = []
SECRET_KEY = env_str("DJANGO_SECRET_KEY")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "apps.core",
    "apps.profissionais",
    "apps.consultas",
]

MIDDLEWARE = [
    "apps.core.middleware.RequestIdMiddleware",
    "apps.core.middleware.AccessLogMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    # CSRF e X-Frame-Options: DENY (security.W003 e W002). As views do DRF são isentas de CSRF;
    # a proteção fica pronta para alguma view do Django e, se falhar, responde no envelope.
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
CSRF_FAILURE_VIEW = "apps.core.exceptions.csrf_failure"

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env_str("POSTGRES_DB"),
        "USER": env_str("POSTGRES_USER"),
        "PASSWORD": env_str("POSTGRES_PASSWORD"),
        "HOST": env_str("POSTGRES_HOST"),
        "PORT": env_int("POSTGRES_PORT", 5432),
        "CONN_MAX_AGE": 0,
        "OPTIONS": {"connect_timeout": 3},
    }
}

# Contagem dos limites de requisição em memória, por processo (ADR 0013). Com 2 workers o limite
# efetivo pode chegar ao dobro, e reiniciar zera a contagem; cache compartilhado fica para a 005.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "limites",
    }
}

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    # Limites (ADR 0013): anônimo por IP, autenticado por conta; o pedido de token usa o escopo
    # auth_token na própria view. Taxas validadas aqui, senão o DRF só falharia com 500.
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": env_rate("THROTTLE_RATE_ANON", "60/hour"),
        "user": env_rate("THROTTLE_RATE_USER", "1000/hour"),
        "auth_token": env_rate("THROTTLE_RATE_TOKEN", "5/min"),
    },
    # Proxies confiáveis na frente do serviço. Sem isso o DRF usa o X-Forwarded-For inteiro como
    # identidade e qualquer cliente burla o limite trocando o cabeçalho; 0 usa o IP da conexão.
    "NUM_PROXIES": env_positive_int("THROTTLE_NUM_PROXIES", 0, minimo=0),
}

# JWT (ADR 0010): acesso curto, renovação de um dia, sem rotação nem lista de revogação.
# SIGNING_KEY fica no padrão do simplejwt, que é o SECRET_KEY final de cada ambiente.
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env_positive_int("JWT_ACCESS_TOKEN_MINUTES", 15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(hours=env_positive_int("JWT_REFRESH_TOKEN_HOURS", 24)),
    "ROTATE_REFRESH_TOKENS": False,
    "BLACKLIST_AFTER_ROTATION": False,
    "UPDATE_LAST_LOGIN": False,
    "ALGORITHM": "HS256",
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# CORS (ADR 0012): só as origens listadas, validadas na carga ('*' ou formato inválido impedem a
# inicialização). Nunca CORS_ALLOW_ALL_ORIGINS nem CORS_ALLOWED_ORIGIN_REGEXES. Sem cookies entre
# origens; o navegador pode enviar e ler o X-Request-ID.
CORS_ALLOWED_ORIGINS = env_origins()
CORS_ALLOW_CREDENTIALS = False
CORS_ALLOW_HEADERS = (*default_headers, "x-request-id")
CORS_EXPOSE_HEADERS = ["X-Request-ID"]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "apps.core.logging.RequestIdFilter"},
    },
    # Uma linha JSON por registro, com lista fechada de chaves e exceção sem mensagem (ADR 0014).
    "formatters": {
        "json": {"()": "apps.core.logging.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "json",
            "filters": ["request_id"],
        },
    },
    "loggers": {
        "api": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
