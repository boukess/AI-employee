#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ "$#" != 1 ]; then
  echo "Usage: ./phone.sh PRIVATE_IPV4 or ./phone.sh stop" >&2
  exit 2
fi
phone_compose() {
  docker compose -f compose.yaml -f phone.yaml "$@"
}
if [ "$1" = stop ]; then
  export PHONE_IP=127.0.0.1
  phone_compose stop phone
  exit
fi
# Exact, canonical private IPv4 literals only, also used in paths and certificate names.
if ! printf '%s' "$1" | awk -F. '
  NR!=1 || NF!=4 {exit 1}
  {
    for(i=1;i<=4;i++) if ($i !~ /^(0|[1-9][0-9]?[0-9]?)$/ || $i>255) exit 1
    if (!($0=="127.0.0.1" || $1==10 || ($1==192 && $2==168) ||
          ($1==172 && $2>=16 && $2<=31) || ($1==100 && $2>=64 && $2<=127))) exit 1
  }
  END {if (NR!=1) exit 1}
' || ! ip -4 -o address show | awk '{split($4,a,"/"); print a[1]}' | grep -Fxq -- "$1"; then
  echo "Choose an assigned LAN or private VPN IPv4 address." >&2
  exit 2
fi
export PHONE_IP="$1"
dir=".phone/$PHONE_IP"
mkdir -p "$dir"
chmod 700 .phone "$dir"
if [ ! -f "$dir/server.crt" ] || ! openssl x509 -in "$dir/server.crt" -noout -checkend 604800 >/dev/null; then
  # Generate a single-use issuer. Only its public certificate goes on the phone.
  tmp=$(mktemp -d "$dir/issue.XXXXXXXX")
  trap 'rm -f "$tmp/issuer.key" "$tmp/server.csr" "$tmp/ext"; rmdir "$tmp"' EXIT
  openssl req -new -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
    -days 365 -subj "/CN=Funding local $PHONE_IP" -keyout "$tmp/issuer.key" \
    -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
    -addext 'keyUsage=critical,keyCertSign,cRLSign' -out "$dir/phone-ca.crt"
  openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
    -subj "/CN=$PHONE_IP" -keyout "$dir/server.key" -out "$tmp/server.csr"
  printf '%s\n' "subjectAltName=IP:$PHONE_IP" 'extendedKeyUsage=serverAuth' \
    'keyUsage=critical,digitalSignature' 'basicConstraints=critical,CA:FALSE' >"$tmp/ext"
  openssl x509 -req -in "$tmp/server.csr" -CA "$dir/phone-ca.crt" -CAkey "$tmp/issuer.key" \
    -set_serial "0x$(openssl rand -hex 16)" -days 364 -extfile "$tmp/ext" -out "$dir/server.crt"
  # The parent directory is owner-only. Bind mount only the two files for non-root Uvicorn.
  chmod 644 "$dir/server.key" "$dir/server.crt"
fi
openssl verify -verify_ip "$PHONE_IP" -CAfile "$dir/phone-ca.crt" "$dir/server.crt"
./setup.sh
phone_compose up -d --build --force-recreate --no-deps phone
printf 'Trust only %s/phone-ca.crt on your phone. Verify its fingerprint.\n' "$dir"
openssl x509 -in "$dir/phone-ca.crt" -noout -fingerprint -sha256
printf 'Phone dashboard: https://%s:8732/\n' "$PHONE_IP"
