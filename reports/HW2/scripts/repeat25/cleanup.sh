#!/usr/bin/env bash
# cleanup.sh — оставляет 2 последние версии myapp, остальные удаляет
set -euo pipefail

PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
REPO="myapp-local"
ART_URL="http://localhost:18081/artifactory"
KEEP=2

versions=$(curl -fsS -u "admin:$PASSWORD" "$ART_URL/api/storage/$REPO/retention-repeat25/" \
  | jq -r '.children[] | select(.folder) | .uri[1:]' \
  | awk '/^[0-9]+[.][0-9]+[.][0-9]+$/' \
  | sort -t. -k1,1n -k2,2n -k3,3n)

[[ -n "$versions" ]] || { echo "Нет версий"; exit 0; }
total=$(echo "$versions" | wc -l | tr -d ' ')
echo "Найдено версий: $total, оставляем последние $KEEP"

(( total > KEEP )) || exit 0
to_delete=$(echo "$versions" | head -n "$((total - KEEP))")

for v in $to_delete; do
  if [[ ${1:-} != --apply ]]; then
    echo "К удалению: $v"
    continue
  fi
  curl -fsS -u "admin:$PASSWORD" -w "DELETE HTTP %{http_code}\n" -X DELETE -o /dev/null "$ART_URL/$REPO/retention-repeat25/$v/"
  echo "Удалено: $v"
done
