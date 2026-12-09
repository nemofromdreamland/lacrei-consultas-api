#!/bin/sh
# Inicialização do contêiner web: espera o banco, aplica migrations e entrega para o CMD.
set -eu

python manage.py wait_for_db
python manage.py migrate --noinput

exec "$@"
