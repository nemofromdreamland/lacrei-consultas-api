# Imagem da API em dois estágios (ADR 0008): o Poetry fica só no estágio de build.

FROM python:3.13-slim AS build

WORKDIR /app

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1

RUN pip install "poetry==2.0.1"

COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root


FROM python:3.13-slim AS final

WORKDIR /app

# Vazia por padrão (spec 005, R8): a CI passa --build-arg APP_VERSION=<sha>; o Render constrói sem
# ela, e o ENV abaixo fica APP_VERSION="". As settings tratam vazio como ausente e usam o
# RENDER_GIT_COMMIT; sem nenhum dos dois, "dev".
ARG APP_VERSION=

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    APP_VERSION=$APP_VERSION \
    WEB_CONCURRENCY=2

# Mesmo padrão do config/wsgi.py, para o entrypoint (manage.py) e o gunicorn usarem as mesmas
# settings. O docker-compose.yml troca para development.
ENV DJANGO_SETTINGS_MODULE=config.settings.production

# Os scripts do venv guardam caminho absoluto: copiar para o mesmo /app/.venv.
COPY --from=build /app/.venv /app/.venv
COPY . /app

# Com home: o gunicorn 27 cria o socket do servidor de controle em ~/.
RUN useradd --uid 1000 --create-home --shell /usr/sbin/nologin app
USER app

EXPOSE 8000

# Chamado via sh: o bit de execução não é confiável neste repositório (core.filemode=false).
ENTRYPOINT ["sh", "docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--timeout", "30"]
