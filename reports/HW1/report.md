# JFrog Artifactory · ДЗ № 1

**Фадеева Дарья**

Команды сокращены для чтения. A = http://localhost:18081/artifactory. curl -n использует отдельный .netrc. Снимки и журналы относятся к repeat25. P = myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz.

## task01 · Запуск Docker Compose

```bash
docker version
docker compose up -d
docker compose ps
```

Оба контейнера repeat25 запущены. PostgreSQL готов, Artifactory проходит инициализацию.

Изолированный проект использовал чистые тома и отдельные имена контейнеров. После проверки исходный стенд восстановлен.

![Запуск Docker Compose](screenshots/repeat25/task01.png)

[Журнал](logs/repeat25/task01.log)

## task02 · Готовность Artifactory

```bash
curl -fsS http://localhost:18082/router/api/v1/system/health
curl -s -o /dev/null -w '%{http_code}' http://localhost:18082/ui/
```

При старте health вернул 503. После инициализации health и UI вернули 200, все сервисы HEALTHY.

![Готовность Artifactory](screenshots/repeat25/task02.png)

[Журнал](logs/repeat25/task02.log)

## task03 · Первый вход

```bash
http://localhost:18082/ui/
Get Started → Reset Admin Password → Next → Skip → Finish
```

Пароль admin изменён в мастере. Повторный вход в отдельном профиле открыл /ui/packages.

Снимок сделан после входа. Пароль и данные сеанса в отчёт не включены.

![Первый вход](screenshots/repeat25/task03.png)

[Журнал](logs/repeat25/task03.log)

## task04 · Локальный репозиторий

```bash
Administration → Repositories → Create a Repository
Local → Generic → myapp-local → Create Local Repository
```

В интерфейсе создан myapp-local типа Local / Generic. В списке появилась новая строка.

![Локальный репозиторий](screenshots/repeat25/task04.png)

[Журнал](logs/repeat25/task04.log)

## task05 · Список репозиториев

```bash
curl -fsSn "$A/api/repositories"
```

HTTP 200. В ответе есть myapp-local с типом LOCAL и форматом Generic.

![Список репозиториев](screenshots/repeat25/task05.png)

[Журнал](logs/repeat25/task05.log)

## task06 · Сборка приложения

```bash
mkdir myapp
echo "print('hello from myapp')" > myapp/main.py
echo 1.0.0 > myapp/VERSION
tar -czf myapp-1.0.0.tar.gz -C myapp .
tar -tzf myapp-1.0.0.tar.gz
```

Архив 1.0.0 занимает 210 байт. Внутри два файла — VERSION и main.py.

![Сборка приложения](screenshots/repeat25/task06.png)

[Журнал](logs/repeat25/task06.log)

## task07 · Публикация архива

```bash
F=myapp-1.0.0.tar.gz
curl -fsSn -T "$F" -w '%{http_code}' "$A/myapp-local/myapp/1.0.0/$F"
```

HTTP 201. Сервер принял myapp-1.0.0.tar.gz в myapp-local и вернул три контрольные суммы.

![Публикация архива](screenshots/repeat25/task07.png)

[Журнал](logs/repeat25/task07.log)

## task08 · Свойства артефакта

```bash
Artifactory → Artifacts → myapp-local → myapp → 1.0.0
myapp-1.0.0.tar.gz → General → Checksums
```

SHA-256, SHA-1 и MD5 в интерфейсе совпали с ответом PUT. Размер файла — 210 байт.

![Свойства артефакта](screenshots/repeat25/task08.png)

[Журнал](logs/repeat25/task08.log)

## task09 · Скачивание

```bash
curl -fsSn -O "$A/$P"
ls -la myapp-1.0.0.tar.gz
tar -tzf myapp-1.0.0.tar.gz
```

HTTP 200. Размер скачанного архива — 210 байт. Список файлов совпал с исходным.

В выводе ls убраны владелец и группа.

