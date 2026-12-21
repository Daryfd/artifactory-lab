#!/usr/bin/env bash
# publish.sh — упаковка и публикация артефакта с проверкой результата
# Использование: ./publish.sh <версия>
set -euo pipefail

VERSION="${1:?Использование: ./publish.sh <версия>}"
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
ART_URL="${ART_URL:-http://localhost:18081/artifactory}"
ART_NAME="myapp-$VERSION.tar.gz"

[[ $VERSION =~ ^[0-9]+[.][0-9]+[.][0-9]+$ ]] || { echo "Некорректная версия" >&2; exit 1; }
[[ -f myapp/main.py ]] || { echo "Нет myapp/main.py" >&2; exit 1; }
echo "$VERSION" > myapp/VERSION
tar -czf "$ART_NAME" -C myapp .

# 2. Загружаем и запоминаем HTTP-код ответа
CODE=$(curl -sS -u "admin:$PASSWORD" -o /dev/null -w "%{http_code}" \
  -T "$ART_NAME" \
  "$ART_URL/$REPO/myapp/$VERSION/$ART_NAME")

echo "PUT HTTP $CODE"
if [[ "$CODE" == "201" ]]; then
  echo "Опубликовано: $REPO/myapp/$VERSION/$ART_NAME"
else
  echo "Ошибка публикации: HTTP $CODE" >&2
  exit 1
fi

expected=$(shasum -a 256 "$ART_NAME" | cut -d' ' -f1)
actual=$(curl -fsS -u "admin:$PASSWORD" "$ART_URL/$REPO/myapp/$VERSION/$ART_NAME" | shasum -a 256 | cut -d' ' -f1)
[[ $expected == "$actual" ]] || { echo "Ошибка SHA-256" >&2; exit 1; }
echo "SHA-256 совпадает: $actual"
