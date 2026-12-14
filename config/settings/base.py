"""Configuração comum a todos os ambientes (ADR 0001)."""

from datetime import timedelta
from pathlib import Path

from corsheaders.defaults import default_headers
from django.core.exceptions import ImproperlyConfigured

from apps.pagamentos.constants import (
    AMBIENTES_ASAAS,
    PERCENTUAL_MAXIMO,
    PERCENTUAL_MINIMO,
    PERCENTUAL_PADRAO,
    TOKEN_WEBHOOK_MAXIMO,
    TOKEN_WEBHOOK_MINIMO,
)
from config.env import (
    env_database_url,
    env_int,
    env_int_faixa,
    env_origins,
    env_positive_int,
    env_rate,
    env_str,
    require_env,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent

APP_ENV_CHOICES = ("development", "staging", "production")
APP_ENV = env_str("APP_ENV", "") or "development"
if APP_ENV not in APP_ENV_CHOICES:
    raise ImproperlyConfigured(
        "APP_ENV inválido. Valores aceitos: " + ", ".join(APP_ENV_CHOICES) + "."
    )

# Commit exibido no health (research.md R8 da spec 005): a CI define APP_VERSION no build da
# imagem; o Render constrói a imagem sem ela (ARG vazio) e informa o commit em RENDER_GIT_COMMIT.
# Vazio conta como ausente; sem nenhuma das duas, "dev".
APP_VERSION = env_str("APP_VERSION", "") or env_str("RENDER_GIT_COMMIT", "") or "dev"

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
    "apps.pagamentos",
    "drf_spectacular",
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

# Só a página da Swagger UI (/api/v1/docs/) usa template (research.md R11 da spec 005); o resto
# da API responde JSON.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {},
    }
]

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
# DATABASE_URL, se definida, prevalece sobre as POSTGRES_* (research.md R5 da spec 005): é a forma
# do Neon em produção e serve para apontar um terminal local para outro banco. ENGINE e
# CONN_MAX_AGE = 0 continuam; o connect_timeout de 3 s vem do próprio leitor.
_BANCO_DA_URL = env_database_url()
if _BANCO_DA_URL is not None:
    DATABASES["default"].update(_BANCO_DA_URL)

# Contagem dos limites de requisição em memória, por processo (ADR 0013), em desenvolvimento. Com
# 2 workers o limite efetivo pode chegar ao dobro, e reiniciar zera a contagem; produção usa cache
# em banco (production.py). Os testes desligam o cache (test.py).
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
    "DEFAULT_SCHEMA_CLASS": "apps.core.schema.AutoSchemaLacrei",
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

# Pagamentos (spec 006, research.md R4). Nada é obrigatório: sem variáveis, a API usa o mock da
# Asaas, que não chama a rede. Com "sandbox", a chave da Asaas passa a ser obrigatória. O
# endereço da Asaas é fixo no código (só o do sandbox). Nenhuma mensagem repete o valor lido.
ASAAS_AMBIENTE = env_str("ASAAS_AMBIENTE", "").strip() or AMBIENTES_ASAAS[0]
if ASAAS_AMBIENTE not in AMBIENTES_ASAAS:
    raise ImproperlyConfigured(
        "ASAAS_AMBIENTE inválido. Valores aceitos: " + ", ".join(AMBIENTES_ASAAS) + "."
    )
if ASAAS_AMBIENTE == "sandbox":
    require_env("ASAAS_API_KEY")
ASAAS_API_KEY = env_str("ASAAS_API_KEY", "").strip()

# Token que a Asaas manda no cabeçalho asaas-access-token do webhook. Opcional; sem ele o webhook
# recusa tudo com 401. Mesma regra do painel da Asaas: 32 a 255 caracteres, sem espaços.
ASAAS_WEBHOOK_TOKEN = env_str("ASAAS_WEBHOOK_TOKEN", "").strip()
if ASAAS_WEBHOOK_TOKEN and (
    not TOKEN_WEBHOOK_MINIMO <= len(ASAAS_WEBHOOK_TOKEN) <= TOKEN_WEBHOOK_MAXIMO
    or any(caractere.isspace() for caractere in ASAAS_WEBHOOK_TOKEN)
):
    raise ImproperlyConfigured(
        f"ASAAS_WEBHOOK_TOKEN deve ter de {TOKEN_WEBHOOK_MINIMO} a {TOKEN_WEBHOOK_MAXIMO} "
        "caracteres, sem espaços."
    )

