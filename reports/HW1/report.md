# Фадеева_Дарья_Artifactory_ДЗ1

Лабораторная работа по DevOps · 2026

Выполнила Фадеева Дарья

## Цель работы

Освоить публикацию версий, поиск и проверку целостности архивов.

## Окружение

Я использовала macOS ARM64, Docker Desktop 4.99, Compose 5.7, PostgreSQL 16 и JFrog Artifactory OSS. Для изоляции выбрала новые тома и порты 18081 и 18082 на 127.0.0.1.

## 1. Запуск стенда

Compose, оба сервиса Up.

Я запустила docker compose up -d и проверила docker compose ps. Оба контейнера перешли в Up. Параметры JF_SHARED_DATABASE связывают приложение с PostgreSQL по имени сервиса postgres.

Журнал 01-restart.txt

~~~
NAME                          IMAGE                                                   COMMAND                  SERVICE       CREATED         STATUS                                     PORTS
daryfd-artifactory            releases-docker.jfrog.io/jfrog/artifactory-oss:latest   "/usr/local/bin/fips…"   artifactory   4 seconds ago   Up Less than a second (health: starting)   127.0.0.1:18081->8081/tcp, 127.0.0.1:18082->8082/tcp
daryfd-artifactory-postgres   postgres:16-alpine                                      "docker-entrypoint.s…"   postgres      8 minutes ago   Up 8 minutes (healthy)                     5432/tcp
~~~

Журнал 01.txt

~~~
NAME                          IMAGE                                                   COMMAND                  SERVICE       CREATED          STATUS                                     PORTS
daryfd-artifactory            releases-docker.jfrog.io/jfrog/artifactory-oss:latest   "/usr/local/bin/fips…"   artifactory   1 second ago     Up Less than a second (health: starting)   127.0.0.1:18081->8081/tcp, 127.0.0.1:18082->8082/tcp
daryfd-artifactory-postgres   postgres:16-alpine                                      "docker-entrypoint.s…"   postgres      27 seconds ago   Up 27 seconds (healthy)                    5432/tcp
~~~

## 2. Ожидание готовности

JSON health и UI 200.

Я запросила curl -sS -w "%{http_code}" http://localhost:18082/router/api/v1/system/health и отдельно проверила /ui/. Оба запроса вернули 200. В момент проверки маршрутизатор и девять сервисов были готовы.

Журнал 02.txt

