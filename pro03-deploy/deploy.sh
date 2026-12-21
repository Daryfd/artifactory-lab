#!/usr/bin/env bash
# deploy.sh — находит последнюю версию myapp и распаковывает в deploy/
set -euo pipefail

PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
ART_URL="${ART_URL:-http://localhost:18081/artifactory}"

versions=$(curl -fsS -u "admin:$PASSWORD" "$ART_URL/api/storage/$REPO/myapp/" \
  | jq -r '.children[] | select(.folder) | .uri[1:]' \
  | awk '/^[0-9]+[.][0-9]+[.][0-9]+$/' \
  | sort -t. -k1,1n -k2,2n -k3,3n)

latest=$(echo "$versions" | tail -n 1)
[[ -n $latest ]] || { echo "Нет версий" >&2; exit 1; }
echo "Последняя версия: $latest"

tmp=$(mktemp -d)
trap 'rm -f "$tmp/$file"; rmdir "$tmp"' EXIT
file="myapp-$latest.tar.gz"
curl -fsS -u "admin:$PASSWORD" -o "$tmp/$file" \
  "$ART_URL/$REPO/myapp/$latest/$file"

mkdir -p deploy
tar -xzf "$tmp/$file" -C deploy ./main.py ./VERSION
[[ $(cat deploy/VERSION) == "$latest" ]]

echo "Развёрнута версия: $(cat deploy/VERSION)"
