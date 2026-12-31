#!/bin/sh
set -eu
if [ ! -s /etc/nginx/local.key ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj '/CN=localhost' \
    -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' \
    -keyout /etc/nginx/local.key -out /etc/nginx/local.crt
fi
