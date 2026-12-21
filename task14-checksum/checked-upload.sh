#!/usr/bin/env bash
set -euo pipefail
# checked-upload.sh — загрузка с проверкой контрольной суммы на приёме
ART_URL="${ART_URL:-http://localhost:18081/artifactory}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
SUM=${SUM:-$(shasum -a 256 myapp-1.0.1.tar.gz | cut -d' ' -f1)}

curl --fail-with-body -sS -u "admin:$PASSWORD" \
  -H "X-Checksum-Sha256:$SUM" \
  -T myapp-1.0.1.tar.gz \
  -w "\nHTTP-код: %{http_code}\n" \
  "$ART_URL/$REPO/myapp/1.0.1-checked/myapp-1.0.1.tar.gz"
