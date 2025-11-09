from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.db.models import Q
from .models import UserFile, Task, CalendarEvent, Goal, Note, SurikatStreak, UserActivity
import json

@login_required
def home(request):
    recent_files = UserFile.objects.filter(user=request.user).order_by('-uploaded_at')[:3]
    tasks = Task.objects.filter(user=request.user).order_by('-created_at')
    
    today = timezone.now().date()
    first_day = today.replace(day=1)
    if today.month == 12:
        last_day = today.replace(year=today.year + 1, month=1, day=1)
    else:
        last_day = today.replace(month=today.month + 1, day=1)
    
    events = CalendarEvent.objects.filter(
        user=request.user,
        date__gte=first_day,
        date__lt=last_day
    )
    
    events_by_date = {}
    for event in events:
        date_str = event.date.isoformat()
        if date_str not in events_by_date:
            events_by_date[date_str] = []
        events_by_date[date_str].append(event)
    
    return render(request, 'chronocalendar/home.html', {
        'recent_files': recent_files,
        'tasks': tasks,
        'events_by_date': events_by_date,
        'current_year': today.year,
        'current_month': today.month
    })

@login_required
def targets(request):
    goals = Goal.objects.filter(user=request.user).order_by('-created_at')
    
    total_goals = goals.count()
    active_goals = goals.filter(status='in_progress').count()
    completed_goals = goals.filter(status='completed').count()
    
    return render(request, 'chronocalendar/targets.html', {
        'goals': goals,
        'total_goals': total_goals,
        'active_goals': active_goals,
        'completed_goals': completed_goals,
    })

