# Лабораторная работа по JFrog Artifactory

Домашнее задание № 1. Базовый уровень

Выполнила Фадеева Дарья

2026

## Задание 1. Запуск стенда

~~~bash
docker compose up -d
docker compose ps
~~~

~~~text
NAME IMAGE COMMAND SERVICE CREATED STATUS PORTS
daryfd-artifactory releases-docker.jfrog.io/jfrog/artifactory-oss:latest "/usr/local/bin/fips…" artifactory 1 second ago Up Less than a second (health: starting) 127.0.0.1:18081->8081/tcp, 127.0.0.1:18082->8082/tcp
daryfd-artifactory-postgres postgres:16-alpine "docker-entrypoint.s…" postgres 27 seconds ago Up 27 seconds (healthy) 5432/tcp
~~~

## Задание 2. Готовность Artifactory

~~~bash
curl -fsS -w '\nHTTP %{http_code}\n' localhost:18082/router/api/v1/system/health
curl -sS -o /dev/null -w 'UI %{http_code}\n' localhost:18082/ui/
~~~

~~~text
{"router":{"node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK",
   "required_service_types":
   ["jfrt", "jfac", "jfmd", "jffe", "jfob", "jfcfg", "jfevt", "jftpl", "jfbus"]},
 "services":[
  {"service_id": "jfac@01maabgxg4qmdr0ta0ssts0gh2",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jfbus@01maabg6n30s9p17yn800y0n26",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jfcfg@01maabgxg4qmdr0ta0ssts0gh2",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jfevt@01maabgxg4qmdr0ta0ssts0gh2",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jffe@01maabgxg4qmdr0ta0ssts0gh2",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jfmd@01maabgrgczbqrz4n4ak0k5vc3",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jfob@01maabg6n30s9p17yn800y0n26",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jfrt@01maabhv0n4j7309rchw631pee",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"},
  {"service_id": "jftpl@0000",
   "node_id": "3e89be68d412",
   "state": "HEALTHY", "message": "OK"}
 ]}
HTTP 200
UI 200
~~~

## Задание 3. Вход и смена пароля администратора

![Завершение первичной настройки](screenshots/03.png)

Рисунок 1. Завершение первичной настройки

![Главная страница после входа под admin](screenshots/03-main.png)

Рисунок 2. Главная страница после входа под admin

## Задание 4. Создание локального репозитория

![Репозиторий myapp-local в списке локальных репозиториев](screenshots/04.png)

Рисунок 3. Репозиторий myapp-local в списке локальных репозиториев

## Задание 5. Список репозиториев через API

~~~bash
url=http://localhost:18081/artifactory
api(){ curl -q -fsS --max-time 90 -u "admin:$ART_PASSWORD" "$@"; }
api "$url/api/repositories"
~~~

~~~text
[
  {
    "key": "example-repo-local",
    "description": "Example artifactory repository",
    "type": "LOCAL",
    "url": "http://localhost:18081/artifactory/example-repo-local",
    "packageType": "Generic"
  },
  {
    "key": "myapp-local",
    "description": "",
    "type": "LOCAL",
    "url": "http://localhost:18081/artifactory/myapp-local",
    "packageType": "Generic"
  }
]
~~~

## Задание 6. Сборка архива myapp 1.0.0

~~~bash
mkdir myapp
echo "print('hello from myapp')" > myapp/main.py
echo 1.0.0 > myapp/VERSION
tar -czf myapp-1.0.0.tar.gz -C myapp .
tar -tzf myapp-1.0.0.tar.gz
~~~

~~~text
./
./VERSION
./main.py
~~~

## Задание 7. Публикация архива

~~~bash
#!/usr/bin/env bash
set -euo pipefail
# upload.sh — публикация готового архива в Artifactory
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
VERSION="1.0.0"

curl -fsS -u "admin:$PASSWORD" -T myapp-$VERSION.tar.gz \
  http://localhost:18081/artifactory/myapp-local/myapp/$VERSION/myapp-$VERSION.tar.gz
~~~

~~~bash
cp ../task06-build-app/myapp-1.0.0.tar.gz .
./upload.sh
~~~

