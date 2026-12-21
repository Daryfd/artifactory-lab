# Лабораторная работа по JFrog Artifactory

**Фадеева Дарья** · Docker Compose · PostgreSQL 16 · Artifactory OSS 7.161.26

[![25 проверок](https://github.com/Daryfd/artifactory-lab/actions/workflows/lab.yml/badge.svg?branch=main)](https://github.com/Daryfd/artifactory-lab/actions/workflows/lab.yml)
[![Сборка publish](https://github.com/Daryfd/artifactory-lab/actions/workflows/publish.yml/badge.svg?branch=main)](https://github.com/Daryfd/artifactory-lab/actions/workflows/publish.yml)
[Все запуски Actions](https://github.com/Daryfd/artifactory-lab/actions)

| Отчёт | PDF | DOCX | Markdown |
|---|---|---|---|
| ДЗ № 1 · 15 заданий | [PDF](reports/HW1/Фадеева_Дарья_Artifactory_ДЗ1.pdf) | [DOCX](reports/HW1/Фадеева_Дарья_Artifactory_ДЗ1.docx) | [Отчёт](reports/HW1/report.md) |
| ДЗ № 2 · 10 заданий PRO | [PDF](reports/HW2/Фадеева_Дарья_Artifactory_ДЗ2.pdf) | [DOCX](reports/HW2/Фадеева_Дарья_Artifactory_ДЗ2.docx) | [Отчёт](reports/HW2/report.md) |

## Как выполнялась работа

Лабораторная работа выполнена локально на MacBook с использованием Docker и JFrog Artifactory. Для автоматизации выполнения заданий, диагностики ошибок и подготовки отчетов использовались ChatGPT (Codex) и DeepSeek. Выполнение команд контролировалось вручную. Скрипты, отчеты и результаты проверок опубликованы на GitHub.

Повторный прогон выполнен с помощью Codex на отдельном проекте Compose `repeat25` с чистыми томами. Для UI использован Playwright, для терминала — снимки отдельных окон macOS. В таблице приведены результаты этого прогона, дополнительного отрицательного теста pro05 и [повторной облачной сборки pro10](https://github.com/Daryfd/artifactory-lab/actions/runs/50757149181/attempts/2). В журналах оставлены относящиеся к заданиям строки. Материалы за пределами подкаталогов `repeat25` в папках журналов и снимков, а также [progress.md](progress.md) относятся к предыдущей работе.

## Как читать Actions

[Проверенный запуск 50850485604](https://github.com/Daryfd/artifactory-lab/actions/runs/50850485604) · [Один стенд JFrog](https://github.com/Daryfd/artifactory-lab/actions/runs/50850485604/job/156945888628) · [Test Summary](https://github.com/Daryfd/artifactory-lab/actions/runs/50850485604/job/156949866639) · [Отдельная сборка publish](https://github.com/Daryfd/artifactory-lab/actions/runs/50850485356)

В [lab.yml](.github/workflows/lab.yml) есть 25 независимых заданий матрицы, один общий стенд и итоговый job. Workflow запускается на push в main, на pull request и вручную. Матрица с fail-fast: false продолжает независимые проверки после ошибки. Сводка получает статусы через системный токен с правом чтения Actions. Секреты репозитория для lab.yml не нужны.

| Категория | Заданий | Что проверяется |
|---|---:|---|
| Auto | 7 | [Команды на runner](ci/check.py) без JFrog. Task06 собирает и открывает архив, task13 обрабатывает сохранённый JSON. |
| Integration | 24 | [Реальные операции](ci/integration.py) на одном временном JFrog OSS и PostgreSQL. Сборка task06 тоже выполняется в общем job, но учитывается как Auto. |
| Evidence | 19 | Содержание 18 журналов repeat25 и целостность пяти просмотренных снимков вместе с проверкой соответствующих журналов. Четыре задания входят в обе группы. |

Категории пересекаются. Заданий, проверяемых только по сохранённым материалам, нет. Test Summary показывает PASS, FAIL, SKIPPED, BLOCKED или N/A. Пропуск зависимого шага или ошибка обязательной проверки не позволяют получить зелёный итог.

В контрольном запуске прошли все 25 заданий. GitHub дополнительно показывает 20 пропусков условного шага проверки снимков в строках, где он не применяется. Для пяти заданий с обязательным снимком шаг выполнен.

[JSON и Markdown сводки](https://github.com/Daryfd/artifactory-lab/actions/runs/50850485604/artifacts/17458949572) · [Результаты операций и диагностика](https://github.com/Daryfd/artifactory-lab/actions/runs/50850485604/artifacts/17460600385)

### Что происходит на временном стенде

- [Compose](ci/live.sh) использует отдельный проект и новые тома на GitHub-hosted VM. Порты доступны только на loopback. После проверки job удаляет созданные контейнеры, тома и временные учётные данные.
- [Playwright](ci/ui.cjs) проходит мастер смены пароля, создаёт Generic Local, Maven Remote и Virtual, пользователя developer и разрешение. В task08 и task11 CI проверяет данные через API. Вид интерфейса подтверждают снимки локального прогона.
- Для pro01 создаётся отдельный репозиторий. При проверке pro04 возможна задержка применения прав. После отказа PUT 403 проверка ждёт не более 45 секунд, сохраняя каждый ответ. Для успеха требуются PUT 201, DELETE 403, сохранность файла, удаление администратором и 404. Скрипты cleanup.sh, publish.sh, deploy.sh и pipeline.sh выполняются из проекта. Для pro06 и pro07 проверяются байты JAR, заранее известный SHA-256 и запись Storage API кэша. Доступность Maven Central и загрузка образа JFrog зависят от внешних сервисов.
- В pro10 выполняются команды сборки и публикации из [publish.yml](.github/workflows/publish.yml). На временном сервере подтверждены HTTP 201 и совпадение скачанного архива. Отдельный push-workflow publish сохраняет условие ART_RUNNER и пропускает отправку на недоступный локальный Mac. Его шаг SKIPPED не учитывается как публикация.

### Воспроизведение CI и результаты

Откройте Actions → JFrog Artifactory — 25 этапов лабораторной → Run workflow. На странице запуска в Artifacts доступны **test-results-1** с test-results.json и test-summary.md и **integration-1** с диагностикой и результатами операций. Суффикс означает номер попытки. Срок хранения — 30 дней. Для скачивания нужна авторизация в GitHub.

```bash
gh run view 50850485604 -R Daryfd/artifactory-lab
gh run download 50850485604 -R Daryfd/artifactory-lab -D /tmp/artifactory-50850485604
```

## Результаты 25 заданий

Столбец «Результат» описывает локальную работу repeat25 и прежнюю сборку pro10 из отчёта. В новом CI публикация pro10 на временный сервер прошла с HTTP 201, скачивание — 200, SHA-256 совпал. Категории показывают, что дополнительно проверяет CI. В журналах терминала встречаются имена локальных вспомогательных скриптов. В отчётах приведены команды без секретов.

| Задание | Результат | CI | Материалы |
|---|---|---|---|
| [task01](task01-run/README.md) | **PASS** · Оба контейнера repeat25 запущены. PostgreSQL готов, Artifactory проходит инициализацию. | Auto + Integration | [лог](reports/HW1/logs/repeat25/task01.log) · [PNG](reports/HW1/screenshots/repeat25/task01.png) |
| [task02](task02-health/README.md) | **PASS** · При старте health вернул 503. После инициализации health и UI вернули 200, все сервисы HEALTHY. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task02.log) · [PNG](reports/HW1/screenshots/repeat25/task02.png) |
| [task03](task03-login/README.md) | **PASS** · Пароль admin изменён в мастере. Повторный вход в отдельном профиле открыл /ui/packages. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task03.log) · [PNG](reports/HW1/screenshots/repeat25/task03.png) |
| [task04](task04-repo-ui/README.md) | **PASS** · В интерфейсе создан myapp-local типа Local / Generic. В списке появилась новая строка. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task04.log) · [PNG](reports/HW1/screenshots/repeat25/task04.png) |
| [task05](task05-repo-api/README.md) | **PASS** · HTTP 200. В ответе есть myapp-local с типом LOCAL и форматом Generic. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task05.log) · [PNG](reports/HW1/screenshots/repeat25/task05.png) |
| [task06](task06-build-app/README.md) | **PASS** · Архив 1.0.0 занимает 210 байт. Внутри два файла — VERSION и main.py. | Auto | [лог](reports/HW1/logs/repeat25/task06.log) · [PNG](reports/HW1/screenshots/repeat25/task06.png) |
| [task07](task07-upload/README.md) | **PASS** · HTTP 201. Сервер принял myapp-1.0.0.tar.gz в myapp-local и вернул три контрольные суммы. | Integration + Evidence | [код](task07-upload/upload.sh) · [лог](reports/HW1/logs/repeat25/task07.log) · [PNG](reports/HW1/screenshots/repeat25/task07.png) |
| [task08](task08-ui-artifact/README.md) | **PASS** · SHA-256, SHA-1 и MD5 в интерфейсе совпали с ответом PUT. Размер файла — 210 байт. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task08.log) · [PNG](reports/HW1/screenshots/repeat25/task08.png) |
| [task09](task09-download/README.md) | **PASS** · HTTP 200. Размер скачанного архива — 210 байт. Список файлов совпал с исходным. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task09.log) · [PNG](reports/HW1/screenshots/repeat25/task09.png) |
| [task10](task10-verify/README.md) | **PASS** · SHA-256 скачанного файла совпал с API. Добавление данных в отдельную копию изменило сумму. | Auto + Integration | [лог](reports/HW1/logs/repeat25/task10.log) · [PNG](reports/HW1/screenshots/repeat25/task10.png) |
| [task11](task11-new-version/README.md) | **PASS** · HTTP 201. В дереве одновременно видны 1.0.0 и 1.0.1. Новый архив занимает 218 байт. | Auto + Integration + Evidence | [лог](reports/HW1/logs/repeat25/task11.log) · [PNG](reports/HW1/screenshots/repeat25/task11.png) |
| [task12](task12-file-info/README.md) | **PASS** · HTTP 200. Storage API вернул размер, путь, даты и суммы. В папке две версии. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task12.log) · [PNG](reports/HW1/screenshots/repeat25/task12.png) |
| [task13](task13-pipe/README.md) | **PASS** · grep и cut вернули тот же SHA-256, что и jq. Выбрано первое совпадение из checksums. | Auto + Integration | [код](task13-pipe/info.sh) · [лог](reports/HW1/logs/repeat25/task13.log) · [PNG](reports/HW1/screenshots/repeat25/task13.png) |
| [task14](task14-checksum/README.md) | **PASS** · Верная сумма дала 201. Сумма 0000 дала 409. Старый файл сохранился, на новом пути получен 404. | Integration + Evidence | [код](task14-checksum/checked-upload.sh) · [лог](reports/HW1/logs/repeat25/task14.log) · [PNG](reports/HW1/screenshots/repeat25/task14.png) |
| [task15](task15-aql/README.md) | **PASS** · Оба запроса вернули 200. По имени найдено три архива, по пути версии 1.0.0 — ровно один. | Integration + Evidence | [лог](reports/HW1/logs/repeat25/task15.log) · [PNG](reports/HW1/screenshots/repeat25/task15.png) |
| [pro01](pro01-cleanup/README.md) | **PASS** · В отдельной папке созданы пять версий. Три удаления дали 204. Остались 1.0.3 и 1.0.4. | Integration + Evidence | [код](reports/HW2/scripts/repeat25/cleanup.sh) · [лог](reports/HW2/logs/repeat25/pro01.log) · [PNG](reports/HW2/screenshots/repeat25/pro01.png) |
| [pro02](pro02-publish/README.md) | **PASS** · Версия 1.1.0 опубликована с HTTP 201. SHA-256 локального и скачанного архивов совпал. | Integration + Evidence | [код](reports/HW2/scripts/repeat25/publish.sh) · [лог](reports/HW2/logs/repeat25/pro02.log) · [PNG](reports/HW2/screenshots/repeat25/pro02.png) |
| [pro03](pro03-deploy/README.md) | **PASS** · Первый запуск развернул 1.1.0. После публикации 1.1.1 второй запуск выбрал её автоматически. | Integration + Evidence | [код](pro03-deploy/deploy.sh) · [лог](reports/HW2/logs/repeat25/pro03.log) · [PNG](reports/HW2/screenshots/repeat25/pro03.png) |
| [pro04](pro04-permissions/README.md) | **PASS** · developer загрузил файл с HTTP 201 и получил 403 на DELETE. Администратор очистил тестовую папку с HTTP 204. | Integration + Evidence | [лог](reports/HW2/logs/repeat25/pro04.log) · [PNG](reports/HW2/screenshots/repeat25/pro04.png) |
| [pro05](pro05-secrets/README.md) | **PASS** · С ART_PASSWORD версия 1.2.0 опубликована с HTTP 201. curl -n вернул 200. Дополнительная проверка без переменной завершилась с кодом 1 до сборки. | Auto + Integration | [код](pro02-publish/publish.sh) · [лог](reports/HW2/logs/repeat25/pro05.log) · [PNG](reports/HW2/screenshots/repeat25/pro05.png) |
| [pro06](pro06-remote/README.md) | **PASS** · Две загрузки JUnit 4.13.2 вернули 200 за 1,066152 с и 0,005321 с. Размер каждой копии — 384 581 байт. SHA-256 совпал с кэшем. | Integration + Evidence | [лог](reports/HW2/logs/repeat25/pro06.log) · [PNG](reports/HW2/screenshots/repeat25/pro06.png) |
| [pro07](pro07-virtual/README.md) | **PASS** · HTTP 200. Через myapp-all получен тот же JAR, что и через maven-central. SHA-256 совпал. | Integration + Evidence | [лог](reports/HW2/logs/repeat25/pro07.log) · [PNG](reports/HW2/screenshots/repeat25/pro07.png) |
| [pro08](pro08-promotion/README.md) | **PASS** · Версия 1.2.0 перенесена без пересборки. Оба PUT вернули 201, оба GET — 200. Файлы совпали побайтно. | Integration + Evidence | [лог](reports/HW2/logs/repeat25/pro08.log) · [PNG](reports/HW2/screenshots/repeat25/pro08.png) |
| [pro09](pro09-pipeline/README.md) | **PASS** · Скрипт опубликовал 1.3.0 с HTTP 201, проверил SHA-256, развернул приложение и подтвердил версию 1.3.0. | Integration + Evidence | [код](pro09-pipeline/pipeline.sh) · [лог](reports/HW2/logs/repeat25/pro09.log) · [PNG](reports/HW2/screenshots/repeat25/pro09.png) |
| [pro10](pro10-ci/README.md) | **PASS** · Запуск 50757149181, попытка 2. Сборка и проверка архива успешны. Шаг отправки на Mac пропущен. В расширенном CI публикация на временный JFrog прошла с HTTP 201. | Auto + Integration | [код](pro10-ci/publish.yml) · [лог](reports/HW2/logs/repeat25/pro10.log) · [PNG](reports/HW2/screenshots/repeat25/pro10.png) |

## Воспроизведение из чистого клона

Понадобятся Git, Docker с Compose v2, Bash, curl, jq, tar, shasum, Python 3.9+ и Ruby. Для локального стенда нужны свободные порты 18081 и 18082 и свободные имена контейнеров из Compose. Если уже работает другой стенд с этими именами или портами, используйте отдельную машину. Пример рассчитан на Bash и новый каталог.

```bash
git clone https://github.com/Daryfd/artifactory-lab.git
cd artifactory-lab
python3 ci/check.py Auto task06
python3 ci/check.py Evidence task14
python3 ci/check.py Auto pro10
umask 077
test ! -e .env && printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env
docker compose config --quiet
docker compose up -d
docker compose ps
curl -fsS http://localhost:18082/router/api/v1/system/health
```

1. Повторяйте health до HTTP 200. Откройте [UI](http://localhost:18082/ui/), пройдите [первый вход](task03-login/README.md) и создайте Generic Local `myapp-local`. В исходных инструкциях заменяйте 8081 на 18081, 8082 на 18082.
2. Пользуйтесь скриптами из соответствующих каталогов. Чтобы ввести новый пароль без записи в историю и запустить команды отчётов с отдельным .netrc, в Bash выполните следующий блок. В конце сессии закройте оболочку и уберите только собственный временный файл учётных данных.

```bash
read -rs -p 'Artifactory admin: ' ART_PASSWORD
export ART_PASSWORD
unset ART_REPO
A=http://localhost:18081/artifactory
P=myapp-local/myapp/1.0.0/myapp-1.0.0.tar.gz
AUTH_DIR=$(mktemp -d)
printf 'machine localhost login admin password %s\n' "$ART_PASSWORD" > "$AUTH_DIR/.netrc"
chmod 600 "$AUTH_DIR/.netrc"
HOME="$AUTH_DIR" curl -fsSn "$A/api/repositories"
```

3. Перед командами отчёта с `curl -n` указывайте `HOME="$AUTH_DIR"` или передавайте `--netrc-file "$AUTH_DIR/.netrc"`. Выполните [ДЗ № 1](reports/HW1/report.md) по порядку. Для проверки отклонённой суммы используйте и новый путь, чтобы отличить отказ от ранее успешной записи.
4. Для pro01 используйте только свежую тестовую папку `myapp-local/retention-repeat25`. Сначала подготовьте данные и просмотрите список. Отдельный учебный скрипт в pro01-cleanup нацелен на обычную папку myapp, поэтому для повторения этого прогона нужен именно вариант из отчёта.

```bash
(cd pro02-publish && for v in 1.0.{0..4}; do
  bash ../reports/HW2/scripts/repeat25/seed.sh "$v" || exit 1
done)
bash reports/HW2/scripts/repeat25/cleanup.sh
```

5. Только после сверки трёх тестовых версий передайте последней команде `--apply`. Затем следуйте [ДЗ № 2](reports/HW2/report.md). Для pro04 создайте developer и myapp-dev по [инструкции](pro04-permissions/README.md). Для pro06–08 создайте в UI Maven Remote `maven-central`, Maven Virtual `myapp-all` с этим remote и два Generic Local — `myapp-dev-local`, `myapp-prod-local`. Перед pro09 верните в `pro02-publish/myapp/VERSION` значение 1.3.0 и укажите его в main.py. Для остановки используйте `docker compose stop`.
6. Полный запуск CI доступен через **Actions → JFrog Artifactory — 25 этапов лабораторной → Run workflow** при наличии прав. Локальный Artifactory остаётся доступным только через loopback.

> Далее сохранены исходные инструкции преподавателя. Указанная там команда `down -v` удаляет тома. Для проверки сдачи она не нужна.

## Инструкции преподавателя

**Что делаем:** поднимаем свой менеджер артефактов и учимся работать
с ним из командной строки: публиковать, скачивать, проверять,
автоматизировать.

## Как работать

1. Задания лежат в папках `task01-...` … `task15-...`.
   Выполняйте **по порядку** — каждое опирается на предыдущее.
2. В каждой папке свой `README.md` с подробными шагами. Команды даны
   целиком; иногда есть пропуск `____` или пометка **ВПИШИТЕ** — туда
   подставьте свое значение (пароль, версию, одно слово).
3. `pro01`…`pro10` — задания повышенной сложности для тех, кто закончил
   базу. Там скрипты дописываются самостоятельнее.
4. По каждому заданию в конце написано, что сдать в отчет
   (скриншот или вывод команды).

## Подготовка

```bash
git clone <ссылка-на-репозиторий>
cd artifactory-lab-students
```

Дальше — в `task01-run/README.md`.

## Карта заданий

**Базовый уровень**

| Папка | Тема |
|---|---|
| `task01-run` | Запуск стенда |
| `task02-health` | Проверка готовности |
| `task03-login` | Вход в интерфейс, смена пароля |
| `task04-repo-ui` | Создание репозитория в интерфейсе |
| `task05-repo-api` | Список репозиториев через API |
| `task06-build-app` | Приложение и архив |
| `task07-upload` | Публикация артефакта |
| `task08-ui-artifact` | Артефакт в интерфейсе |
| `task09-download` | Скачивание |
| `task10-verify` | Проверка целостности (sha256) |
| `task11-new-version` | Выпуск версии 1.0.1 |
| `task12-file-info` | Паспорт артефакта через API |
| `task13-pipe` | Конвейер: достаем sha256 |
| `task14-checksum` | Загрузка с проверкой суммы |
| `task15-aql` | Поиск по хранилищу (AQL) |

**Про-уровень**

| Папка | Тема |
|---|---|
| `pro01-cleanup` | Retention: чистка старых версий |
| `pro02-publish` | Полноценный скрипт публикации |
| `pro03-deploy` | Скрипт деплоя последней версии |
| `pro04-permissions` | Права доступа |
| `pro05-secrets` | Пароли вне кода (env, .netrc) |
| `pro06-remote` | Remote-репозиторий и кэш |
| `pro07-virtual` | Virtual-репозиторий |
| `pro08-promotion` | Promotion: из dev в прод |
| `pro09-pipeline` | Мини-CI/CD: publish + deploy |
| `pro10-ci` | GitHub Actions |

## Оценка

- task01–task15 — «удовлетворительно»;
- база + любые четыре из pro — «хорошо»;
- база + все pro — «отлично».

## Если что-то не работает

- Стенд долго стартует — нормально до 3–7 минут: `docker compose logs -f`.
- UI не открывается, хотя API жив — проверьте, что в `docker-compose.yml`
  есть строка `JF_JFCONNECT_ENABLED: "false"` (сервис JFConnect в некоторых
  окружениях ломает загрузку интерфейса).
- `401 Unauthorized` — не тот пароль (нужен заданный при первом входе).
- `400 ... Artifactory Pro` — функция только в платной версии, нормально.
- Начать заново: `docker compose down -v && docker compose up -d`.
