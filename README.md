# MeerkatMind

В VS Code можно открыть `MeerkatMind.code-workspace`. Настройки Django находятся в `meerkatmind`, календарь в `meerkat_calendar`, главная страница и профиль в `meerkat_site`. Для запуска через WSGI или ASGI используйте `meerkatmind.wsgi:application` или `meerkatmind.asgi:application`.

В `apps.py` сохранены метки `chronocalendar` и `chronosite`. Они связывают приложения с существующими таблицами, правами доступа и историей миграций.

## Локальный запуск

Проект проверен на Python 3.14 и Django 6.1.4. Из каталога с `manage.py` выполните

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Откройте [календарь](http://127.0.0.1:8000/calendar/). Если вы ещё не вошли, появится форма входа. Для локального запуска `manage.py` автоматически добавляет `--insecure` для раздачи статики, если не указан `--nostatic`.

По умолчанию отладка выключена. Флаг `--insecure` позволяет локальному серверу Django отдавать CSS, JavaScript и изображения при `DEBUG=False`. Используйте его только для локальной разработки. Чтобы включить отладку на время работы, задайте `$env:DJANGO_DEBUG = '1'` в PowerShell до запуска сервера. Допустимые хосты задаются в `DJANGO_ALLOWED_HOSTS` через запятую.

## Секреты и данные

При первом запуске через `manage.py` создаётся случайный ключ в файле `.django-secret-key` рядом с `manage.py`. Сохраняйте его между запусками. При смене ключа потребуется войти заново. Для развёртывания задайте отдельный случайный `DJANGO_SECRET_KEY` длиной от 50 символов через хранилище секретов сервера. Переменная окружения имеет приоритет над файлом. Файлы `.env` автоматически не читаются.

Git игнорирует локальный ключ, базу SQLite, каталог `media/` и файлы окружения. Копия с GitHub запускается с пустой базой после миграций. Создайте аккаунт через форму регистрации. Не публикуйте рабочую папку целиком и не открывайте доступ к `media/` напрямую. Перед развёртыванием выполните `python manage.py check --deploy` с настройками сервера.

## Проверки

Для тестов интерфейса нужен Node.js. Проверено на Node.js 24.

```powershell
python manage.py check
python manage.py test
node --test --test-isolation=none meerkat_calendar/calendar.test.cjs
```

Тесты Django используют отдельную базу данных и временный каталог для загрузок. Тесты JavaScript проверяют выбор даты, смену месяца, переключение вида, подпись к серии активности и сохранение прогресса цели.

## Оформление

Общие стили находятся в `static/ui.css`. Календарь и главная страница подключают собственные стили поверх общих. Иконки и шрифт загружаются локально. Для Manrope использованы наборы Cyrillic и Latin из [Fontsource](https://fontsource.org/fonts/manrope) с [лицензией OFL](static/fonts/LICENSE).

Иллюстрация для карточки серии и главной страницы сохранена в [static/images/meerkat-hills.png](static/images/meerkat-hills.png). Логотип и иконки сделаны в SVG.

<details>
<summary>Запрос для встроенного ImageGen</summary>

An original premium editorial landscape illustration for a modern green productivity app. Horizontal wide 2:1 full bleed illustration, without text. Precise art direction: in the rightmost third a single adorable small golden tan meerkat standing upright, visible from waist up with little folded paws, dark chocolate patches around warm bright eyes, tiny rounded ears, cream muzzle and chest, tiny smile tilting its head slightly toward the left, wearing a small saturated leafy green triangular scout neckerchief tied to the side. The meerkat head is centered at x=77% y=36%, the animal fills about 83% of the image height and 28% of the image width. Rich layered green grass and broad graphic botanical leaves with little white daisies at bottom right partially hide its lower body. Behind it distant soft curved rolling sage green hills, stylized slender rounded cypress trees, a few distant birds as simple strokes, a pale warm yellow sun, ivory cloud wisps. Important: entire LEFT 52 PERCENT and upper left are open very pale mint sky #e3f4e3, blank negative space for text to be added later. No objects at all on left except a low strip of distant green hills along bottom 10%. Scene lighting morning, luminous crisp, optimistic, calm. Refined hand-drawn modern vector-like gouache poster illustration with subtle fine printed grain, expressive simple shapes, beautiful sophisticated colors, clear readable silhouette, spot shading, no thick outlines. Similar to high-end mindfulness app illustration. No borders, no graphics overlays, no lettering, no typography, no UI elements, no watermarks, no frame.

</details>
