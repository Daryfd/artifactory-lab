#!/usr/bin/env bash
set -euo pipefail
# upload.sh — публикация готового архива в Artifactory
ART_URL="${ART_URL:-http://localhost:18081/artifactory}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
VERSION="1.0.0"

curl -fsS -w "${ART_WRITE_OUT:-}" -u "admin:$PASSWORD" -T myapp-$VERSION.tar.gz \
  "$ART_URL/$REPO/myapp/$VERSION/myapp-$VERSION.tar.gz"
