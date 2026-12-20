#!/usr/bin/env bash
set -euo pipefail
# info.sh — выводит контрольную сумму артефакта
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"

curl -fsS -u "admin:$PASSWORD" \
  http://localhost:18081/artifactory/api/storage/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz \
  | grep "sha256" | sed -n '1p' | cut -d'"' -f4
