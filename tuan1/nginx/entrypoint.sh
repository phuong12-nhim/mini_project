#!/bin/sh
set -eu

dir=/etc/nginx/tls
cert="$dir/localhost.crt"
key="$dir/localhost.key"
mkdir -p "$dir"
umask 077

# Reuse a matching pair unless it expires within 24 hours.
if [ -s "$key" ] && [ -s "$cert" ] &&
   openssl x509 -in "$cert" -checkend 86400 -noout >/dev/null &&
   openssl pkey -in "$key" -passin pass: -pubout -out "$dir/key.pub" &&
   openssl x509 -in "$cert" -pubkey -noout -out "$dir/cert.pub" &&
   cmp -s "$dir/key.pub" "$dir/cert.pub"; then
    echo "Reusing localhost TLS certificate"
else
    echo "Generating self-signed localhost TLS certificate"
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 \
        -nodes -sha256 -days 365 -subj "/CN=localhost" \
        -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1" \
        -addext "basicConstraints=critical,CA:FALSE" \
        -addext "extendedKeyUsage=serverAuth" \
        -keyout "$key.new" -out "$cert.new"
    mv "$key.new" "$key"
    mv "$cert.new" "$cert"
fi
rm -f "$dir/key.pub" "$dir/cert.pub"
