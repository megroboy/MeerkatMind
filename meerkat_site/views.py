from django.utils.translation import gettext as _
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.conf import settings
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import CustomAuthenticationForm, CustomUserCreationForm, ProfileForm
from .models import UserProfile


@login_required
@never_cache
@sensitive_post_parameters()
@require_POST
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST)
    if form.is_valid() and form.cleaned_data['old_password'] == form.cleaned_data['new_password1']:
        form.add_error('new_password1', _('Новый пароль должен отличаться от текущего.'))
    if form.errors:
        return JsonResponse({'errors': form.errors}, status=400)
    user = form.save()
    update_session_auth_hash(request, user)
    return JsonResponse({'message': _('Пароль изменён!')})


@login_required
@never_cache
@sensitive_post_parameters()
@require_POST
def delete_account(request):
    if request.POST.get('confirm') != 'yes':
        return JsonResponse({'errors': {'confirm': [_('Подтвердите удаление аккаунта.')]}}, status=400)
    if not request.user.check_password(request.POST.get('password', '')):
        return JsonResponse({'errors': {'password': [_('Неверный текущий пароль.')]}}, status=400)
    request.user.delete()
    logout(request)
    messages.success(request, _('Аккаунт удалён.'))
    return JsonResponse({'redirect': reverse('home')})


@login_required
@never_cache
@require_safe
def profile_avatar(request):
    avatar = UserProfile.objects.filter(user=request.user).values_list('avatar', flat=True).first()
    if not avatar:
        raise Http404
    return HttpResponse(bytes(avatar), content_type='image/jpeg')


@login_required
@never_cache
@sensitive_post_parameters('password')
@require_http_methods(['GET', 'POST'])
def profile(request):
    user = request.user
    user.userprofile, _created = UserProfile.objects.get_or_create(user=user)
    if request.method == 'GET':
        return render(request, 'meerkat_site/profile.html', {'form': ProfileForm(user)})

    ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    form = ProfileForm(user, request.POST, request.FILES)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            user.refresh_from_db()
            form.add_error('email', _('Не удалось сохранить данные. Проверьте адрес почты.'))
        else:
            if ajax:
                return JsonResponse({
                    'first_name': user.first_name, 'last_name': user.last_name,
                    'email': user.email, 'phone': user.userprofile.phone,
                    'has_avatar': bool(user.userprofile.avatar),
                })
            messages.success(request, _('Изменения сохранены'))
            return redirect('profile')
    if ajax:
        return JsonResponse({'errors': form.errors}, status=400)
    return render(request, 'meerkat_site/profile.html', {'form': form}, status=400)


def home(request, *, modal=None, form=None, next_url=''):
    context = {
        'modal': modal,
        'blocked_phone_regions': settings.BLOCKED_PHONE_REGIONS,
        'form': form,
        'next_url': next_url,
    }
    return render(request, 'meerkat_site/index.html', context)


@require_http_methods(['GET', 'POST'])
def register_view(request):
    return auth_view(request, 'register')


@require_http_methods(['GET', 'POST'])
def login_view(request):
    return auth_view(request, 'login')


def auth_view(request, modal):
    next_url = request.POST.get('next', request.GET.get('next', ''))
    if not url_has_allowed_host_and_scheme(next_url, {request.get_host()}, require_https=request.is_secure()):
        next_url = reverse('home')
    if request.method == 'GET':
        if request.user.is_authenticated:
            return redirect(next_url)
        return home(request, modal=modal, next_url=next_url)

    registering = modal == 'register'
    form = (CustomUserCreationForm(request.POST) if registering
            else CustomAuthenticationForm(request, data=request.POST))
    ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if not form.is_valid():
        if ajax:
            return JsonResponse({'success': False, 'errors': form.errors})
        return home(request, modal=modal, form=form, next_url=next_url)

    with transaction.atomic():
        user = form.save() if registering else form.get_user()
        login(request, user)
    message = (_('Регистрация прошла успешно! Добро пожаловать в MeerkatMind!')
               if registering else _('Вход выполнен успешно! Добро пожаловать обратно!'))
    if ajax:
        return JsonResponse({'success': True, 'message': message, 'user_id': user.id, 'redirect': next_url})
    messages.success(request, message)
    return redirect(next_url)


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, _('Вы успешно вышли из системы'))
    return redirect('home')
