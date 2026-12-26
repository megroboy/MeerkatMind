from datetime import timedelta
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import Client, TestCase
from django.utils import timezone

from .models import CalendarEvent, Goal, Note, NoteGroup, SurikatStreak, Task, UserFile
from .file_types import file_kind


class CalendarTests(TestCase):
    def setUp(self):
        self.client.defaults["HTTP_ACCEPT_LANGUAGE"] = "ru-RU"
        self.user = User.objects.create_user('tester')
        self.client.force_login(self.user)

    def test_async_actions_and_fragments(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}

        def post(path, **data):
            response = self.client.post('/calendar/' + path + '/', data, **ajax)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn('message', response.json())

        def fragment(path, text):
            response = self.client.get('/calendar/' + path, **ajax)
            self.assertNotContains(response, '<html')
            self.assertContains(response, text)

        post('tasks/create', title='Задача')
        task = Task.objects.get()
        post(f'tasks/change-priority/{task.pk}', priority='high')
        fragment('', 'class="task-item" data-priority="high"')
        post(f'tasks/delete/{task.pk}')
        fragment('', 'Добавить первую задачу')
        post('events/create', title='Встреча', date='2027-01-19')
        post(f'events/delete/{CalendarEvent.objects.get().pk}')
        self.assertFalse(CalendarEvent.objects.exists())
        invalid = self.client.post('/calendar/events/create/', {'title': 'Тест', 'date': 'bad'}, **ajax)
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('error', invalid.json())
        post('goals/create', title='Цель', target_date=timezone.localdate())
        goal = Goal.objects.get()
        post(f'goals/update/{goal.pk}', progress=70)
        fragment('targets/', '70%')
        post(f'goals/delete/{goal.pk}')
        fragment('targets/', 'Целей пока нет')
        post('notes/create', title='Тест', content='Запись')
        note = Note.objects.get()
        post(f'notes/update/{note.pk}', title='Тест', content='Обновлено')
        post(f'notes/toggle-importance/{note.pk}')
        fragment('notes/?category=important&search=Тест', 'Обновлено')
        post(f'notes/delete/{note.pk}')
        fragment('notes/?category=important', 'Важных заметок пока нет')
        fragment('notes/?category=important&search=Тест', 'Заметок не найдено')
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            post('files/upload', file=SimpleUploadedFile('sample.txt', b'example'))
            fragment('?section=recent', 'sample.txt')
            upload = UserFile.objects.get()
            storage, name = upload.file.storage, upload.file.name
            self.assertTrue(storage.exists(name))
            with self.captureOnCommitCallbacks(execute=True):
                post(f'files/delete/{upload.pk}')
            self.assertFalse(UserFile.objects.exists())
            self.assertFalse(storage.exists(name))
            fragment('files/', 'Файлов пока нет')
            fragment('?section=recent', 'Файлов пока нет')

    def test_file_icons(self):
        examples = {
            'песня.Mp3': 'audio', 'film.MP4': 'video', 'photo.jpg': 'image', 'pack.ZIP': 'archive',
            'pack.rar': 'archive', 'pack.tar.gz': 'archive', 'setup.EXE': 'app', 'readme': 'other',
            'data.txt': 'document', 'a.pdf': 'pdf', 'data.xlsx': 'sheet', 'show.pptx': 'slides',
            'src.py': 'code', 'fake.mp3.xyz': 'other',
        }
        for name, kind in examples.items():
            self.assertEqual(file_kind(name), kind)

    def test_file_quota_is_per_user_and_freed_on_delete(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        def upload(name, size):
            return self.client.post('/calendar/files/upload/', {
                'file': SimpleUploadedFile(name, b'x' * size),
            }, **ajax)

        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory, USER_STORAGE_LIMIT=10):
            self.assertEqual(upload('song.MP3', 7).status_code, 200)
            self.assertEqual(upload('fail.zip', 4).status_code, 400)
            self.assertEqual(UserFile.used_bytes(self.user), 7)
            self.assertFalse(UserFile.objects.filter(name='fail.zip').exists())
            self.assertEqual(upload('video.mp4', 3).status_code, 200)
            self.assertEqual(upload('fail.zip', 1).status_code, 400)
            self.assertContains(self.client.get('/calendar/files/', **ajax), 'data-available="0"')
            self.assertContains(self.client.get('/calendar/files/'), 'file-icons.svg#audio')
            self.assertContains(self.client.get('/calendar/?section=recent', **ajax), 'file-icons.svg#video')
            item = UserFile.objects.get(name='song.MP3')
            self.assertEqual(len(item.file.storage.listdir(item.file.name.rsplit('/', 1)[0])[1]), 2)
            self.client.force_login(User.objects.create_user('independent'))
            self.assertEqual(upload('setup.exe', 10).status_code, 200)
            self.assertEqual(self.client.get(f'/calendar/files/download/{item.pk}/').status_code, 404)
            self.client.force_login(self.user)
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f'/calendar/files/delete/{item.pk}/', **ajax)
            self.assertEqual(upload('archive.rar', 7).status_code, 200)
            self.assertEqual(UserFile.used_bytes(self.user), 10)

    def test_file_survives_rollback_and_shared_references(self):
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            upload = UserFile.objects.create(user=self.user, name='test.txt',
                                             file=SimpleUploadedFile('test.txt', b'example'))
            storage, name = upload.file.storage, upload.file.name
            with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
                UserFile.objects.filter(pk=upload.pk).delete()
                transaction.set_rollback(True)
            self.assertTrue(storage.exists(name))
            upload.refresh_from_db()
            other = User.objects.create_user('other')
            shared = UserFile.objects.create(user=other, file=name, name='shared.txt')
            self.assertEqual(self.client.post(f'/calendar/files/delete/{shared.pk}/').status_code, 404)
            with self.captureOnCommitCallbacks(execute=True):
                upload.delete()
            self.assertTrue(storage.exists(name))
            with self.captureOnCommitCallbacks(execute=True):
                other.delete()
            self.assertFalse(storage.exists(name))

    def test_task_list_collapses_after_three(self):
        for number in range(5):
            Task.objects.create(user=self.user, title=f'Задача {number}')
        response = self.client.get('/calendar/')
        self.assertContains(response, 'Показать ещё 2')
        visible, hidden = response.content.decode().split('<div id="extraTasks" hidden>')
        self.assertEqual(visible.count('class="task-item"'), 3)
        self.assertEqual(hidden.count('class="task-item"'), 2)
        self.assertIn('Задача 4', visible)
        self.assertIn('Задача 0', hidden)
        Task.objects.filter(title__in=['Задача 0', 'Задача 1']).delete()
        fragment = self.client.get('/calendar/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertContains(fragment, 'class="task-item"', count=3)
        self.assertNotContains(fragment, 'extraTasks')
        self.assertNotContains(fragment, 'tasks-toggle')

    def test_task_methods_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        task = Task.objects.create(user=self.user, title='Задача')
        client.get('/calendar/')
        for action in ['toggle', 'delete']:
            url = f'/calendar/tasks/{action}/{task.pk}/'
            self.assertEqual(client.get(url).status_code, 405)
            self.assertEqual(client.post(url).status_code, 403)
            task.refresh_from_db()
            self.assertEqual(task.completed, action == 'delete')
            response = client.post(url, HTTP_X_CSRFTOKEN=client.cookies['csrftoken'].value)
            self.assertRedirects(response, '/calendar/')
        self.assertFalse(Task.objects.exists())

    def test_task_status_without_redirect(self):
        task = Task.objects.create(user=self.user, title='Проверить задачу')
        url = f'/calendar/tasks/toggle/{task.pk}/'
        headers = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        for value in (True, True, False):
            response = self.client.post(url, {'completed': str(value).lower()}, **headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {'completed': value})
            task.refresh_from_db()
            self.assertEqual(task.completed, value)
        self.assertEqual(self.client.post(url, {'completed': 'bad'}, **headers).status_code, 400)
        task.refresh_from_db()
        self.assertFalse(task.completed)

    def test_other_users_task(self):
        task = Task.objects.create(user=User.objects.create_user('other'), title='Test')
        self.assertEqual(self.client.post(f'/calendar/tasks/delete/{task.pk}/').status_code, 404)
        response = self.client.post(f'/calendar/tasks/toggle/{task.pk}/', {'completed': 'true'},
                                    HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Task.objects.exists())

    def test_invalid_event(self):
        for date, time in [('2027-02-30', '12:00'), ('2027-02-28', '25:30')]:
            response = self.client.post('/calendar/events/create/', {
                'title': 'Тест', 'date': date, 'time': time,
            }, follow=True)
            self.assertContains(response, 'message error')
        self.assertFalse(CalendarEvent.objects.exists())
        self.assertFalse(SurikatStreak.objects.exists())

    def test_valid_event(self):
        self.client.post('/calendar/events/create/', {'title': 'Тест', 'date': '2028-02-29'})
        events = self.client.get('/calendar/events/api/2028/2/').json()['events']
        self.assertEqual(events[0]['date'], '2028-02-29')
        self.assertEqual(self.client.get('/calendar/events/api/2028/3/').json()['events'], [])

    def test_move_event_and_clear_time(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        self.client.post('/calendar/events/create/', {
            'title': 'Тест', 'date': '2026-12-31', 'time': '18:00',
        }, **ajax)
        event = CalendarEvent.objects.get()
        activities = SurikatStreak.objects.get().total_activities
        url = f'/calendar/events/update/{event.pk}/'
        data = {'title': ' Встреча ', 'date': '2027-01-01', 'description': 'В парке', 'color': '#ff6b6b'}
        response = self.client.post(url, data, **ajax)
        self.assertEqual(response.status_code, 200)
        self.assertIn('message', response.json())
        self.assertEqual(self.client.get('/calendar/events/api/2026/12/').json()['events'], [])
        self.assertEqual(self.client.get('/calendar/events/api/2027/1/').json()['events'], [
            {**data, 'id': event.pk, 'title': 'Встреча', 'time': None}
        ])
        self.assertEqual(SurikatStreak.objects.get().total_activities, activities)

    def test_event_update_checks_owner_and_validates_before_saving(self):
        event = CalendarEvent.objects.create(user=self.user, title='Тест', date='2027-01-01')
        url = f'/calendar/events/update/{event.pk}/'
        data = {'title': 'Изменено', 'date': '2027-02-01'}
        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(url, {**data, 'time': '27:00'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code, 400)
        self.client.force_login(User.objects.create_user('other'))
        self.assertEqual(self.client.post(url, data).status_code, 404)
        event.refresh_from_db()
        self.assertEqual(event.title, 'Тест')
        self.assertEqual(event.date.isoformat(), '2027-01-01')

    def test_inline_goal_editor(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        today = timezone.localdate()
        data = {'title': 'А' * 60, 'target_date': today, 'priority': 'high', 'progress': 30,
                'description': 'Первый шаг\nВторой шаг'}
        url = '/calendar/goals/create/'
        for invalid in ({'title': ' '}, {'title': 'Б' * 61}, {'progress': 101},
                        {'target_date': today - timedelta(days=1)}):
            self.assertEqual(self.client.post(url, data | invalid, **ajax).status_code, 400)
        self.assertFalse(Goal.objects.exists())
        response = self.client.post(url, data, **ajax)
        goal = Goal.objects.get(pk=response.json()['saved_goal'])
        self.assertEqual((goal.progress, goal.status, goal.priority), (30, 'in_progress', 'high'))
        self.assertContains(self.client.get('/calendar/targets/', **ajax), data['title'])
        url = f'/calendar/goals/update/{goal.pk}/'
        self.assertEqual(self.client.post(url, {'title': '   '}, **ajax).status_code, 400)
        response = self.client.post(url, {'title': '  Новая цель ', 'progress': 100}, **ajax)
        self.assertEqual(response.json()['saved_goal'], goal.pk)
        goal.refresh_from_db()
        self.assertEqual((goal.title, goal.status, goal.description), ('Новая цель', 'completed', data['description']))

    def test_goal_progress_and_edit(self):
        self.client.post('/calendar/goals/create/', {'title': 'Тест', 'target_date': timezone.localdate()})
        goal = Goal.objects.get()
        url = f'/calendar/goals/update-progress/{goal.pk}/'
        for progress, status in [(100, 'completed'), (40, 'in_progress'), (0, 'not_started')]:
            self.assertEqual(self.client.post(url, {'progress': progress}).status_code, 200)
            goal.refresh_from_db()
            self.assertEqual((goal.progress, goal.status), (progress, status))
            self.assertContains(self.client.get('/calendar/targets/'), f'data-status="{status}"')
        self.client.post(f'/calendar/goals/update/{goal.pk}/', {'progress': 75, 'status': 'completed'})
        for value in [-1, 101, 'bad']:
            self.assertEqual(self.client.post(url, {'progress': value}).status_code, 400)
        goal.refresh_from_db()
        self.assertEqual((goal.progress, goal.status), (75, 'in_progress'))

    def test_streak_start_pause_resume_and_expiry(self):
        def check(state, progress, count, record):
            data = self.client.get('/calendar/streak/info/').json()
            self.assertEqual((data['state'], data['progress_days'], data['current_streak'],
                              data['longest_streak']), (state, progress, count, record))

        check('new', 0, 0, 0)
        self.assertFalse(SurikatStreak.objects.exists())
        streak = SurikatStreak.objects.create(user=self.user)
        def advance(days):
            streak.last_activity_date = timezone.localdate() - timedelta(days=days)
            streak.save(update_fields=['last_activity_date'])

        streak.update_streak('task_created')
        streak.update_streak('note_created')
        check('starting', 1, 0, 0)
        advance(1)
        check('paused', 1, 0, 0)
        streak.update_streak('task_created')
        check('starting', 2, 0, 0)
        advance(1)
        streak.update_streak('event_created')
        check('active', 3, 3, 3)
        advance(1)
        check('paused', 3, 3, 3)
        self.assertContains(self.client.get('/calendar/'), 'data-state="paused"')
        streak.update_streak('task_created')
        check('active', 4, 4, 4)
        advance(2)
        check('broken', 0, 0, 4)
        streak.update_streak('note_created')
        check('starting', 1, 0, 4)

    def test_streak(self):
        self.assertEqual(self.client.get('/calendar/streak/info/').json()['current_streak'], 0)
        self.assertFalse(SurikatStreak.objects.exists())
        streak = SurikatStreak.objects.create(user=self.user)
        for gap, expected in [(0, 1), (0, 1), (1, 2), (3, 1)]:
            streak.last_activity_date = timezone.localdate() - timedelta(days=gap)
            streak.update_streak('task_created')
            self.assertEqual(streak.current_streak, expected)
        self.assertEqual(streak.longest_streak, 2)
        self.assertEqual(streak.total_activities, 4)

    def test_note_title_limit_in_both_editors_and_preview(self):
        url = '/calendar/notes/'
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        title = 'Ш' * 30
        response = self.client.post(url + 'create/', {'title': title}, **ajax)
        self.assertEqual(response.status_code, 200)
        note = Note.objects.get()
        page = self.client.get(url)
        self.assertContains(page, 'maxlength="30"', count=2)
        self.assertContains(page, f'<strong>{title}</strong>')
        edit = url + f'update/{note.pk}/'
        self.assertEqual(self.client.post(edit, {'title': 'Я' * 30}, **ajax).status_code, 200)
        for path in [url + 'create/', edit]:
            self.assertEqual(self.client.post(path, {'title': title + 'я'}, **ajax).status_code, 400)
        self.assertEqual(Note.objects.get().title, 'Я' * 30)

    def test_title_only_creation_and_inline_edit(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        url = '/calendar/notes/'
        group = NoteGroup.objects.create(user=self.user, name='Поездки')
        data = {'title': 'Казань', 'group': group.pk, 'is_important': 'on'}
        response = self.client.post(url + 'create/', data, **ajax)
        note = Note.objects.get(pk=response.json()['created_note']['id'])
        self.assertEqual(note.content, '')
        self.assertEqual(note.group, group)
        self.assertTrue(note.is_important)
        page = self.client.get(url)
        self.assertContains(page, 'Пока без текста')
        self.assertContains(page, 'id="noteEditor"')
        self.assertNotContains(page, 'id="editModal"')
        edit = url + f'update/{note.pk}/'
        data.update(title='Маршрут', content='Вокзал\nКремль')
        self.assertEqual(self.client.post(edit, data, **ajax).status_code, 200)
        note.refresh_from_db()
        self.assertEqual(note.title, 'Маршрут')
        self.assertEqual(note.content, 'Вокзал\nКремль')
        self.assertEqual(self.client.post(edit, {**data, 'title': '  '}, **ajax).status_code, 400)
        self.assertEqual(Note.objects.get().title, 'Маршрут')
        self.assertEqual(self.client.post(edit, {**data, 'content': ''}, **ajax).status_code, 200)
        self.assertEqual(Note.objects.get().content, '')

    def test_notebook_has_one_open_page_and_preserves_full_escaped_text(self):
        first = Note.objects.create(user=self.user, title='Список', content='Вода\nХлеб <чай>')
        second = Note.objects.create(user=self.user, title='Путешествие', content='План ' * 60)
        url = '/calendar/notes/'
        response = self.client.get(url)
        self.assertContains(response, 'class="note-preview"', count=2)
        self.assertContains(response, 'aria-current="true" onclick="openNotePage(this)"', count=1)
        self.assertRegex(response.content.decode(), rf'aria-controls="note-{second.pk}"\s+aria-current="true"')
        self.assertContains(response, f'<article id="note-{first.pk}"')
        self.assertContains(response, '<div class="reader-text">Вода\nХлеб &lt;чай&gt;</div>')
        self.assertContains(response, second.content, count=1)
        sorted_notes = self.client.get(url, {'sort': 'oldest'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertRegex(sorted_notes.content.decode(), rf'aria-controls="note-{first.pk}"\s+aria-current="true"')

    def test_note_search_matches_cyrillic_literally_in_title_and_content(self):
        group = NoteGroup.objects.create(user=self.user, name='Личное')
        note = Note.objects.create(user=self.user, group=group, title='Магазин',
                                   content='Вода\nХлеб\nМолоко (2%)', is_important=True)
        Note.objects.create(user=self.user, title='Прочее', content='Список дел')
        Note.objects.create(user=User.objects.create_user('other'), title='Магазин', content='Чужая')
        for query in ['магазин', '  МАГАЗИН  ', 'мАгАз', 'хЛеБ', 'молоко (2%)']:
            with self.subTest(query=query):
                result = self.client.get('/calendar/notes/', {'search': query},
                                         HTTP_X_REQUESTED_WITH='XMLHttpRequest')
                self.assertEqual(list(result.context['notes']), [note])
        for category in ['important', str(group.pk)]:
            result = self.client.get('/calendar/notes/', {'category': category, 'search': 'магазин'})
            self.assertContains(result, 'Магазин')
        self.assertContains(self.client.get('/calendar/notes/', {'search': '.*'}), 'Заметок не найдено')

    def test_personal_note_groups_and_important_filter(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        url = '/calendar/notes/'
        initial = self.client.get(url)
        self.assertContains(initial, 'Важные')
        self.assertContains(initial, 'Новая группа')
        self.assertNotContains(initial, 'data-group=')
        self.assertNotContains(initial, 'Личное')
        created = self.client.post(url + 'groups/create/', {'name': '  Летние   планы '}, **ajax)
        group = NoteGroup.objects.get()
        self.assertEqual(group.name, 'Летние планы')
        self.assertEqual(created.json()['category'], str(group.pk))
        empty = self.client.get(url, {'category': group.pk}, **ajax)
        self.assertContains(empty, 'В этой группе пока нет заметок')
        self.assertNotContains(empty, 'class="note-preview"')
        search = self.client.get(url, {'category': group.pk, 'search': 'тест'}, **ajax)
        self.assertContains(search, f'href="?category={group.pk}">Очистить поиск')
        data = {'title': 'Билеты', 'content': 'Рейс', 'is_important': 'on', 'group': group.pk}
        saved = self.client.post(url + 'create/', data, **ajax)
        note = Note.objects.get()
        self.assertEqual(saved.json()['created_note'], {'id': note.pk, 'group': group.pk, 'important': True})
        self.assertContains(self.client.get(url, **ajax), f'id="note-{note.pk}"')
        self.assertEqual(note.group, group)
        Note.objects.create(user=self.user, title='Список', content='Другой рейс')
        tab = self.client.get(url, {'category': group.pk, 'search': 'Рейс'}, **ajax)
        self.assertContains(tab, 'Билеты')
        self.assertNotContains(tab, '<strong>Список</strong>')
        self.assertNotContains(tab, 'Другой рейс')
        self.assertContains(tab, 'Переименовать группу')
        rename = self.client.post(url + f'groups/{group.pk}/rename/', {'name': 'Отпуск'}, **ajax)
        self.assertEqual(rename.status_code, 200)
        self.assertContains(self.client.get(url + '?category=important'), 'Отпуск')
        self.client.post(url + f'update/{note.pk}/', {**data, 'group': ''}, **ajax)
        note.refresh_from_db()
        self.assertIsNone(note.group)
        self.client.post(url + f'update/{note.pk}/', data, **ajax)
        result = self.client.post(url + f'groups/{group.pk}/delete/', **ajax)
        self.assertEqual(result.json()['category'], 'all')
        note.refresh_from_db()
        self.assertIsNone(note.group)
        self.assertTrue(note.is_important)
        self.assertContains(self.client.get(url + '?category=important'), 'Билеты')
        self.assertFalse(NoteGroup.objects.exists())

    def test_group_names_and_ownership(self):
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        url = '/calendar/notes/'
        other = User.objects.create_user('other')
        group = NoteGroup.objects.create(user=other, name='Секрет')
        self.assertNotContains(self.client.get(url, {'category': group.pk}), 'Секрет')
        for action in ['rename', 'delete']:
            response = self.client.post(url + f'groups/{group.pk}/{action}/', {'name': 'Тест'}, **ajax)
            self.assertEqual(response.status_code, 404)
        note = Note.objects.create(user=self.user, title='Тест', content='Текст')
        for path in ['create/', f'update/{note.pk}/']:
            data = {'title': 'Подмена', 'content': 'Текст', 'group': group.pk}
            self.assertEqual(self.client.post(url + path, data, **ajax).status_code, 400)
        self.assertEqual(Note.objects.get().title, 'Тест')
        create = url + 'groups/create/'
        self.assertEqual(self.client.get(create).status_code, 405)
        self.assertEqual(self.client.post(create, {'name': 'Секрет'}, **ajax).status_code, 200)
        for name in ['  ', ' вАжные ', 'Все', 'Без группы', 'сеКРЕТ', 'я' * 33]:
            self.assertEqual(self.client.post(create, {'name': name}, **ajax).status_code, 400)
        self.assertEqual(NoteGroup.objects.count(), 2)

    def test_notes_and_files(self):
        self.client.post('/calendar/notes/create/', {'title': 'Тест', 'content': 'Содержимое'})
        note = Note.objects.get()
        self.client.post(f'/calendar/notes/toggle-importance/{note.id}/')
        note.refresh_from_db()
        self.assertTrue(note.is_important)
        self.assertContains(self.client.get('/calendar/notes/'), 'Содержимое')
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            upload = SimpleUploadedFile('sample.txt', b'example')
            self.client.post('/calendar/files/upload/', {'file': upload})
            self.assertContains(self.client.get('/calendar/files/'), 'sample.txt')
            file = UserFile.objects.get()
            response = self.client.get(f'/calendar/files/download/{file.id}/')
            self.assertTrue(response.streaming)
            self.assertEqual(b''.join(response.streaming_content), b'example')
