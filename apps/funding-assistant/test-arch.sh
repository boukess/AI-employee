#!/bin/bash
# Run with the Arch base image as documented. No daemon socket or secrets mounted.
set -euo pipefail
[[ -f /etc/arch-release ]]
work=$(mktemp -d)
cp arch.sh compose.sh setup.sh phone.sh "$work/"
cd "$work"
mkdir bin
export PATH="$work/bin:$PATH"
cat >bin/pacman <<'SH'
#!/bin/sh
echo "pacman $*" >> calls
case "$1" in
    -Q) test -e installed ;;
    -S) touch installed ;;
    *) exit 2 ;;
esac
SH
cat >bin/systemctl <<'SH'
#!/bin/sh
echo "systemctl $*" >> calls
SH
cat >bin/docker <<'SH'
#!/bin/sh
echo "docker $* ip=${PHONE_IP:-}" >> calls
SH
cat >bin/sudo <<'SH'
#!/bin/sh
echo "sudo $*" >> calls
exec env "$@"
SH
chmod +x bin/*
./arch.sh
grep -Fx 'pacman -S --needed docker docker-compose docker-buildx iproute2 openssl' calls
grep -Fx 'systemctl enable --now docker.service' calls
grep -F 'compose up -d --build' calls
[[ $(stat -c '%a' .env) == 600 ]]
cp .env original
./arch.sh 127.0.0.1
[[ $(<original) == "$(<.env)" ]]
[[ $(grep -c '^pacman -S' calls) == 1 ]]
grep -F 'phone ip=127.0.0.1' calls
openssl verify -verify_ip 127.0.0.1 -CAfile .phone/127.0.0.1/phone-ca.crt .phone/127.0.0.1/server.crt
if ./arch.sh 0.0.0.0; then exit 1; fi
./arch.sh stop
grep -F 'stop phone' calls
if (( EUID != 0 )); then
    grep -F 'sudo PHONE_IP=127.0.0.1 docker --host unix:///var/run/docker.sock compose' calls
fi
echo 'Arch launcher checks passed'
