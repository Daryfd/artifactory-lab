#!/usr/bin/env bash
set -euo pipefail
# upload.sh — публикация готового архива в Artifactory
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
VERSION="1.0.0"

curl -fsS -u "admin:$PASSWORD" -T myapp-$VERSION.tar.gz \
  http://localhost:18081/artifactory/myapp-local/myapp/$VERSION/myapp-$VERSION.tar.gz
