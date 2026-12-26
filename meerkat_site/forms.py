import re
from io import BytesIO

import phonenumbers as phones
from django import forms
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.db.models import Q
from PIL import Image, ImageOps


def available_email(email, user_id=None):
    users = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email))
    if users.exclude(pk=user_id).exists():
        raise forms.ValidationError(_('Эта почта уже используется.'))
    return email


def normalize_phone(value, country='RU'):
    if not value:
        return ''
    invalid = _('Проверьте код страны и номер телефона.')
    blocked = _('Номера этой страны недоступны.')
    if country in settings.BLOCKED_PHONE_REGIONS:
        raise forms.ValidationError(blocked)
    if country not in phones.SUPPORTED_REGIONS or not re.fullmatch(r'\+?[0-9 ()-]+', value):
        raise forms.ValidationError(invalid)
    digits = re.sub(r'[ ()-]', '', value)
    if digits.startswith('00'):
        digits = '+' + digits[2:]
    try:
        number = phones.parse(digits, country)
    except phones.NumberParseException:
        raise forms.ValidationError(invalid) from None
    region = phones.region_code_for_number(number)
    if region in settings.BLOCKED_PHONE_REGIONS:
        raise forms.ValidationError(blocked)
    if not region or region == '001' or not phones.is_valid_number(number):
        raise forms.ValidationError(invalid)
    if region == 'RU':
        return re.sub(r'^\+7 (\d{3}) ', r'+7 (\1) ',
                      phones.format_number(number, phones.PhoneNumberFormat.INTERNATIONAL))
    return phones.format_number(number, phones.PhoneNumberFormat.E164)


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(
        max_length=150,
        required=True, 
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    first_name = forms.CharField(
        max_length=30, 
        required=True, 
        label=_('Имя'),
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        max_length=30, 
        required=True, 
        label=_('Фамилия'),
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    phone = forms.CharField(
        max_length=40,
        required=False, 
        label=_('Телефон (необязательно)'),
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'password1', 'password2')

    def clean_phone(self):
        return normalize_phone(self.cleaned_data['phone'], self.data.get('phone_country', 'RU'))

    def clean_email(self):
        return available_email(self.cleaned_data['email'])

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        
        if commit:
            user.save()
            user_profile = user.userprofile
            user_profile.phone = self.cleaned_data.get('phone', '')
            user_profile.save()
        
        return user

class CustomAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )


class ProfileForm(forms.Form):
    first_name = forms.CharField(label=_('Имя'), max_length=150,
                                 widget=forms.TextInput(attrs={'autocomplete': 'given-name'}))
    last_name = forms.CharField(label=_('Фамилия'), max_length=150, required=False,
                                widget=forms.TextInput(attrs={'autocomplete': 'family-name'}))
    email = forms.EmailField(label=_('Электронная почта'), max_length=150,
                             widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    phone = forms.CharField(label=_('Телефон'), required=False, max_length=40,
                            widget=forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel',
                                                         'placeholder': '+7 (999) 123-45-67', 'data-blocked': ','.join(settings.BLOCKED_PHONE_REGIONS)}))
    avatar = forms.FileField(required=False)
    remove_avatar = forms.BooleanField(required=False)
    password = forms.CharField(label=_('Текущий пароль'), strip=False,
                               widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, initial={
            'first_name': user.first_name, 'last_name': user.last_name,
            'email': user.email, 'phone': user.userprofile.phone,
        }, **kwargs)

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        # Allow unrelated profile changes for users with a legacy number.
        if phone == self.initial['phone']:
            return phone
        return normalize_phone(phone, self.data.get('phone_country', 'RU'))

    def clean(self):
        data = super().clean()
        if not data.get('password'):
            return data
        if not self.user.check_password(data['password']):
            self.add_error('password', _('Неверный пароль. Попробуйте ещё раз.'))
            return data
        if 'email' in data:
            try:
                available_email(data['email'], self.user.pk)
            except forms.ValidationError as error:
                self.add_error('email', error)
        if data.get('avatar') and not self.errors:
            try:
                data['avatar'] = prepare_avatar(data['avatar'])
            except forms.ValidationError as error:
                self.add_error('avatar', error)
        return data

    def save(self):
        data = self.cleaned_data
        user = self.user
        profile = user.userprofile
        user_fields = ['first_name', 'last_name']
        profile_fields = ['phone']
        if user.email != data['email']:
            user.email = user.username = data['email']
            profile.email_confirmed = False
            user_fields.extend(['email', 'username'])
            profile_fields.append('email_confirmed')
        user.first_name = data['first_name']
        user.last_name = data['last_name']
        user.save(update_fields=user_fields)
        profile.phone = data['phone']
        if data['avatar'] or data['remove_avatar']:
            profile.avatar = data['avatar'] or b''
            profile_fields.append('avatar')
        profile.save(update_fields=profile_fields)


def prepare_avatar(upload):
    if upload.size > 5 * 1024 * 1024:
        raise forms.ValidationError(_('Выберите фото размером до 5 МБ.'))
    try:
        with Image.open(upload, formats=['JPEG', 'PNG', 'WEBP']) as source:
            if source.width * source.height > 25_000_000:
                raise forms.ValidationError(_('Разрешение фото превышает 25 мегапикселей.'))
            photo = ImageOps.fit(ImageOps.exif_transpose(source), (320, 320), Image.Resampling.LANCZOS)
            canvas = Image.new('RGB', photo.size, 'white')
            rgba = photo.convert('RGBA')
            canvas.paste(rgba, mask=rgba.getchannel('A'))
            output = BytesIO()
            canvas.save(output, 'JPEG', quality=88)
            return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise forms.ValidationError(_('Выберите корректное изображение JPG, PNG или WebP.')) from error