@login_required
def create_goal(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        target_date = request.POST.get('target_date')
        priority = request.POST.get('priority', 'medium')
        
        if title and target_date:
            goal = Goal(
                user=request.user,
                title=title,
                description=description,
                target_date=target_date,
                priority=priority
            )
            goal.save()
            
            current_streak = update_user_streak(request.user, 'goal_created')
            
            messages.success(request, f'Цель успешно создана! 🎉 Серия: {current_streak} дней')
        else:
            messages.error(request, 'Заполните обязательные поля')
    
    return redirect('chronocalendar:targets')

@login_required
def update_goal(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id, user=request.user)
    
    if request.method == 'POST':
        goal.title = request.POST.get('title', goal.title)
        goal.description = request.POST.get('description', goal.description)
        goal.target_date = request.POST.get('target_date', goal.target_date)
        goal.priority = request.POST.get('priority', goal.priority)
        goal.status = request.POST.get('status', goal.status)
        
        progress = request.POST.get('progress')
        if progress is not None:
            try:
                goal.progress = int(progress)
            except ValueError:
                pass
        
        goal.save()
        messages.success(request, 'Цель обновлена!')
    
    return redirect('chronocalendar:targets')

@login_required
def delete_goal(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id, user=request.user)
    
    if request.method == 'POST':
        goal_title = goal.title
        goal.delete()
        messages.success(request, f'Цель "{goal_title}" удалена!')
    
    return redirect('chronocalendar:targets')

@login_required
def update_goal_progress(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id, user=request.user)
    
    if request.method == 'POST':
        progress = request.POST.get('progress')
        if progress is not None:
            try:
                progress_value = int(progress)
                if 0 <= progress_value <= 100:
                    goal.progress = progress_value
                    
                    if progress_value == 100:
                        goal.status = 'completed'
                    elif progress_value > 0 and goal.status == 'not_started':
                        goal.status = 'in_progress'
                    
                    goal.save()
                    messages.success(request, 'Прогресс обновлен!')
            except ValueError:
                messages.error(request, 'Некорректное значение прогресса')
    
    return redirect('chronocalendar:targets')

@login_required
def notes(request):
    notes_list = Note.objects.filter(user=request.user)
    
    search_query = request.GET.get('search', '')
    if search_query:
        notes_list = notes_list.filter(
            Q(title__icontains=search_query) | 
            Q(content__icontains=search_query)
        )
    
    category = request.GET.get('category', 'all')
    if category != 'all':
        if category == 'important':
            notes_list = notes_list.filter(is_important=True)
        else:
            notes_list = notes_list.filter(category=category)
    
    sort_by = request.GET.get('sort', 'newest')
    if sort_by == 'oldest':
        notes_list = notes_list.order_by('created_at')
    elif sort_by == 'title':
        notes_list = notes_list.order_by('title')
    else:
        notes_list = notes_list.order_by('-created_at')
    
    return render(request, 'chronocalendar/notes.html', {
        'notes': notes_list,
        'search_query': search_query,
        'current_category': category,
        'current_sort': sort_by
    })

@login_required
def create_note(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        category = request.POST.get('category', 'personal')
        is_important = request.POST.get('is_important') == 'on'
        
        if title and content:
            Note.objects.create(
                user=request.user,
                title=title,
                content=content,
                category=category,
                is_important=is_important
            )
            
            current_streak = update_user_streak(request.user, 'note_created')
            
            messages.success(request, f'Заметка создана! 🎉 Серия: {current_streak} дней')
        else:
            messages.error(request, 'Заполните все поля')
    
    return redirect('chronocalendar:notes')

@login_required
def update_note(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    
    if request.method == 'POST':
        note.title = request.POST.get('title')
        note.content = request.POST.get('content')
        note.category = request.POST.get('category', 'personal')
        note.is_important = request.POST.get('is_important') == 'on'
        note.save()
        messages.success(request, 'Заметка обновлена!')
    
    return redirect('chronocalendar:notes')

@login_required
def delete_note(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    
    if request.method == 'POST':
        note.delete()
        messages.success(request, 'Заметка удалена!')
    
    return redirect('chronocalendar:notes')

@login_required
def toggle_note_importance(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    note.is_important = not note.is_important
    note.save()
    
    action = "добавлена в важные" if note.is_important else "убрана из важных"
    messages.success(request, f'Заметка {action}!')
    
    return redirect('chronocalendar:notes')

@login_required
def files(request):
    user_files = UserFile.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, 'chronocalendar/files.html', {'user_files': user_files})

@login_required
def upload_file(request):
    if request.method == 'POST' and request.FILES.get('file'):
        uploaded_file = request.FILES['file']
        description = request.POST.get('description', '')
        
        user_file = UserFile(
            user=request.user,
            file=uploaded_file,
            name=uploaded_file.name,
            description=description
        )
        user_file.save()
        
        current_streak = update_user_streak(request.user, 'file_upload')
        
        messages.success(request, f'Файл "{uploaded_file.name}" успешно загружен! 🎉 Серия: {current_streak} дней')
        return redirect('chronocalendar:files')
    
    messages.error(request, 'Ошибка при загрузке файла')
    return redirect('chronocalendar:files')

@login_required
def delete_file(request, file_id):
    from django.shortcuts import get_object_or_404
    user_file = get_object_or_404(UserFile, id=file_id, user=request.user)
    
    if request.method == 'POST':
        file_name = user_file.name
        user_file.delete()
        messages.success(request, f'Файл "{file_name}" удален!')
        return redirect('chronocalendar:files')
    
    return redirect('chronocalendar:files')

@login_required
def download_file(request, file_id):
    from django.shortcuts import get_object_or_404
    user_file = get_object_or_404(UserFile, id=file_id, user=request.user)
    response = HttpResponse(user_file.file, content_type='application/force-download')
    response['Content-Disposition'] = f'attachment; filename="{user_file.name}"'
    return response

@login_required
def create_event(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        date = request.POST.get('date')
        time = request.POST.get('time')
        color = request.POST.get('color', '#667eea')
        
        if title and date:
            event = CalendarEvent(
                user=request.user,
                title=title,
                description=description,
                date=date,
                color=color
            )
            
            if time:
                event.time = time
                
            event.save()
            
            current_streak = update_user_streak(request.user, 'event_created')
            
            messages.success(request, f'Событие добавлено в календарь! 🎉 Серия: {current_streak} дней')
    
    return redirect('chronocalendar:home')

@login_required
def get_events(request, year, month):
    events = CalendarEvent.objects.filter(
        user=request.user,
        date__year=year,
        date__month=month
    ).values('id', 'title', 'description', 'date', 'time', 'color')
    
    events_list = []
    for event in events:
        events_list.append({
            'id': event['id'],
            'title': event['title'],
            'description': event['description'],
            'date': event['date'].isoformat(),
            'time': event['time'].isoformat() if event['time'] else None,
            'color': event['color']
        })
    
    return JsonResponse({'events': events_list})

@login_required
def delete_event(request, event_id):
    from django.shortcuts import get_object_or_404
    event = get_object_or_404(CalendarEvent, id=event_id, user=request.user)
    
    if request.method == 'POST':
        event_title = event.title
        event.delete()
        messages.success(request, f'Событие "{event_title}" удалено!')
    
    return redirect('chronocalendar:home')

@login_required
def create_task(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        priority = request.POST.get('priority', 'medium')
        
        if title:
            task = Task(user=request.user, title=title, priority=priority)
            task.save()
            
            current_streak = update_user_streak(request.user, 'task_created')
            
            messages.success(request, f'Задача добавлена! 🎉 Серия: {current_streak} дней')
    
    return redirect('chronocalendar:home')

@login_required
def change_task_priority(request, task_id):
    from django.shortcuts import get_object_or_404
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        new_priority = request.POST.get('priority')
        if new_priority in ['low', 'medium', 'high']:
            task.priority = new_priority
            task.save()
            messages.success(request, 'Приоритет задачи обновлен!')
    
    return redirect('chronocalendar:home')

@login_required
def toggle_task(request, task_id):
    from django.shortcuts import get_object_or_404
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.completed = not task.completed
    task.save()
    return redirect('chronocalendar:home')

@login_required
def delete_task(request, task_id):
    from django.shortcuts import get_object_or_404
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.delete()
    messages.success(request, 'Задача удалена!')
    return redirect('chronocalendar:home')

def update_user_streak(user, activity_type):
    streak, created = SurikatStreak.objects.get_or_create(user=user)
    streak.update_streak(activity_type)
    return streak.current_streak

@login_required
def get_streak_info(request):
    streak, created = SurikatStreak.objects.get_or_create(user=request.user)
    
    return JsonResponse({
        'current_streak': streak.current_streak,
        'longest_streak': streak.longest_streak,
        'total_activities': streak.total_activities,
        'last_activity_date': streak.last_activity_date.isoformat()
    })