~~~
{
	"router": {
		"node_id": "3e89be68d412",
		"state": "HEALTHY",
		"message": "OK",
		"required_service_types": [
			"jfrt",
			"jfac",
			"jfmd",
			"jffe",
			"jfob",
			"jfcfg",
			"jfevt",
			"jftpl",
			"jfbus"
		]
	},
	"services": [
		{
			"service_id": "jfac@01maabgxg4qmdr0ta0ssts0gh2",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jfbus@01maabg6n30s9p17yn800y0n26",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jfcfg@01maabgxg4qmdr0ta0ssts0gh2",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jfevt@01maabgxg4qmdr0ta0ssts0gh2",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jffe@01maabgxg4qmdr0ta0ssts0gh2",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jfmd@01maabgrgczbqrz4n4ak0k5vc3",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jfob@01maabg6n30s9p17yn800y0n26",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jfrt@01maabhv0n4j7309rchw631pee",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		},
		{
			"service_id": "jftpl@0000",
			"node_id": "3e89be68d412",
			"state": "HEALTHY",
			"message": "OK"
		}
	]
}
HTTP 200
UI 200
~~~

## 3. Вход в интерфейс и смена пароля

Смена пароля, снимок главной страницы.

Я вошла под admin, сменила пароль через Get Started и пропустила необязательные настройки. На снимке виден главный экран OSS.

![Рисунок 3. Смена пароля, снимок главной страницы](screenshots/03-main.png)

![Рисунок 3. Смена пароля, снимок главной страницы](screenshots/03.png)

## 4. Создание репозитория в интерфейсе

Generic myapp-local, снимок списка.

В Administration я создала локальный Generic-репозиторий myapp-local и проверила строку в списке.

![Рисунок 4. Generic myapp-local, снимок списка](screenshots/04.png)

## 5. Список репозиториев через API

JSON api/repositories.

Я запросила GET /artifactory/api/repositories. Поля key, type и packageType подтверждают имя, локальное хранение и формат Generic.

Журнал 05.json

~~~
[ {
  "key" : "example-repo-local",
  "description" : "Example artifactory repository",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/example-repo-local",
  "packageType" : "Generic"
}, {
  "key" : "myapp-local",
  "description" : "",
  "type" : "LOCAL",
  "url" : "http://localhost:18081/artifactory/myapp-local",
  "packageType" : "Generic"
} ]
~~~

## 6. Собираем «приложение» и архив

Архив 1.0.0, tar -tzf.

Я создала main.py и VERSION, выполнила tar -czf myapp-1.0.0.tar.gz -C myapp . и проверила архив командой tar -tzf myapp-1.0.0.tar.gz. В архив вошли оба файла.

Журнал 06.txt

~~~
-rw-r--r--  1 daryafadeeva  staff  210 Dec 20 21:29 myapp-1.0.0.tar.gz
./
./VERSION
./main.py
~~~

## 7. Публикация артефакта

PUT 1.0.0, JSON.

Я скопировала архив в task07-upload и запустила ./upload.sh. Из ответа PUT сохранила путь и вычисленные сервером суммы.

Код из task07-upload/upload.sh

~~~
#!/usr/bin/env bash
set -euo pipefail
# upload.sh — публикация готового архива в Artifactory
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
VERSION="1.0.0"

curl -fsS -u "admin:$PASSWORD" -T myapp-$VERSION.tar.gz \
  http://localhost:18081/artifactory/myapp-local/myapp/$VERSION/myapp-$VERSION.tar.gz
~~~

Журнал 07.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "created" : "2026-12-20T18:49:30.890Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "210",
  "checksums" : {
    "sha1" : "aa2bfca6ecf311d6f384f9107a6933fdd338fbac",
    "md5" : "acf71d8f72112290dd150530bee2ff03",
    "sha256" : "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "originalChecksums" : {
    "sha256" : "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz"
}
~~~

## 8. Находим артефакт в интерфейсе

Снимок Checksums, сверка API.

В дереве Artifacts я открыла архив 1.0.0 и сверила SHA-256 с ответом PUT.

![Рисунок 8. Снимок Checksums, сверка API](screenshots/08.png)

## 9. Скачивание артефакта

GET, ls -la.

Я скачала архив через curl -O и проверила имя и размер командой ls -la myapp-1.0.0.tar.gz.

Журнал 09.txt

~~~
-rw-r--r--  1 daryafadeeva  staff  210 Dec 20 21:50 myapp-1.0.0.tar.gz
~~~

## 10. Проверка целостности (sha256)

Две суммы, подмена и восстановление.

Я сравнила shasum -a 256 с checksums.sha256. После добавления строки сумма изменилась. Я скачала архив заново и проверила совпадение через cmp.

Журнал 10.txt

~~~
local 78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
API   78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
df96b515f18357481009cf3a8234fcbe82a5459fa1635af526b838fc453f3b0e  myapp-1.0.0.tar.gz
78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73  myapp-1.0.0.tar.gz
~~~

## 11. Выпуск новой версии

Снимок дерева 1.0.0 и 1.0.1, сравнение.

Я изменила main.py и VERSION, упаковала 1.0.1 и загрузила через curl -T. В дереве проверила обе версии с разными суммами.

Журнал 11.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.1/myapp-1.0.1.tar.gz",
  "created" : "2026-12-20T18:50:48.014Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.1/myapp-1.0.1.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "219",
  "checksums" : {
    "sha1" : "e8267f1be20c3c00796b44a73c6f97a34d567cc0",
    "md5" : "4da3f358812de107d7b8aa774bdb94b0",
    "sha256" : "3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4"
  },
  "originalChecksums" : {
    "sha256" : "3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.1/myapp-1.0.1.tar.gz"
}
~~~

![Рисунок 11. Снимок дерева 1.0.0 и 1.0.1, сравнение](screenshots/11.png)

## 12. Паспорт артефакта

JSON файла и children.

Я запросила GET /artifactory/api/storage/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz. Поля size, createdBy и created дают размер, автора и время, downloadUri указывает адрес скачивания. Для каталога я получила children.

Журнал 12-folder.json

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
  } ],
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp"
}
~~~

