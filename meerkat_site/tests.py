from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from meerkat_calendar.models import Note, UserFile


class AuthenticationTests(TestCase):
    def setUp(self):
        self.credentials = {'username': 'person@example.com', 'password': 'local-test-2537'}
        User.objects.create_user(**self.credentials)

    def test_guest_returns_to_requested_page(self):
        result = self.client.get('/calendar/notes/', follow=True)
        self.assertContains(result, 'id="loginModal" class="modal" style="display: block"')
        self.assertEqual(result.context['next_url'], '/calendar/notes/')
        response = self.client.post('/login/', {**self.credentials, 'next': '/calendar/notes/'})
        self.assertRedirects(response, '/calendar/notes/')

    def test_invalid_forms(self):
        for path in ['/login/', '/register/']:
            self.assertContains(self.client.post(path), 'role="alert"')
            result = self.client.post(path, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
            self.assertTrue(result.json()['errors'])

    def test_ajax_login_and_logout(self):
        data = {**self.credentials, 'next': 'https://other.example.com/'}
        response = self.client.post('/login/', data, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.json()['redirect'], '/')
        self.assertEqual(self.client.get('/logout/').status_code, 405)
        self.assertEqual(self.client.get('/calendar/').status_code, 200)
        self.assertRedirects(self.client.post('/logout/'), '/')

    def test_registration_password_length(self):
        for password in ('K4!rT9x', 'K4!rT9xy'):
            response = self.client.post('/register/', {
                'email': 'length@example.com', 'first_name': 'Имя', 'last_name': 'Фамилия',
                'password1': password, 'password2': password,
            }, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
            if len(password) < 8:
                self.assertIn('password2', response.json()['errors'])
            else:
                self.assertTrue(response.json()['success'])

    def test_registration(self):
        result = self.client.post('/register/', {
            'email': 'new@example.com', 'first_name': 'Имя', 'last_name': 'Фамилия',
            'password1': 'local-test-2537', 'password2': 'local-test-2537',
        }, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertIn('MeerkatMind', result.json()['message'])
        self.assertEqual(self.client.get('/calendar/').status_code, 200)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='old@example.com', email='old@example.com',
                                             first_name='Лена', password='test-phrase')
        self.client.force_login(self.user)
        self.data = {'first_name': 'Елена', 'last_name': 'Светлова', 'email': 'new@example.com',
                     'phone': '+7 (999) 123-45-67', 'password': 'test-phrase'}

    def save(self, **changes):
        return self.client.post('/profile/', {**self.data, **changes}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

    def test_account_actions_require_login_post_and_csrf(self):
        for url in ('/profile/password/', '/profile/delete/'):
            self.assertEqual(Client().post(url).status_code, 302)
            self.assertEqual(self.client.get(url).status_code, 405)
            client = Client(enforce_csrf_checks=True)
            client.force_login(self.user)
            self.assertEqual(client.post(url).status_code, 403)

    def test_password_change_keeps_current_session_only(self):
        other_session = Client()
        other_session.force_login(self.user)
        url = '/profile/password/'
        new = 'fresh-Zebra-6482'
        data = {'old_password': 'test-phrase', 'new_password1': new, 'new_password2': new}
        for invalid in ({'old_password': 'wrong'}, {'new_password2': 'typo'},
                        {'new_password1': '123', 'new_password2': '123'},
                        {'new_password1': 'test-phrase', 'new_password2': 'test-phrase'}):
            self.assertEqual(self.client.post(url, data | invalid).status_code, 400)
        self.assertEqual(self.client.post(url, data).status_code, 200)
        self.assertEqual(self.client.get('/profile/').status_code, 200)
        self.assertEqual(other_session.get('/profile/').status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new))
        self.assertFalse(self.user.check_password('test-phrase'))

    def test_delete_own_account_and_files_only(self):
        url = '/profile/delete/'
        other = User.objects.create_user('other')
        Note.objects.create(user=self.user, title='Личное')
        Note.objects.create(user=other, title='Другая запись')
        with TemporaryDirectory() as root, self.settings(MEDIA_ROOT=root):
            upload = UserFile.store_upload(self.user, SimpleUploadedFile('sample.txt', b'abc'), '')
            storage, path = upload.file.storage, upload.file.name
            for invalid in ({'password': 'test-phrase'}, {'confirm': 'yes', 'password': 'wrong'}):
                self.assertEqual(self.client.post(url, invalid).status_code, 400)
            self.assertTrue(storage.exists(path))
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(url, {'password': 'test-phrase', 'confirm': 'yes', 'user_id': other.pk})
            self.assertEqual(response.json()['redirect'], '/')
            self.assertFalse(storage.exists(path))
            self.assertFalse(UserFile.objects.exists())
            self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
            self.assertEqual(Note.objects.get().user, other)
            self.assertEqual(self.client.get('/profile/').status_code, 302)

    def photo(self):
        stream = BytesIO()
        Image.new('RGBA', (420, 250), 'green').save(stream, 'PNG')
        return SimpleUploadedFile('avatar.png', stream.getvalue(), content_type='image/png')

    def test_profile_requires_session_csrf_and_current_password(self):
        guest = Client(enforce_csrf_checks=True)
        self.assertRedirects(guest.get('/profile/'), '/login/?next=/profile/')
        guest.force_login(self.user)
        self.assertEqual(guest.post('/profile/', self.data).status_code, 403)
        for password in ['', 'wrong']:
            response = self.save(password=password, avatar=self.photo())
            self.assertEqual(response.status_code, 400)
            self.assertIn('password', response.json()['errors'])
            self.assertNotContains(response, 'wrong', status_code=400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Лена')
        self.assertEqual(self.user.email, 'old@example.com')
        self.assertFalse(self.user.userprofile.phone)
        self.assertFalse(self.user.userprofile.avatar)

    def test_profile_updates_login_and_contact_details(self):
        self.assertContains(self.client.get('/calendar/'), 'href="/profile/"')
        self.assertContains(self.client.get('/profile/'), 'old@example.com')
        profile = self.user.userprofile
        profile.email_confirmed = True
        profile.save()
        response = self.save()
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('password', response.json())
        self.user.refresh_from_db()
        self.assertEqual(self.user.get_full_name(), 'Елена Светлова')
        self.assertEqual(self.user.email, self.user.username)
        self.assertFalse(self.user.userprofile.email_confirmed)
        self.assertEqual(self.user.userprofile.phone, self.data['phone'])
        self.assertContains(self.client.get('/calendar/'), 'Елена Светлова')
        self.client.logout()
        self.assertFalse(self.client.login(username='old@example.com', password='test-phrase'))
        self.assertTrue(self.client.login(username='new@example.com', password='test-phrase'))

    def test_profile_rejects_duplicate_login_invalid_phone_and_bad_images(self):
        User.objects.create_user('other@example.com', email='another@example.com')
        for field, value in [('email', 'Another@example.com'), ('email', 'other@example.com'),
                             ('phone', 'abc'), ('avatar', SimpleUploadedFile('fake.png', b'not an image')),
                             ('avatar', SimpleUploadedFile('huge.png', b'x' * (5 * 1024 * 1024 + 1)))]:
            response = self.save(**{field: value})
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.json()['errors'])
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Лена')

    def test_avatar_is_private_resized_and_removable(self):
        self.assertTrue(self.save(avatar=self.photo()).json()['has_avatar'])
        self.assertTrue(self.save(phone='').json()['has_avatar'])
        response = self.client.get('/profile/avatar/')
        self.assertEqual(response['Content-Type'], 'image/jpeg')
        self.assertEqual(Image.open(BytesIO(response.content)).size, (320, 320))
        self.assertContains(self.client.get('/calendar/'), 'src="/profile/avatar/"')
        other = Client()
        other.force_login(User.objects.create_user('other'))
        self.assertEqual(other.get('/profile/avatar/').status_code, 404)
        self.assertEqual(self.save(remove_avatar='1', password='bad').status_code, 400)
        self.assertEqual(self.client.get('/profile/avatar/').status_code, 200)
        self.assertFalse(self.save(remove_avatar='1').json()['has_avatar'])
        self.assertEqual(self.client.get('/profile/avatar/').status_code, 404)
