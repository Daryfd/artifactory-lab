# Фадеева_Дарья_Artifactory_ДЗ2

Лабораторная работа по DevOps · 2026

Выполнила Фадеева Дарья

## Цель работы

Автоматизировать выпуск и развёртывание приложения, проверить права и перенос между средами.

## Окружение

Я использовала macOS ARM64, Docker Desktop 4.99, Compose 5.7, PostgreSQL 16 и JFrog Artifactory OSS. Для изоляции выбрала новые тома и порты 18081 и 18082 на 127.0.0.1.

## 1. Retention: чистка старых версий

Скрипт retention, список 1.0.3 и 1.0.4.

Я опубликовала версии до 1.0.4. Отдельно удалила тестовую папку 1.0.1-checked из task14 и запустила ./cleanup.sh --apply. Число удаляемых версий вычислила как total − KEEP, поскольку macOS не поддерживает head -n -2.

Код из pro01-cleanup/cleanup.sh

~~~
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

Журнал 01-1.0.2.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.2/myapp-1.0.2.tar.gz",
  "created" : "2026-12-20T18:53:51.931Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.2/myapp-1.0.2.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "219",
  "checksums" : {
    "sha1" : "46f54b3a81c32e0be8751202ea40880a5dc4bcb9",
    "md5" : "1b2eba70141004d3518a9714cfa68438",
    "sha256" : "40fea157d9aef1429c031152ec0938191c3137654cba20fad7870bca2063c5c6"
  },
  "originalChecksums" : {
    "sha256" : "40fea157d9aef1429c031152ec0938191c3137654cba20fad7870bca2063c5c6"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.2/myapp-1.0.2.tar.gz"
}
~~~

Журнал 01-1.0.3.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.3/myapp-1.0.3.tar.gz",
  "created" : "2026-12-20T18:53:52.001Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.3/myapp-1.0.3.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "220",
  "checksums" : {
    "sha1" : "7b6b8e2e58ca2a4b291af9519ff41bb43ed6930f",
    "md5" : "c4b91fea8dea36dc5b4ac86328caae78",
    "sha256" : "571ee0edf3e9aa748c5e86b3ef5ded19578b5c72623f18c5c5719926bb8161ea"
  },
  "originalChecksums" : {
    "sha256" : "571ee0edf3e9aa748c5e86b3ef5ded19578b5c72623f18c5c5719926bb8161ea"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.3/myapp-1.0.3.tar.gz"
}
~~~

Журнал 01-1.0.4.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.4/myapp-1.0.4.tar.gz",
  "created" : "2026-12-20T18:53:52.040Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.4/myapp-1.0.4.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "219",
  "checksums" : {
    "sha1" : "7ddb1cd2ef4ce44e514806a41d564a92126f66bc",
    "md5" : "7b53fe4a4ad7b89a5a3dff76a00e2b30",
    "sha256" : "d206a073798d6ce0fe5624e31d3d445119fbf0fb05fc8d90d79e3f9777ca0a5e"
  },
  "originalChecksums" : {
    "sha256" : "d206a073798d6ce0fe5624e31d3d445119fbf0fb05fc8d90d79e3f9777ca0a5e"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.4/myapp-1.0.4.tar.gz"
}
~~~

Журнал 01-after.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp",
  "created" : "2026-12-20T18:49:30.918Z",
  "createdBy" : "admin",
  "lastModified" : "2026-12-20T18:49:30.918Z",
  "modifiedBy" : "admin",
  "lastUpdated" : "2026-12-20T18:49:30.918Z",
  "children" : [ {
    "uri" : "/1.0.3",
    "folder" : true
  }, {
    "uri" : "/1.0.4",
    "folder" : true
  } ],
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp"
}
~~~

Журнал 01-before.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp",
  "created" : "2026-12-20T18:49:30.918Z",
  "createdBy" : "admin",
  "lastModified" : "2026-12-20T18:49:30.918Z",
  "modifiedBy" : "admin",
  "lastUpdated" : "2026-12-20T18:49:30.918Z",
  "children" : [ {
    "uri" : "/1.0.0",
    "folder" : true
  }, {
    "uri" : "/1.0.1",
    "folder" : true
  }, {
    "uri" : "/1.0.1-checked",
    "folder" : true
  }, {
    "uri" : "/1.0.2",
    "folder" : true
  }, {
    "uri" : "/1.0.3",
    "folder" : true
  }, {
    "uri" : "/1.0.4",
    "folder" : true
  } ],
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp"
}
~~~