# Percentual do valor da cobrança que vai para a pessoa profissional; o resto é da Lacrei Saúde.
PAGAMENTOS_PERCENTUAL_PROFISSIONAL = env_int_faixa(
    "PAGAMENTOS_PERCENTUAL_PROFISSIONAL",
    PERCENTUAL_PADRAO,
    minimo=PERCENTUAL_MINIMO,
    maximo=PERCENTUAL_MAXIMO,
)

# Schema OpenAPI e Swagger UI (research.md R10 e R11 da spec 005). As duas rotas são públicas
# (exceção "documentação da API" da P3) e ignoram o token do cabeçalho, como o health.
SPECTACULAR_SETTINGS = {
    "TITLE": "API de Consultas · Lacrei Saúde",
    "DESCRIPTION": (
        "API para gerenciar pessoas profissionais de saúde e as consultas marcadas com elas.\n\n"
        "**Autenticação**: obtenha um token em `POST /api/v1/auth/token/` e envie o token de "
        "acesso no cabeçalho `Authorization: Bearer <token de acesso>`. O token de acesso vale "
        "15 min; renove em `POST /api/v1/auth/token/refresh/`. Só o health, as rotas de token, "
        "esta documentação e o webhook da Asaas dispensam o token de acesso; o webhook usa o "
        "próprio token, cadastrado no painel da Asaas, no cabeçalho `asaas-access-token`.\n\n"
        "**Erros**: toda resposta de erro usa o envelope "
        '`{"error": {"code", "message", "details", "request_id"}}`. O `request_id` também volta '
        "no cabeçalho `X-Request-ID` e liga a resposta ao log. A única exceção é o 503 do health, "
        "que responde com o próprio corpo de saúde.\n\n"
        "**Métodos não aceitos**: um método que a rota não aceita (por exemplo, `DELETE` numa "
        "lista) responde 405 `method_not_allowed` no mesmo envelope. Esse 405 não é repetido em "
        "cada operação.\n\n"
        "**Limites de requisição**: 5 pedidos de token por minuto por IP, 60 pedidos por hora "
        "por IP sem token e 1000 pedidos por hora por conta. Acima do limite, a resposta é 429 "
        "`throttled` no envelope, com o cabeçalho `Retry-After`.\n\n"
        "**Paginação**: as listas devolvem `count`, `next`, `previous` e `results`, com 20 itens "
        "por página; `page_size` escolhe até 100. Página inexistente responde 404.\n\n"
        "**Pagamentos**: as cobranças das consultas são criadas na Asaas, com a divisão entre a "
        "pessoa profissional e a Lacrei Saúde. Por padrão, a API usa um simulador (mock) que "
        "não chama a rede; o sandbox da Asaas é opcional e ligado por configuração. Se a Asaas "
        "falhar, recusar o pedido ou não responder em 10 s, a resposta é 502 "
        "`payment_gateway_error` no envelope e nada muda na API."
    ),
    # Versão das rotas, não do código; o commit publicado aparece no `version` do health.
    "VERSION": "v1",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
    "SERVE_AUTHENTICATION": [],
    "COMPONENT_SPLIT_REQUEST": True,
    # `status` e `database` do health têm os mesmos valores; um nome só para o enum.
    "ENUM_NAME_OVERRIDES": {"EstadoDaSaudeEnum": ["ok", "unavailable"]},
    # Swagger UI do CDN com versão fixa (R11); o sidecar exigiria servir estáticos (M-022).
    "SWAGGER_UI_DIST": "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.33.1",
    "SWAGGER_UI_FAVICON_HREF": (
        "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.33.1/favicon-32x32.png"
    ),
    # O token colado na página não fica no localStorage do navegador.
    "SWAGGER_UI_SETTINGS": {"persistAuthorization": False},
}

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