Журнал 12.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "created" : "2026-12-20T18:49:30.890Z",
  "createdBy" : "admin",
  "lastModified" : "2026-12-20T18:49:30.890Z",
  "modifiedBy" : "admin",
  "lastUpdated" : "2026-12-20T18:49:30.925Z",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "210",
  "checksums" : {
    "sha1" : "aa2bfca6ecf311d6f384f9107a6933fdd338fbac",
    "md5" : "acf71d8f72112290dd150530bee2ff03",
    "sha256" : "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "originalChecksums" : {
    "sha256" : "78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73"
  },
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz"
}
~~~

## 13. Конвейер: достаём только sha256

Конвейер grep и cut, SHA-256.

Я запустила ./info.sh и сверила результат с jq -r .checksums.sha256.

Код из task13-pipe/info.sh

~~~
#!/usr/bin/env bash
set -euo pipefail
# info.sh — выводит контрольную сумму артефакта
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"

curl -fsS -u "admin:$PASSWORD" \
  http://localhost:18081/artifactory/api/storage/myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz \
  | grep "sha256" | sed -n '1p' | cut -d'"' -f4
~~~

Журнал 13.txt

~~~
78c72882ba60f5877b8ac266978ca6da451ac862ff47845f874927437e1f5c73
~~~

## 14. Честная загрузка (проверка на приёме)

Контроль загрузки 201 и 409.

Я запустила ./checked-upload.sh с вычисленной суммой и повторила с SUM=0000. Отказ при повторной записи не означает исчезновения ранее принятого файла.

Код из task14-checksum/checked-upload.sh

~~~
#!/usr/bin/env bash
set -euo pipefail
# checked-upload.sh — загрузка с проверкой контрольной суммы на приёме
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
SUM=${SUM:-$(shasum -a 256 myapp-1.0.1.tar.gz | cut -d' ' -f1)}

curl --fail-with-body -sS -u "admin:$PASSWORD" \
  -H "X-Checksum-Sha256:$SUM" \
  -T myapp-1.0.1.tar.gz \
  -w "\nHTTP-код: %{http_code}\n" \
  http://localhost:18081/artifactory/myapp-local/myapp/1.0.1-checked/myapp-1.0.1.tar.gz
~~~

Журнал 14-after.json

~~~
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.1-checked/myapp-1.0.1.tar.gz",
  "created" : "2026-12-20T18:53:25.073Z",
  "createdBy" : "admin",
  "lastModified" : "2026-12-20T18:53:25.073Z",
  "modifiedBy" : "admin",
  "lastUpdated" : "2026-12-20T18:53:25.083Z",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.1-checked/myapp-1.0.1.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "219",
  "checksums" : {
    "sha1" : "e8267f1be20c3c00796b44a73c6f97a34d567cc0",
    "md5" : "4da3f358812de107d7b8aa774bdb94b0",
    "sha256" : "3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4"
  },
  "originalChecksums" : {
    "sha256" : "3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4"
  },
  "uri" : "http://localhost:18081/artifactory/api/storage/myapp-local/myapp/1.0.1-checked/myapp-1.0.1.tar.gz"
}
~~~

Журнал 14.txt

