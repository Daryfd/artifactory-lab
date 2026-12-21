# JFrog Artifactory · ДЗ № 2

**Фадеева Дарья**

Команды сокращены для чтения. A = http://localhost:18081/artifactory. curl -n использует отдельный .netrc. Снимки и журналы относятся к repeat25. Проверка без пароля и повторный запуск Actions выполнены отдельно.

## pro01 · Хранение двух последних версий

```bash
./cleanup.sh
./cleanup.sh --apply
curl -fsSn "$A/api/storage/myapp-local/retention-repeat25/" | jq .children
```

В отдельной папке созданы пять версий. Три удаления дали 204. Остались 1.0.3 и 1.0.4.

Код в приложении ограничен путём retention-repeat25. Перед удалением проверен список версий. Папка myapp с результатами ДЗ № 1 сохранена.

![Хранение двух последних версий](screenshots/repeat25/pro01.png)

[Журнал](logs/repeat25/pro01.log)

## pro02 · Скрипт публикации

```bash
./publish.sh 1.1.0
```

Версия 1.1.0 опубликована с HTTP 201. SHA-256 локального и скачанного архивов совпал.

![Скрипт публикации](screenshots/repeat25/pro02.png)

[Журнал](logs/repeat25/pro02.log)

## pro03 · Деплой последней версии

```bash
./deploy.sh
(cd ../pro02-publish && ./publish.sh 1.1.1)
./deploy.sh
```

Первый запуск развернул 1.1.0. После публикации 1.1.1 второй запуск выбрал её автоматически.

![Деплой последней версии](screenshots/repeat25/pro03.png)

[Журнал](logs/repeat25/pro03.log)

## pro04 · Права пользователя developer

```bash
echo test > test.txt
U="$A/myapp-local/developer-test/test.txt"
curl --netrc-file dev.netrc -T test.txt -w '%{http_code}' "$U"
curl --netrc-file dev.netrc -X DELETE -w '%{http_code}' "$U"
```

developer загрузил файл с HTTP 201 и получил 403 на DELETE. Администратор очистил тестовую папку с HTTP 204.

CI достаточно чтения и публикации. Запрет удаления защищает предыдущие релизы при ошибке сборки или утечке доступа. JFrog также выбрал Annotate при включении Deploy/Cache.

![Права пользователя developer](screenshots/repeat25/pro04.png)

[Журнал](logs/repeat25/pro04.log)

## pro05 · Секреты вне кода

```bash
PASSWORD="${ART_PASSWORD:?Задайте переменную ART_PASSWORD}"
./publish.sh 1.2.0
curl -n "$A/api/repositories"
env -u ART_PASSWORD bash publish.sh 1.2.0
```

С ART_PASSWORD версия 1.2.0 опубликована с HTTP 201. curl -n вернул 200. Дополнительная проверка без переменной завершилась с кодом 1 до сборки.

Для CI выбираю секрет хранилища GitHub с передачей через переменную только на шаге публикации. Для curl использован отдельный HOME с .netrc и правами 600.

![Секреты вне кода](screenshots/repeat25/pro05.png)

[Журнал](logs/repeat25/pro05.log)

![Отдельная проверка запуска без учётных данных. Скрипт остановлен до первого HTTP-запроса.](screenshots/repeat25/pro05-negative.png)

## pro06 · Кэш Maven Central

```bash
J=junit/junit/4.13.2/junit-4.13.2.jar
for i in 1 2; do
  curl -fsSn -w '%{http_code} %{time_total}' -o "junit$i.jar" "$A/maven-central/$J"
done
shasum -a 256 junit1.jar junit2.jar
```

Две загрузки JUnit 4.13.2 вернули 200 за 1,066152 с и 0,005321 с. Размер каждой копии — 384 581 байт. SHA-256 совпал с кэшем.

Local хранит загруженные нами файлы. Remote запрашивает пакеты у внешнего источника и кэширует их. Наличие JAR подтверждено через Storage API и дерево кэша.