Журнал 01-cleanup.txt

~~~
1.0.1-checked HTTP 204
Найдено версий: 5, оставляем последние 2
Удалено: 1.0.0
Удалено: 1.0.1
Удалено: 1.0.2
    "uri" : "/1.0.3",
    "uri" : "/1.0.4",
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp"
~~~

Журнал 01-preview.txt

~~~
Найдено версий: 5, оставляем последние 2
К удалению: 1.0.0
К удалению: 1.0.1
К удалению: 1.0.2
~~~

## 2. publish.sh — настоящий скрипт публикации

Скрипт, публикация 1.1.0 и ошибка авторизации.

Для заданий 2, 3, 5 и 9 я создала через UI отдельный Generic-репозиторий и задала ART_REPO=myapp-publish-local. Это сохранило исходный набор версий для retention. Я запустила ./publish.sh 1.1.0 и сравнила SHA-256 после обратного скачивания. С неверным паролем скрипт завершился с кодом 1.

Код из pro02-publish/publish.sh

~~~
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

Журнал 02-negative.txt

~~~
Ошибка публикации: HTTP 401
exit=1
~~~

Журнал 02.txt

~~~
Опубликовано: myapp-publish-local/myapp/1.1.0/myapp-1.1.0.tar.gz
SHA-256 совпадает: e7a8c6e5a018ec790c6afe9d76d1fee80d644c22d838f1de8dd4e06cf16b01d7
~~~

## 3. deploy.sh — скрипт деплоя

Скрипт, два деплоя с обновлением.

Я запустила ./deploy.sh до и после публикации 1.1.1. Версию проверила по deploy/VERSION.

Код из pro03-deploy/deploy.sh

~~~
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

echo "Развёрнута версия: $(cat deploy/VERSION)"
~~~

Журнал 03.txt

~~~
Последняя версия: 1.1.0
Развёрнута версия: 1.1.0
Опубликовано: myapp-publish-local/myapp/1.1.1/myapp-1.1.1.tar.gz
SHA-256 совпадает: 5c8784705708e861c3bf870249e085e5479371019536fc6b18b7c7e0cc1a50d2
Последняя версия: 1.1.1
Развёрнута версия: 1.1.1
~~~

## 4. Права доступа

Права developer, 201 и 403, объяснение.

В интерфейсе я назначила developer права Read и Deploy/Cache. Загрузка файла вернула 201, попытка удаления от developer — 403. После проверки я удалила тестовый каталог от admin и получила 204.

Я бы ограничила CI чтением и публикацией. Тогда при ошибке сборки или утечке учётных данных сохранятся старые версии для отката.

Журнал 04-DELETE.txt

~~~
{
  "errors" : [ {
    "status" : 403,
    "message" : "Artifact deletion error: Not enough permissions to delete/overwrite all artifacts under 'myapp-local/developer-test/test.txt' (user: 'developer' needs DELETE permission)."
  } ]
}
HTTP 403
~~~

Журнал 04-PUT.txt

