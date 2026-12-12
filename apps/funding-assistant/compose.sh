#!/bin/sh
# Keep secret generation and certificate management in the owner's shell.
set -eu
if [ "${FUNDING_SUDO_DOCKER:-0}" = 1 ]; then
    exec sudo PHONE_IP="${PHONE_IP:-}" docker --host unix:///var/run/docker.sock compose "$@"
fi
exec docker compose "$@"