~~~text
{
  "repo": "myapp-local",
  "path": "/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "created": "2026-12-20T18:49:30.890Z",
  "createdBy": "admin",
  "downloadUri": "http://localhost:18081/artifactory/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "mimeType": "application/x-gzip",
  "size": "210",
  "checksums": {
    "sha1": "aa2bfca6ecf311d6f384f9107a6933fdd338fbac",
    "md5": "acf71d8f72112290dd150530bee2ff03",
    "sha256": "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "originalChecksums": {
    "sha256": "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "uri": "http://localhost:18081/artifactory/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz"
}
~~~

## Задание 8. Контрольные суммы в интерфейсе

![Панель Checksums для myapp-1.0.0.tar.gz](screenshots/08.png)

Рисунок 4. Панель Checksums для myapp-1.0.0.tar.gz

## Задание 9. Скачивание архива

~~~bash
file=myapp-1.0.0.tar.gz
path0=myapp-local/myapp/1.0.0/$file
api -O "$url/$path0"
ls -la "$file"
~~~

~~~text
-rw-r--r--  1 daryafadeeva  staff  210 Dec 20 21:50 myapp-1.0.0.tar.gz
~~~

## Задание 10. Проверка целостности по SHA-256

~~~bash
shasum -a 256 "$file"
api "$url/api/storage/$path0" | jq -er .checksums.sha256
echo "кусок мусора" >> "$file"
shasum -a 256 "$file"
api -O "$url/$path0"
shasum -a 256 "$file"
~~~

~~~text
local 78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
API   78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
После подмены
df96b515f18357481009cf3a8234fcbe82a5459fa1635af526b838fc453f3b0e
После повторной загрузки
78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
~~~

## Задание 11. Выпуск версии 1.0.1

~~~bash
echo "print('hello from myapp v1.0.1')" > myapp/main.py
echo 1.0.1 > myapp/VERSION
tar -czf myapp-1.0.1.tar.gz -C myapp .
api -T myapp-1.0.1.tar.gz "$url/myapp-local/myapp/1.0.1/myapp-1.0.1.tar.gz"
~~~

![Версии 1.0.0 и 1.0.1 в дереве myapp-local](screenshots/11.png)

Рисунок 5. Версии 1.0.0 и 1.0.1 в дереве myapp-local

## Задание 12. Паспорт артефакта

~~~bash
api "$url/api/storage/$path0"
~~~

~~~text
{
  "repo": "myapp-local",
  "path": "/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "created": "2026-12-20T18:49:30.890Z",
  "createdBy": "admin",
  "lastModified": "2026-12-20T18:49:30.890Z",
  "modifiedBy": "admin",
  "lastUpdated": "2026-12-20T18:49:30.925Z",
  "downloadUri": "http://localhost:18081/artifactory/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "mimeType": "application/x-gzip",
  "size": "210",
  "checksums": {
    "sha1": "aa2bfca6ecf311d6f384f9107a6933fdd338fbac",
    "md5": "acf71d8f72112290dd150530bee2ff03",
    "sha256": "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "originalChecksums": {
    "sha256": "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "uri": "http://localhost:18081/artifactory/api/storage/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz"
}
~~~

## Задание 13. Извлечение SHA-256 из JSON

~~~bash
#!/usr/bin/env bash
set -euo pipefail
# info.sh — выводит контрольную сумму артефакта
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"

curl -fsS -u "admin:$PASSWORD" \
  http://localhost:18081/artifactory/api/storage/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz \
  | grep "sha256" | sed -n '1p' | cut -d'"' -f4
~~~

~~~text
78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
~~~

## Задание 14. Проверка суммы при загрузке

~~~bash
#!/usr/bin/env bash
set -euo pipefail
# checked-upload.sh — загрузка с проверкой контрольной суммы на приеме
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
SUM=${SUM:-$(shasum -a 256 myapp-1.0.1.tar.gz | cut -d' ' -f1)}

curl --fail-with-body -sS -u "admin:$PASSWORD" \
  -H "X-Checksum-Sha256:$SUM" \
  -T myapp-1.0.1.tar.gz \
  -w "\nHTTP-код: %{http_code}\n" \
  http://localhost:18081/artifactory/myapp-local/myapp/1.0.1-checked/myapp-1.0.1.tar.gz
~~~

~~~bash
./checked-upload.sh
SUM=0000 ./checked-upload.sh
~~~

~~~text
SHA-256   3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4
HTTP-код: 201
HTTP-код: 409
~~~

После отказа в замене в каталоге 1.0.1-checked остался архив с исходной суммой.

## Задание 15. Поиск версии 1.0.0 через AQL

~~~bash
q='items.find({"repo":"myapp-local","path":{"$match":"myapp/1.0.0*"}})'
api -H "Content-Type: text/plain" -d "$q" "$url/api/search/aql"
~~~

По имени нашлись три файла, по пути версии 1.0.0 — один.

~~~text
myapp/1.0.0/myapp-1.0.0.tar.gz
~~~