~~~
{
  "repo" : "myapp-local",
  "path" : "/developer-test/test.txt",
  "created" : "2026-12-20T19:02:27.530Z",
  "createdBy" : "developer",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/developer-test/test.txt",
  "mimeType" : "text/plain",
  "size" : "5",
  "checksums" : {
    "sha1" : "4e1243bd22c66e76c2ba9eddc1f91394e57f9f83",
    "md5" : "d8e8fca2dc0f896fd7cb4cb0031ba249",
    "sha256" : "f2ca1bb6c7e907d06dafe4687e579fce76b37e4e93b7605022da52e6ccc26fd2"
  },
  "originalChecksums" : {
    "sha256" : "f2ca1bb6c7e907d06dafe4687e579fce76b37e4e93b7605022da52e6ccc26fd2"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/developer-test/test.txt"
}
HTTP 201
~~~

Журнал 04-admin.txt

~~~
admin HTTP 204
~~~

![Рисунок 4. Права developer, 201 и 403, объяснение](screenshots/04-final.png)

## 5. Секреты: убираем пароль из скриптов

ART_PASSWORD, отказ без переменной, curl -n, выбор для CI.

Я проверила ./publish.sh 1.2.0 с ART_PASSWORD и без неё. Для curl -n я использовала отдельный HOME внутри проекта с правами 600 на .netrc.

Я выбрала бы секрет CI, переданный через переменную только шагу публикации. Постоянный файл на агенте может остаться доступным следующей сборке.

Журнал 05-negative.txt

~~~
./publish.sh: line 7: ART_PASSWORD: Задайте переменную ART_PASSWORD
exit=1
~~~

Журнал 05-netrc.json

~~~
[ {
  "key" : "example-repo-local",
  "description" : "Example artifactory repository",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/example-repo-local",
  "packageType" : "Generic"
}, {
  "key" : "myapp-dev-local",
  "description" : "",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/myapp-dev-local",
  "packageType" : "Generic"
}, {
  "key" : "myapp-local",
  "description" : "",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/myapp-local",
  "packageType" : "Generic"
}, {
  "key" : "myapp-prod-local",
  "description" : "",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/myapp-prod-local",
  "packageType" : "Generic"
}, {
  "key" : "myapp-publish-local",
  "description" : "",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/myapp-publish-local",
  "packageType" : "Generic"
}, {
  "key" : "maven-central",
  "description" : "",
  "type" : "REMOTE",
  "url" : "https://repo1.maven.org/maven2",
  "packageType" : "Maven"
}, {
  "key" : "myapp-all",
  "description" : "",
  "type" : "VIRTUAL",
  "url" : "http://localhost:18081/artifactory/myapp-all",
  "packageType" : "Maven"
} ]
~~~

Журнал 05.txt

~~~
Опубликовано: myapp-publish-local/myapp/1.2.0/myapp-1.2.0.tar.gz
SHA-256 совпадает: 94705323e873fe60589267cda6939d6b57e235b58c84bf6ab34a427dd2ede92c
~~~

## 6. Remote-репозиторий: кэш для внешнего мира

Два времени JUnit, снимок кэша, отличие remote.

Я создала Maven remote для Maven Central и дважды выполнила time curl для junit/junit/4.13.2/junit-4.13.2.jar. Затем проверила дерево кэша.

В local я размещаю собственные файлы. Remote запрашивает их у внешнего источника и кэширует. Одного сравнения времени недостаточно для доказательства кэширования.

Журнал 06.txt

~~~
HTTP 200, 0.953920 s, 384581 bytes

real	0m0.973s
user	0m0.003s
sys	0m0.005s
HTTP 200, 0.007722 s, 384581 bytes

real	0m0.033s
user	0m0.005s
sys	0m0.006s
~~~

![Рисунок 6. Два времени JUnit, снимок кэша, отличие remote](screenshots/06.png)

## 7. Virtual-репозиторий: один URL поверх всего

myapp-all, код GET, dependency confusion.

Я добавила maven-central в виртуальный Maven-репозиторий myapp-all и проверила GET того же JAR через виртуальный адрес.

При совпадении пути важен приоритет источников. Для фиксированного пути сначала проверяется local. Для защиты от dependency confusion я бы исключила внутренние пространства имён из внешних источников. При выборе версии по метаданным одного порядка может быть недостаточно.

Журнал 07.txt

~~~
HTTP 200, 0.310066 s, 384581 bytes

real	0m0.328s
user	0m0.003s
sys	0m0.005s
~~~

## 8. Promotion: из dev в прод

Dev и prod 1.2.0, суммы, риск пересборки.

Я опубликовала 1.2.0 в dev, скачала в promo.tar.gz и загрузила этот же файл в prod. Сравнила shasum -a 256 с обоими ответами.

Пересборка может изменить зависимости и временные метки. В prod нужно перенести проверенные байты из dev и сравнить SHA-256.

Журнал 08-dev.json

~~~
{
  "repo" : "myapp-dev-local",
  "path" : "/myapp/1.2.0/myapp-1.2.0.tar.gz",
  "created" : "2026-12-20T19:05:30.983Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-dev-local/myapp/1.2.0/myapp-1.2.0.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "220",
  "checksums" : {
    "sha1" : "3b90c1f4b770e01ee5f1bc6788667d5093332b50",
    "md5" : "396762388009b8ab7a81c0874e37b31c",
    "sha256" : "6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb"
  },
  "originalChecksums" : {
    "sha256" : "6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-dev-local/myapp/1.2.0/myapp-1.2.0.tar.gz"
}
~~~

Журнал 08-prod.json

~~~
{
  "repo" : "myapp-prod-local",
  "path" : "/myapp/1.2.0/myapp-1.2.0.tar.gz",
  "created" : "2026-12-20T19:05:31.060Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-prod-local/myapp/1.2.0/myapp-1.2.0.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "220",
  "checksums" : {
    "sha1" : "3b90c1f4b770e01ee5f1bc6788667d5093332b50",
    "md5" : "396762388009b8ab7a81c0874e37b31c",
    "sha256" : "6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb"
  },
  "originalChecksums" : {
    "sha256" : "6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-prod-local/myapp/1.2.0/myapp-1.2.0.tar.gz"
}
~~~

Журнал 08.txt

~~~
6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb  promo.tar.gz
myapp-dev-local 6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb
myapp-prod-local 6d103137871f61472ed5afad483edf3291d6d1a91d6db214cd3f8504cdf8b1eb
~~~

![Рисунок 8. Dev и prod 1.2.0, суммы, риск пересборки](screenshots/08.png)

## 9. pipeline.sh — собираем мини-CI/CD

Скрипт, успех 1.3.0 и отказ 9.9.9.

Я запустила ./pipeline.sh 1.3.0. Перед публикацией скрипт сверяет запрошенную версию с VERSION, поэтому для 9.9.9 он останавливается до загрузки.

Код из pro09-pipeline/pipeline.sh

~~~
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

Журнал 09-negative.txt

~~~
=== Этап 1: публикация 9.9.9 ===
Нет исходников версии 9.9.9
exit=1
~~~

Журнал 09.txt

~~~
=== Этап 1: публикация 1.3.0 ===
Опубликовано: myapp-publish-local/myapp/1.3.0/myapp-1.3.0.tar.gz
SHA-256 совпадает: 9aa573e6d34072ffc671dd8b3038e07250abc8138263f662776ee0a7e0c7ee48
=== Этап 2: деплой ===
Последняя версия: 1.3.0
Развёрнута версия: 1.3.0
=== Этап 3: проверка ===
OK: в продуктиве версия 1.3.0
~~~

## 10. Настоящий CI: GitHub Actions

publish.yml, отличие CI по README.

В GitHub-hosted режиме workflow проверяет архив и явно пропускает публикацию. Для публикации предусмотрела переменную ART_RUNNER с меткой изолированного агента и три секрета из задания. Я заполнила publish.yml и локально проверила синтаксис, подготовку приложения и упаковку. После push в main я проверила [запуск GitHub Actions № 50668226849](https://github.com/Daryfd/artifactory-lab/actions/runs/50668226849). Агент успешно собрал архив и проверил VERSION и main.py. Шаг загрузки в Artifactory пропущен (skipped), так как локальный стенд недоступен облачному агенту.

Код из pro10-ci/publish.yml

~~~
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

На ноутбуке результат зависит от локальных файлов и установленных утилит. CI выполняет описанные в Git шаги и сохраняет журнал конкретного коммита. Для воспроизводимости я бы закрепила версии инструментов. Localhost на агенте указывает на сам агент. Для запуска нужен доступный ему закрытый стенд.

Журнал 10-actions.json

~~~
{"conclusion":"success","event":"push","headSha":"7832566ad3e203855874ea0ff978156b8379d7f9","steps":[{"conclusion":"success","name":"Set up job"},{"conclusion":"success","name":"Run actions/checkout@v4"},{"conclusion":"success","name":"Подготовить приложение"},{"conclusion":"success","name":"Упаковать артефакт"},{"conclusion":"success","name":"Проверить архив"},{"conclusion":"success","name":"Отметить отсутствие стенда"},{"conclusion":"skipped","name":"Опубликовать в Artifactory"},{"conclusion":"success","name":"Post Run actions/checkout@v4"},{"conclusion":"success","name":"Complete job"}],"url":"https://github.com/Daryfd/artifactory-lab/actions/runs/50668226849"}
~~~

Журнал 10-local.txt

~~~
./
./VERSION
./main.py
~~~

Журнал 10-verify.txt

~~~
./
./VERSION
./main.py
VERSION и main.py совпадают
~~~

## Заключение

Подтвердила выполнение 10 из 10 заданий. Подробную сверку привела в progress.md.
