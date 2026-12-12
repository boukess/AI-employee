#!/bin/bash
# Run from a trusted checkout as the owner. Leave generated files owned by that user.
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f /etc/arch-release ]]; then
    echo "This launcher is for Arch Linux. Use setup.sh on other Linux systems." >&2
    exit 1
fi
if (( $# > 1 )) || [[ ${1:-} == -* ]]; then
    echo "Usage: ./arch.sh [PRIVATE_IPV4 | stop]" >&2
    exit 2
fi

admin=()
if (( EUID != 0 )); then
    admin=(sudo)
fi
if [[ ${1:-} != stop ]]; then
    packages=(docker docker-compose docker-buildx iproute2 openssl)
    if ! pacman -Q "${packages[@]}" >/dev/null 2>&1; then
        echo "Installing missing dependencies from your current Arch package databases."
        echo "If the system is out of date, cancel and run a full pacman -Syu first."
        "${admin[@]}" pacman -S --needed "${packages[@]}"
    fi
    "${admin[@]}" systemctl enable --now docker.service
fi

# Target the local system daemon even when the owner has a remote Docker context.
unset DOCKER_CONTEXT DOCKER_TLS_VERIFY DOCKER_CERT_PATH
export DOCKER_HOST=unix:///var/run/docker.sock
if (( EUID != 0 )) && [[ ! -w /var/run/docker.sock ]]; then
    export FUNDING_SUDO_DOCKER=1
fi
./compose.sh version
if (( $# )); then
    exec ./phone.sh "$1"
fi
./setup.sh
echo 'Local dashboard: http://127.0.0.1:8731/'
echo 'For phone access run ./arch.sh with the private address of your LAN or VPN interface.'
ip -4 -brief address show scope global
