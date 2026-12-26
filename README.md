# MeerkatMind

[English](#english) · [Русский](#русский) · [Download ZIP / Скачать ZIP](https://github.com/megroboy/MeerkatMind/archive/refs/heads/main.zip)

## English

MeerkatMind is a personal planner built with Django and SQLite. Use the calendar to schedule events, flag tasks and check them off. Set deadlines for goals, track your progress, organize notes into groups and keep files alongside your plans. Each account has a 15 GB upload limit. Files use space on the machine running the app.

### Run locally

You need **Python 3.12 or later**. The project has been tested with Python 3.14. SQLite, the interface translations and the frontend assets are ready to use. No separate database server or frontend build is required.

[Download the ZIP](https://github.com/megroboy/MeerkatMind/archive/refs/heads/main.zip), extract it and open a terminal in the folder containing `manage.py`. If you prefer Git, use these commands instead.

```sh
git clone https://github.com/megroboy/MeerkatMind.git
cd MeerkatMind
```

**Windows · PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

**macOS · Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

1. Open [MeerkatMind](http://127.0.0.1:8000/) and select **Create account**. A new installation starts with an empty database. The phone number is optional.
2. Choose **English** or **Русский** in the footer. Your browser remembers the choice. The initial language follows your browser preferences and defaults to English if none match.
3. Keep the terminal open while using the planner. Press **Ctrl+C** to stop it. To start again, run just the last command for your platform.

If port 8000 is busy, append `8010` to the `runserver` command and open [port 8010](http://127.0.0.1:8010/).

### Keep your data

The first management command generates a random key in `.django-secret-key` unless you supply `DJANGO_SECRET_KEY`. Accounts and planner records live in `db.sqlite3`. Uploaded files and avatars live in `media/`. Git ignores all three. Stop the server before making a private backup. Keep the key private and preserve it across restarts.

When updating an existing installation, back up your data, update the source, then repeat the dependency installation and migration steps. A new download does not include your previous local data.

The instructions above are for local use. For deployment, configure a separate `DJANGO_SECRET_KEY` of at least 50 random characters, set `DJANGO_ALLOWED_HOSTS` to a comma-separated list of hosts, keep `DJANGO_DEBUG` off and run `manage.py check --deploy` with the production settings. Keep user uploads behind the app’s access checks.

## Русский

MeerkatMind — личный планировщик на Django и SQLite. В календаре можно назначать встречи, отмечать важные задачи флажком и вычёркивать выполненные. Для целей доступны сроки и шкала прогресса. Заметки можно объединять в группы, а документы и фотографии хранить в разделе «Файлы». На один аккаунт отводится до 15 ГБ на диске компьютера, где запущен сайт.

### Локальный запуск

Понадобится **Python 3.12 или новее**. Проект проверен на Python 3.14. Устанавливать отдельный сервер базы данных, собирать интерфейс и компилировать переводы для первого запуска не нужно.

[Скачайте ZIP](https://github.com/megroboy/MeerkatMind/archive/refs/heads/main.zip), распакуйте архив и откройте терминал в папке с файлом `manage.py`. Если пользуетесь Git, вместо скачивания архива выполните две команды.

```sh
git clone https://github.com/megroboy/MeerkatMind.git
cd MeerkatMind
```

**Windows · PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

**macOS · Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

1. Откройте [MeerkatMind](http://127.0.0.1:8000/) и нажмите **«Создать аккаунт»**. При первом запуске база пустая. Телефон указывать необязательно.
2. Внизу страницы выберите **Русский** или **English**. Браузер запомнит выбор. При первом посещении сайт учитывает языки браузера. Если ни один не подходит, открывается английская версия.
3. Оставьте терминал открытым на время работы. Для остановки нажмите **Ctrl+C**. При следующем запуске достаточно повторить последнюю команду для вашей системы.

Если порт 8000 занят, добавьте `8010` после `runserver` и откройте [сайт на порту 8010](http://127.0.0.1:8010/).

### Как сохранить свои данные

При первом запуске `manage.py` создаёт случайный ключ в `.django-secret-key`, если не задана переменная `DJANGO_SECRET_KEY`. Аккаунты и записи планировщика хранятся в `db.sqlite3`, загруженные файлы и аватары — в `media/`. Git игнорирует все три пути. Перед резервным копированием остановите сервер. Храните копию и ключ в закрытом месте.

Перед обновлением сделайте резервную копию, обновите исходный код, повторите установку зависимостей и выполните миграции. Скачанный архив не содержит данные вашей предыдущей установки.

Команды выше предназначены для локального запуска. Для публикации сайта задайте отдельный случайный `DJANGO_SECRET_KEY` длиной от 50 символов, перечислите хосты в `DJANGO_ALLOWED_HOSTS` через запятую, оставьте `DJANGO_DEBUG` выключенным и выполните `manage.py check --deploy` с настройками сервера. Доступ к загрузкам должен проходить через проверку прав в приложении.

## Development · Разработка

Run checks with the Python interpreter from your virtual environment. Node.js 24 is only needed for the JavaScript tests.

Для проверок используйте Python из виртуального окружения. Node.js 24 нужен только для тестов JavaScript.

```sh
python manage.py check
python manage.py test
node --test --test-isolation=none meerkat_calendar/calendar.test.cjs
```

| Path / Путь | Purpose / Назначение |
| --- | --- |
| `meerkatmind/` | Django settings and routing / Настройки и маршруты Django |
| `meerkat_calendar/` | Calendar, tasks, goals, notes and files / Календарь, задачи, цели, заметки и файлы |
| `meerkat_site/` | Landing page, accounts and profiles / Главная страница, аккаунты и профили |
| `locale/en/LC_MESSAGES/` | English translations / Английские переводы |

After editing `django.po` or `djangojs.po`, run `python manage.py compilemessages -l en` with GNU gettext installed and restart the server.

После правки `django.po` или `djangojs.po` выполните `python manage.py compilemessages -l en` с установленным GNU gettext и перезапустите сервер.

## Credits · Сторонние компоненты

[Manrope](static/fonts/LICENSE) · [libphonenumber-js](meerkat_site/static/meerkat_site/vendor/libphonenumber-LICENSE.txt) · [flag-icons](meerkat_site/static/meerkat_site/vendor/flags/LICENSE.txt) · [country-flag-icons](meerkat_site/static/meerkat_site/vendor/flags/LICENSE-AC-TA.txt)
