from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .forms import CustomUserCreationForm, CustomAuthenticationForm
from django.http import HttpResponse

def home(request):
    context = {
        'title': 'Ваше время под контролем',
        'greeting': 'Интеллектуальный календарь, который помогает планировать, помнить и достигать большего каждый день',
    }
    return render(request, 'chronosite/index.html', context)

@require_http_methods(["POST"])
def register_view(request):
    form = CustomUserCreationForm(request.POST)
    
    if form.is_valid():
        try:
            user = form.save()
            login(request, user)
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': 'Регистрация прошла успешно! Добро пожаловать в ChronoLink!',
                    'user_id': user.id
                })
            else:
                messages.success(request, 'Регистрация прошла успешно!')
                return redirect('home')
                
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': {'__all__': [f'Ошибка при сохранении: {str(e)}']}
                })
            else:
                messages.error(request, f'Ошибка при регистрации: {str(e)}')
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': False,
            'errors': form.errors
        })
    else:
        return render(request, 'chronosite/register.html', {'form': form})

@require_http_methods(["POST"])
def login_view(request):
    form = CustomAuthenticationForm(request, data=request.POST)
    
    if form.is_valid():
        email = form.cleaned_data.get('username')
        password = form.cleaned_data.get('password')
        
        try:
            user = authenticate(request, username=email, password=password)
            
            if user is not None:
                login(request, user)
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': 'Вход выполнен успешно! Добро пожаловать обратно!',
                        'user_id': user.id
                    })
                else:
                    messages.success(request, 'Вход выполнен успешно!')
                    return redirect('home')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'errors': {'__all__': ['Неверный email или пароль']}
                    })
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': {'__all__': [f'Ошибка при входе: {str(e)}']}
                })
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': False,
            'errors': form.errors
        })
    else:
        return render(request, 'chronosite/login.html', {'form': form})

def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    messages.success(request, 'Вы успешно вышли из системы')
    return redirect('home')