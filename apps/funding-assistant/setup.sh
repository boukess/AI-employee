#!/bin/sh
set -eu
umask 077
if [ ! -e .env ]; then
  app=$(openssl rand -hex 20)
  db=$(openssl rand -hex 32)
  (set -C; printf 'APP_PASSWORD=%s\nDB_PASSWORD=%s\nFEEDS=on\n' "$app" "$db" >.env)
fi
docker compose up -d --build
