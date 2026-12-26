#!/bin/sh
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -c "ALTER ROLE ice_and_fire_app PASSWORD '${APP_DB_PASSWORD}';"