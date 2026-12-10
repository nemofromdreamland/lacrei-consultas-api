#!/bin/sh
# Inicialização do contêiner web: espera o banco e entrega para o CMD. As migrations só rodam aqui
# com RUN_MIGRATIONS_ON_START=true, que o docker-compose.yml define. Em produção (Render), quem
# migra é o job de deploy da CI, antes do gancho (spec 005, research.md R3, M-005).
set -eu

python manage.py wait_for_db
if [ "${RUN_MIGRATIONS_ON_START:-false}" = "true" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
