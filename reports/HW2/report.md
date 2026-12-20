# Лабораторная работа по JFrog Artifactory

Домашнее задание № 2. Повышенный уровень

Выполнила Фадеева Дарья

2026

## Задание 1. Очистка старых версий

~~~bash
#!/usr/bin/env bash
# cleanup.sh — оставляет 2 последние версии myapp, остальные удаляет
set -euo pipefail

PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
REPO="myapp-local"
ART_URL="http://localhost:18081/artifactory"
KEEP=2

versions=$(curl -fsS -u "admin:$PASSWORD" "$ART_URL/api/storage/$REPO/myapp/" \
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
  curl -fsS -u "admin:$PASSWORD" -X DELETE -o /dev/null "$ART_URL/$REPO/myapp/$v/"
  echo "Удалено: $v"
done
~~~

~~~bash
pro01-cleanup/cleanup.sh --apply
url=http://localhost:18081/artifactory
api(){ curl -q -fsS --max-time 90 -u "admin:$ART_PASSWORD" "$@"; }
api "$url/api/storage/myapp-local/myapp/" > "$b/01-after.json"
grep uri "$b/01-after.json"
~~~

~~~text
Найдено версий: 5, оставляем последние 2
Удалено: 1.0.0
Удалено: 1.0.1
Удалено: 1.0.2
    "uri" : "/1.0.3",
    "uri" : "/1.0.4",
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp"
~~~

Перед запуском скрипта отдельно удалила тестовую папку 1.0.1-checked (HTTP 204). Команда head получает число удаляемых версий как total − KEEP, поскольку macOS не поддерживает head -n -2.

## Задание 2. Скрипт публикации publish.sh

Для публикации и деплоя использовала отдельный репозиторий myapp-publish-local, чтобы сохранить набор версий для проверки очистки.

~~~bash
#!/usr/bin/env bash
# publish.sh — упаковка и публикация артефакта с проверкой результата
# Использование: ./publish.sh <версия>
set -euo pipefail

VERSION="${1:?Использование: ./publish.sh <версия>}"
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
ART_URL="http://localhost:18081/artifactory"
ART_NAME="myapp-$VERSION.tar.gz"

[[ $VERSION =~ ^[0-9]+[.][0-9]+[.][0-9]+$ ]] || exit 1
[[ -f myapp/main.py ]] || { echo "Нет myapp/main.py" >&2; exit 1; }
echo "$VERSION" > myapp/VERSION
tar -czf "$ART_NAME" -C myapp .

# 2. Загружаем и запоминаем HTTP-код ответа
CODE=$(curl -sS -u "admin:$PASSWORD" -o /dev/null -w "%{http_code}" \
  -T "$ART_NAME" \
  "$ART_URL/$REPO/myapp/$VERSION/$ART_NAME")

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
~~~

~~~bash
export ART_REPO=myapp-publish-local
./publish.sh 1.1.0
~~~

~~~text
Опубликовано: myapp-publish-local/myapp/1.1.0/myapp-1.1.0.tar.gz
SHA-256 совпадает: e7a8c6e5a018ec790c6afe9d76d1fee80d644c22d838f1de8dd4e06cf16b01d7
~~~

~~~bash
ART_PASSWORD=$(openssl rand -hex 16) ./publish.sh 1.1.0
~~~

~~~text
Ошибка публикации: HTTP 401
exit=1
~~~

## Задание 3. Развертывание последней версии

~~~bash
#!/usr/bin/env bash
# deploy.sh — находит последнюю версию myapp и распаковывает в deploy/
set -euo pipefail

PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
REPO="${ART_REPO:-myapp-local}"
[[ $REPO =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
ART_URL="http://localhost:18081/artifactory"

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

echo "Развернута версия: $(cat deploy/VERSION)"
~~~

~~~bash
./deploy.sh
(cd ../pro02-publish && ./publish.sh 1.1.1)
./deploy.sh
~~~

~~~text
Последняя версия: 1.1.0
Развернута версия: 1.1.0
Опубликовано: myapp-publish-local/myapp/1.1.1/myapp-1.1.1.tar.gz
SHA-256 совпадает: 5c8784705708e861c3bf870249e085e5479371019536fc6b18b7c7e0cc1a50d2
Последняя версия: 1.1.1
Развернута версия: 1.1.1
~~~

## Задание 4. Права пользователя developer

![Права Read и Deploy/Cache в разрешении myapp-dev](screenshots/04-final.png)

Рисунок 1. Права Read и Deploy/Cache в разрешении myapp-dev

~~~bash
cd .lab
echo test > test.txt
curl -q -sS -u "developer:$(cat developer)" -T test.txt \
  -w '\nHTTP %{http_code}\n' "$url/myapp-local/developer-test/test.txt"
cd ..
curl -q -sS -u "developer:$(cat .lab/developer)" -X DELETE \
  -w '\nHTTP %{http_code}\n' "$url/myapp-local/developer-test/test.txt"
api -X DELETE -o /dev/null -w 'admin HTTP %{http_code}\n' \
  "$url/myapp-local/developer-test/"
~~~

~~~text
PUT      HTTP 201
DELETE   HTTP 403
DELETE   admin HTTP 204
~~~

CI нужны чтение и публикация. Без права удаления и перезаписи ошибка в сборке или утечка учетных данных не уничтожит версии, нужные для отката.

## Задание 5. Передача пароля через окружение и .netrc

~~~bash
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
~~~

~~~bash
env -u ART_PASSWORD ./publish.sh 1.2.0
~~~

~~~text
./publish.sh: line 7: ART_PASSWORD: Задайте переменную ART_PASSWORD
exit=1
~~~

~~~bash
./publish.sh 1.2.0
~~~

~~~text
Опубликовано: myapp-publish-local/myapp/1.2.0/myapp-1.2.0.tar.gz
SHA-256 совпадает: 94705323e873fe60589267cda6939d6b57e235b58c84bf6ab34a427dd2ede92c
~~~

~~~bash
export HOME=$root/.lab
chmod 600 "$HOME/.netrc"
curl -q -nfsS "$url/api/repositories"
~~~

~~~text
[
  {"key": "example-repo-local", "description": "Example artifactory repository", "type": "LOCAL",
   "url": "http://localhost:18081/artifactory/example-repo-local",
   "packageType": "Generic"},
  {"key": "myapp-dev-local", "description": "", "type": "LOCAL",
   "url": "http://localhost:18081/artifactory/myapp-dev-local",
   "packageType": "Generic"},
  {"key": "myapp-local", "description": "", "type": "LOCAL",
   "url": "http://localhost:18081/artifactory/myapp-local",
   "packageType": "Generic"},
  {"key": "myapp-prod-local", "description": "", "type": "LOCAL",
   "url": "http://localhost:18081/artifactory/myapp-prod-local",
   "packageType": "Generic"},
  {"key": "myapp-publish-local", "description": "", "type": "LOCAL",
   "url": "http://localhost:18081/artifactory/myapp-publish-local",
   "packageType": "Generic"},
  {"key": "maven-central", "description": "", "type": "REMOTE",
   "url": "https://repo1.maven.org/maven2",
   "packageType": "Maven"},
  {"key": "myapp-all", "description": "", "type": "VIRTUAL",
   "url": "http://localhost:18081/artifactory/myapp-all",
   "packageType": "Maven"}
]
~~~

Для CI я выбрала бы секрет, который передается через переменную окружения только шагу публикации. Тогда на агенте не остается файла с паролем для следующих сборок.

## Задание 6. Кэш Maven Central

~~~bash
repo=maven-central
for ((j=1;j<=2;j++)); do
  time api -o /dev/null -w 'HTTP %{http_code}, %{time_total} s, %{size_download} bytes\n' \
    "$url/$repo/junit/junit/4.13.2/junit-4.13.2.jar"
done
~~~

~~~text
HTTP 200, 0.953920 s, 384581 bytes
HTTP 200, 0.007722 s, 384581 bytes
~~~

![Файл junit-4.13.2.jar в maven-central-cache](screenshots/06.png)

Рисунок 2. Файл junit-4.13.2.jar в maven-central-cache

Локальный репозиторий хранит загруженные в него файлы. Удаленный получает их из внешнего источника и сохраняет копии в кэше.

## Задание 7. Виртуальный репозиторий myapp-all

~~~bash
repo=myapp-all
api -o /dev/null -w 'HTTP %{http_code}, %{time_total} s, %{size_download} bytes\n' \
  "$url/$repo/junit/junit/4.13.2/junit-4.13.2.jar"
~~~

~~~text
HTTP 200, 0.310066 s, 384581 bytes
~~~

Для одного и того же пути Artifactory сначала проверяет local. Чтобы исключить подмену зависимости (dependency confusion), внутренние имена пакетов стоит исключить из поиска во внешних источниках, особенно при выборе версии по метаданным.

## Задание 8. Перенос версии 1.2.0 из dev в prod

![Локальные репозитории myapp-dev-local и myapp-prod-local](screenshots/08.png)

Рисунок 3. Локальные репозитории myapp-dev-local и myapp-prod-local

~~~bash
tar -czf myapp-1.2.0.tar.gz -C myapp .
path8=myapp/1.2.0/myapp-1.2.0.tar.gz
api -T myapp-1.2.0.tar.gz "$url/myapp-dev-local/$path8"
api -o promo.tar.gz "$url/myapp-dev-local/$path8"
api -T promo.tar.gz "$url/myapp-prod-local/$path8"
shasum -a 256 promo.tar.gz
~~~

~~~text
6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb  promo.tar.gz
myapp-dev-local 6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb
myapp-prod-local 6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb
~~~

При повторной сборке могут измениться зависимости или временные метки файлов. Совпадение SHA-256 подтверждает, что в prod попал тот же архив, который проверили в dev.

## Задание 9. Публикация, деплой и проверка версии

~~~bash
#!/usr/bin/env bash
# pipeline.sh — мини-CI/CD: публикация → деплой → проверка
# Использование: ./pipeline.sh <версия>
set -euo pipefail

VERSION="${1:?Использование: ./pipeline.sh <версия>}"

echo "=== Этап 1: публикация $VERSION ==="
cd ../pro02-publish
[[ $(cat myapp/VERSION) == "$VERSION" ]] || { echo "Нет исходников версии $VERSION" >&2; exit 1; }
./publish.sh "$VERSION"

echo "=== Этап 2: деплой ==="
cd ../pro03-deploy
./deploy.sh

echo "=== Этап 3: проверка ==="
ACTUAL=$(cat ../pro03-deploy/deploy/VERSION)
if [[ "$ACTUAL" == "$VERSION" ]]; then
  echo "OK: в продуктиве версия $ACTUAL"
else
  echo "ПРОВАЛ: просили $VERSION, а развернулась $ACTUAL" >&2
  exit 1
fi
~~~

~~~bash
./pipeline.sh 1.3.0
~~~

~~~text
=== Этап 1: публикация 1.3.0 ===
Опубликовано: myapp-publish-local/myapp/1.3.0/myapp-1.3.0.tar.gz
SHA-256 совпадает: 9aa573e6d34072ffc671dd8b3038e07250abc8138263f662776ee0a7e0c7ee48
=== Этап 2: деплой ===
Последняя версия: 1.3.0
Развернута версия: 1.3.0
=== Этап 3: проверка ===
OK: в продуктиве версия 1.3.0
~~~

~~~bash
./pipeline.sh 9.9.9
~~~

~~~text
=== Этап 1: публикация 9.9.9 ===
Нет исходников версии 9.9.9
exit=1
~~~

## Задание 10. GitHub Actions. Файл publish.yml

~~~yaml
name: publish
on:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  build-and-publish:
    runs-on: ${{ vars.ART_RUNNER || 'ubuntu-latest' }}
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - name: Подготовить приложение
        run: |
          mkdir myapp
          echo "print('hello from CI')" > myapp/main.py
          echo "$GITHUB_RUN_NUMBER" > myapp/VERSION
      - name: Упаковать артефакт
        run: tar -czf "myapp-$GITHUB_RUN_NUMBER.tar.gz" -C myapp .
      - name: Проверить архив
        run: |
          file="myapp-$GITHUB_RUN_NUMBER.tar.gz"
          tar -tzf "$file"
          test "$(tar -xOzf "$file" ./VERSION)" = "$GITHUB_RUN_NUMBER"
          test "$(tar -xOzf "$file" ./main.py)" = "print('hello from CI')"
      - name: Отметить отсутствие стенда
        if: vars.ART_RUNNER == ''
        run: echo "::notice::Сборка проверена. Публикация пропущена до подключения изолированного агента."
      - name: Опубликовать в Artifactory
        if: vars.ART_RUNNER != ''
        env:
          ART_USER: ${{ secrets.ART_USER }}
          ART_PASSWORD: ${{ secrets.ART_PASSWORD }}
          ART_URL: ${{ secrets.ART_URL }}
        run: |
          set -euo pipefail
          : "${ART_USER:?}" "${ART_PASSWORD:?}" "${ART_URL:?}"
          file="myapp-$GITHUB_RUN_NUMBER.tar.gz"
          CODE=$(curl -sS -o /dev/null -w "%{http_code}" \
            -u "$ART_USER:$ART_PASSWORD" -T "$file" \
            "$ART_URL/myapp-local/myapp/$GITHUB_RUN_NUMBER/$file")
          if [ "$CODE" != "201" ]; then
            echo "Публикация не удалась, HTTP $CODE"
            exit 1
          fi
          echo "Опубликовано, HTTP $CODE"
~~~

Запуски № 50668226849 и № 50668340007 завершились успешно (success). Оба раза агент собрал архив и проверил main.py и VERSION. Публикация пропущена (skipped). Общего стенда нет, а localhost облачного агента указывает на сам агент.

В CI сборка запускается по push для конкретного коммита в заданном окружении. На ноутбуке результат может зависеть от локальных файлов и установленных версий программ.