![Кэш Maven Central](screenshots/repeat25/pro06.png)

[Журнал](logs/repeat25/pro06.log)

![Два запроса одного файла. Суммы обеих копий совпали с SHA-256 в maven-central-cache.](screenshots/repeat25/pro06-remote.png)

## pro07 · Виртуальный репозиторий

```bash
J=junit/junit/4.13.2/junit-4.13.2.jar
curl -fsSn -w '%{http_code}' -o virtual.jar "$A/myapp-all/$J"
shasum -a 256 virtual.jar junit1.jar
```

HTTP 200. Через myapp-all получен тот же JAR, что и через maven-central. SHA-256 совпал.

В Maven virtual подключён maven-central. Generic-репозитории несовместимы с Maven. При совпадении путей важен приоритет разрешения. Доверенные локальные пакеты должны иметь приоритет, а внутренние имена стоит исключить из внешнего поиска для защиты от dependency confusion.

![Виртуальный репозиторий](screenshots/repeat25/pro07.png)

[Журнал](logs/repeat25/pro07.log)

## pro08 · Перенос из dev в prod

```bash
F=myapp-1.2.0.tar.gz
D="myapp/1.2.0/$F"
curl -fsSn -T "$F" "$A/myapp-dev-local/$D"
curl -fsSn -o promo.tar.gz "$A/myapp-dev-local/$D"
curl -fsSn -T promo.tar.gz "$A/myapp-prod-local/$D"
curl -fsSn -o prod.tar.gz "$A/myapp-prod-local/$D"
cmp promo.tar.gz prod.tar.gz
```

Версия 1.2.0 перенесена без пересборки. Оба PUT вернули 201, оба GET — 200. Файлы совпали побайтно.

При повторной сборке могут измениться зависимости, окружение и байты архива. Перенос проверенного файла сохраняет именно протестированную сборку.

```text
myapp-dev-local ac484cc60738ed65467ffa5723e946e40b1ccbfcd1d5bfeb7af63dbc94ea2ccb
myapp-prod-local ac484cc60738ed65467ffa5723e946e40b1ccbfcd1d5bfeb7af63dbc94ea2ccb
```

![Перенос из dev в prod](screenshots/repeat25/pro08.png)

[Журнал](logs/repeat25/pro08.log)

## pro09 · Проверка версии после деплоя

```bash
./pipeline.sh 1.3.0
cat ../pro03-deploy/deploy/VERSION
```

Скрипт опубликовал 1.3.0 с HTTP 201, проверил SHA-256, развернул приложение и подтвердил версию 1.3.0.

Пайплайн сверил запрошенную версию с deploy/VERSION. При ошибке set -euo pipefail прерывает выполнение.

![Проверка версии после деплоя](screenshots/repeat25/pro09.png)

[Журнал](logs/repeat25/pro09.log)

## pro10 · Сборка в GitHub Actions

```bash
gh run view 50757149181 --attempt 2 -R Daryfd/artifactory-lab
cmp pro10-ci/publish.yml .github/workflows/publish.yml
```

Запуск 50757149181, попытка 2. Сборка и проверка архива успешны. Публикация в локальный JFrog пропущена, ART_RUNNER не задан.

CI получает определённый коммит и выполняет шаги в чистом окружении. На ноутбуке результат зависит от локальных файлов и настроек. Снимок сделан до обновления lab.yml. По README pro10 без общего сервера достаточно заполненного publish.yml.

![Сборка в GitHub Actions](screenshots/repeat25/pro10.png)

[Журнал](logs/repeat25/pro10.log)

[GitHub Actions, попытка 2](https://github.com/Daryfd/artifactory-lab/actions/runs/50757149181/attempts/2)

## pro01 · cleanup.sh

```bash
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
```

## pro02 · publish.sh

```bash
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
```

## pro03 · deploy.sh

```bash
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
```

## pro09 · pipeline.sh

```bash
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
```

## pro10 · publish.yml

```yaml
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
```
