#!/bin/sh
set -e

# Migracje wykonuje tylko jeden kontener (web), inaczej web, worker i beat
# uruchamiałyby je równocześnie i ścigały się o te same tabele.
if [ "${RUN_MIGRATIONS:-0}" = "1" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
