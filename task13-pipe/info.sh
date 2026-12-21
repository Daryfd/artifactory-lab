#!/usr/bin/env bash
set -euo pipefail
# info.sh — выводит контрольную сумму артефакта
ART_URL="${ART_URL:-http://localhost:18081/artifactory}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"

curl -fsS -u "admin:$PASSWORD" \
  "$ART_URL/api/storage/$REPO/myapp/1.0.0/myapp-1.0.0.tar.gz" \
  | grep "sha256" | sed -n '1p' | cut -d'"' -f4
