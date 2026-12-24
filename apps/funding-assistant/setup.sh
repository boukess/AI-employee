#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -e .env ]; then
  app=$(openssl rand -hex 20)
  db=$(openssl rand -hex 32)
  (set -C; printf 'APP_PASSWORD=%s\nDB_PASSWORD=%s\nFEEDS=on\n' "$app" "$db" >.env)
fi
./compose.sh up -d --build