~~~
3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4  myapp-1.0.1.tar.gz
{
  "repo" : "myapp-local",
  "path" : "/myapp/1.0.1-checked/myapp-1.0.1.tar.gz",
  "created" : "2026-12-20T18:53:25.073Z",
  "createdBy" : "admin",
  "downloadUri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.1-checked/myapp-1.0.1.tar.gz",
  "mimeType" : "application/x-gzip",
  "size" : "219",
  "checksums" : {
    "sha1" : "e8267f1be20c3c00796b44a73c6f97a34d567cc0",
    "md5" : "4da3f358812de107d7b8aa774bdb94b0",
    "sha256" : "3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4"
  },
  "originalChecksums" : {
    "sha256" : "3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4"
  },
  "uri" : "http://localhost:18081/artifactory/myapp-local/myapp/1.0.1-checked/myapp-1.0.1.tar.gz"
}
HTTP-код: 201
{
  "errors" : [ {
    "status" : 409,
    "message" : "Checksum policy 'LocalRepoChecksumPolicy: CLIENT' rejected the artifact 'myapp-local:myapp/1.0.1-checked/myapp-1.0.1.tar.gz'. Checksums info: ChecksumsInfo{checksums={SHA-1=ChecksumInfo{type=SHA-1, original='null', actual='e8267f1be20c3c00796b44a73c6f97a34d567cc0'}, MD5=ChecksumInfo{type=MD5, original='null', actual='4da3f358812de107d7b8aa774bdb94b0'}, SHA-256=ChecksumInfo{type=SHA-256, original='0000', actual='3bdea76abf46b3627546031dd02f001b7f4f57f538821e1df25b5c154726c9a4'}}}"
  } ]
}
HTTP-код: 409
~~~

## 15. Поиск по хранилищу (AQL)

AQL по имени и пути, один результат.

Я отправила два POST на /api/search/aql с типом text/plain. Фильтр по пути оставил один архив.

Журнал 15.txt

~~~
items.find({"repo":"myapp-local","name":{"$match":"myapp*"}})

{
"results" : [ {
  "repo" : "myapp-local",
  "path" : "myapp/1.0.0",
  "name" : "myapp-1.0.0.tar.gz",
  "type" : "file",
  "size" : 210,
  "created" : "2026-12-20T18:49:30.890Z",
  "created_by" : "admin",
  "modified" : "2026-12-20T18:49:30.890Z",
  "modified_by" : "admin",
  "updated" : "2026-12-20T18:49:30.925Z"
},{
  "repo" : "myapp-local",
  "path" : "myapp/1.0.1",
  "name" : "myapp-1.0.1.tar.gz",
  "type" : "file",
  "size" : 219,
  "created" : "2026-12-20T18:50:48.014Z",
  "created_by" : "admin",
  "modified" : "2026-12-20T18:50:48.014Z",
  "modified_by" : "admin",
  "updated" : "2026-12-20T18:50:48.019Z"
},{
  "repo" : "myapp-local",
  "path" : "myapp/1.0.1-checked",
  "name" : "myapp-1.0.1.tar.gz",
  "type" : "file",
  "size" : 219,
  "created" : "2026-12-20T18:53:25.073Z",
  "created_by" : "admin",
  "modified" : "2026-12-20T18:53:25.073Z",
  "modified_by" : "admin",
  "updated" : "2026-12-20T18:53:25.083Z"
} ],
"range" : {
  "start_pos" : 0,
  "end_pos" : 3,
  "total" : 3
}
}
items.find({"repo":"myapp-local","path":{"$match":"myapp/1.0.0*"}})

{
"results" : [ {
  "repo" : "myapp-local",
  "path" : "myapp/1.0.0",
  "name" : "myapp-1.0.0.tar.gz",
  "type" : "file",
  "size" : 210,
  "created" : "2026-12-20T18:49:30.890Z",
  "created_by" : "admin",
  "modified" : "2026-12-20T18:49:30.890Z",
  "modified_by" : "admin",
  "updated" : "2026-12-20T18:49:30.925Z"
} ],
"range" : {
  "start_pos" : 0,
  "end_pos" : 1,
  "total" : 1
}
}
~~~

## Заключение

Подтвердила выполнение 15 из 15 заданий. Подробную сверку привела в progress.md.