![Скачивание](screenshots/repeat25/task09.png)

[Журнал](logs/repeat25/task09.log)

## task10 · Проверка SHA-256

```bash
shasum -a 256 myapp-1.0.0.tar.gz
curl -fsSn "$A/api/storage/$P" | jq -r .checksums.sha256
cp myapp-1.0.0.tar.gz corrupted.tar.gz
echo "кусок мусора" >> corrupted.tar.gz
shasum -a 256 corrupted.tar.gz
```

SHA-256 скачанного файла совпал с API. Добавление данных в отдельную копию изменило сумму.

```text
download 34ddf53ca33899f34a8f93c3dd24187269e273ae75b5cb70204ab169c70d6e32
API      34ddf53ca33899f34a8f93c3dd24187269e273ae75b5cb70204ab169c70d6e32
ac4c3e063c254a0ba72baf9b8037a04bced81b21cf4cac22120cc03720bfeffe  corrupted.tar.gz
```

![Проверка SHA-256](screenshots/repeat25/task10.png)

[Журнал](logs/repeat25/task10.log)

## task11 · Вторая версия приложения

```bash
echo "print('hello from myapp v1.0.1')" > myapp/main.py
echo 1.0.1 > myapp/VERSION
F=myapp-1.0.1.tar.gz
tar -czf "$F" -C myapp .
curl -fsSn -T "$F" "$A/myapp-local/myapp/1.0.1/$F"
```

HTTP 201. В дереве одновременно видны 1.0.0 и 1.0.1. Новый архив занимает 218 байт.

![Вторая версия приложения](screenshots/repeat25/task11.png)

[Журнал](logs/repeat25/task11.log)

## task12 · Паспорт файла

```bash
curl -fsSn "$A/api/storage/$P"
curl -fsSn "$A/api/storage/myapp-local/myapp/" | jq .children
```

HTTP 200. Storage API вернул размер, путь, даты и суммы. В папке две версии.

![Паспорт файла](screenshots/repeat25/task12.png)

[Журнал](logs/repeat25/task12.log)

## task13 · Извлечение SHA-256

```bash
curl -fsSn "$A/api/storage/$P" | grep "sha256" | sed -n '1p' | cut -d'"' -f4
curl -fsSn "$A/api/storage/$P" | jq -r .checksums.sha256
```

grep и cut вернули тот же SHA-256, что и jq. Выбрано первое совпадение из checksums.

![Извлечение SHA-256](screenshots/repeat25/task13.png)

[Журнал](logs/repeat25/task13.log)

## task14 · Проверка суммы при загрузке

```bash
F=myapp-1.0.1.tar.gz
SUM=$(shasum -a 256 "$F" | cut -d' ' -f1)
for S in "$SUM" 0000; do
  curl -sn -T "$F" -H "X-Checksum-Sha256:$S" -w '%{http_code}' \
    "$A/myapp-local/myapp/1.0.1-checked/$F"
done
```

Верная сумма дала 201. Сумма 0000 дала 409. Старый файл сохранился, на новом пути получен 404.

Для независимой проверки отказа запрос с 0000 повторён для папки 1.0.1-rejected. Storage API подтвердил отсутствие файла.

![Проверка суммы при загрузке](screenshots/repeat25/task14.png)

[Журнал](logs/repeat25/task14.log)

## task15 · Поиск через AQL

```bash
curl -fsSn -H 'Content-Type: text/plain' \
  -d 'items.find({"repo":"myapp-local","path":{"$match":"myapp/1.0.0*"}})' \
  "$A/api/search/aql"
```

Оба запроса вернули 200. По имени найдено три архива, по пути версии 1.0.0 — ровно один.

Первый запрос использовал фильтр по имени myapp*. Третий файл — копия в 1.0.1-checked.

![Поиск через AQL](screenshots/repeat25/task15.png)

[Журнал](logs/repeat25/task15.log)
