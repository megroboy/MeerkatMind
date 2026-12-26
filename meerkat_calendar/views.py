import re
from collections import Counter
from random import choice

from django.utils.translation import gettext as _
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import filesizeformat
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers

from .file_types import FILE_TYPES
from .models import CalendarEvent, Goal, Note, NoteGroup, SurikatStreak, Task, UserFile


def is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def action_response(request, destination, **extra):
    if not is_ajax(request):
        return redirect(destination)
    notices = list(messages.get_messages(request))
    errors = [str(m) for m in notices if m.level >= messages.ERROR]
    if errors:
        return JsonResponse({'error': ' '.join(errors), **extra}, status=400)
    return JsonResponse({'message': ' '.join(map(str, notices)), **extra})


@login_required
@vary_on_headers('X-Requested-With')
def home(request):
    tasks = Task.objects.filter(user=request.user).order_by('-created_at')
    
    if is_ajax(request) and request.GET.get('section') != 'recent':
        return render(request, 'meerkat_calendar/task_list.html', {'tasks': tasks})
    recent_files = UserFile.objects.filter(user=request.user).order_by('-uploaded_at', '-pk')[:3]
    storage = storage_summary(UserFile.used_bytes(request.user))
    if is_ajax(request):
        return render(request, 'meerkat_calendar/recent_files.html', {'recent_files': recent_files, 'storage': storage})
    return render(request, 'meerkat_calendar/home.html', {
        'streak': streak_info(request.user),
        'streak_steps': range(STREAK_START),
        'greeting': choice((_('Привет'), _('Здравствуй'), _('Добро пожаловать'), _('С возвращением'),
                            _('Рады тебя видеть'), _('Приятно видеть тебя снова'))),
        'event_colors': CalendarEvent.COLOR_CHOICES,
        'event_times': ('09:00', '12:00', '18:00'),
        'recent_files': recent_files,
        'storage': storage,
        'tasks': tasks,
    })


@login_required
@vary_on_headers('X-Requested-With')
def targets(request):
    goals = list(Goal.objects.filter(user=request.user).order_by('-created_at', '-pk'))
    
    template = 'meerkat_calendar/goal_list.html' if is_ajax(request) else 'meerkat_calendar/targets.html'
    return render(request, template, {
        'goals': goals,
        'today': timezone.localdate(),
        'title_limit': Goal._meta.get_field('title').max_length,
        'total_goals': len(goals),
        'active_goals': sum(goal.status == 'in_progress' for goal in goals),
        'completed_goals': sum(goal.status == 'completed' for goal in goals),
    })

@login_required
def create_goal(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '')
        target_date = request.POST.get('target_date')
        priority = request.POST.get('priority', 'medium')
        
        if title and target_date:
            goal = Goal(
                user=request.user,
                title=title,
                description=description,
                target_date=target_date,
                priority=priority,
                progress=request.POST.get('progress', 0),
            )
            try:
                goal.full_clean()
                if goal.target_date < timezone.localdate():
                    raise ValidationError(_('Выберите сегодняшний день или более позднюю дату.'))
                goal.save()
            except ValidationError as error:
                messages.error(request, ' '.join(error.messages))
                return action_response(request, 'meerkat_calendar:targets')
            
            update_user_streak(request.user, 'goal_created')
            
            messages.success(request, _('Цель создана!'))
            return action_response(request, 'meerkat_calendar:targets', saved_goal=goal.pk)
        else:
            messages.error(request, _('Заполните обязательные поля'))
    
    return action_response(request, 'meerkat_calendar:targets')

@login_required
def update_goal(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id, user=request.user)
    
    if request.method == 'POST':
        goal.title = request.POST.get('title', goal.title).strip()
        goal.description = request.POST.get('description', goal.description)
        goal.target_date = request.POST.get('target_date', goal.target_date)
        goal.priority = request.POST.get('priority', goal.priority)
        goal.progress = request.POST.get('progress', goal.progress)
        try:
            goal.full_clean()
            goal.save()
        except ValidationError as error:
            messages.error(request, ' '.join(error.messages))
            return action_response(request, 'meerkat_calendar:targets')
        messages.success(request, _('Цель обновлена!'))
        return action_response(request, 'meerkat_calendar:targets', saved_goal=goal.pk)
    
    return action_response(request, 'meerkat_calendar:targets')

@login_required
def delete_goal(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id, user=request.user)
    
    if request.method == 'POST':
        goal_title = goal.title
        goal.delete()
        messages.success(request, _('Цель "%(value)s" удалена!') % {'value': goal_title})
    
    return action_response(request, 'meerkat_calendar:targets')

@login_required
@require_POST
def update_goal_progress(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id, user=request.user)
    try:
        goal.progress = int(request.POST.get('progress', ''))
        goal.save(update_fields=['progress', 'updated_at'])
    except (ValueError, ValidationError):
        return JsonResponse({'error': _('Укажите прогресс от 0 до 100%.')}, status=400)
    return JsonResponse({'progress': goal.progress, 'status': goal.status})


@login_required
@vary_on_headers('X-Requested-With')
def notes(request):
    notes_list = Note.objects.filter(user=request.user).select_related('group')
    groups = list(NoteGroup.objects.filter(user=request.user))
    
    search_query = request.GET.get('search', '').strip()
    if search_query:
        # SQLite LIKE ignores case only for ASCII. Django's SQLite regex supports Unicode.
        literal = re.escape(search_query)
        notes_list = notes_list.filter(
            Q(title__iregex=literal) | Q(content__iregex=literal)
        )
    
    category = request.GET.get('category', 'all')
    active_group = next((group for group in groups if str(group.pk) == category), None)
    if category == 'important':
        notes_list = notes_list.filter(is_important=True)
    elif active_group:
        notes_list = notes_list.filter(group=active_group)
    else:
        category = 'all'
    
    sort_by = request.GET.get('sort', 'newest')
    if sort_by == 'oldest':
        notes_list = notes_list.order_by('created_at')
    elif sort_by == 'title':
        notes_list = notes_list.order_by('title')
    else:
        notes_list = notes_list.order_by('-created_at')
    
    template = 'meerkat_calendar/note_list.html' if is_ajax(request) else 'meerkat_calendar/notes.html'
    return render(request, template, {
        'notes': notes_list,
        'note_title_limit': Note.TITLE_LIMIT,
        'groups': groups,
        'active_group': active_group,
        'search_query': search_query,
        'current_category': category,
        'current_sort': sort_by
    })


@login_required
@require_POST
def save_note_group(request, group_id=None):
    group = (get_object_or_404(NoteGroup, pk=group_id, user=request.user)
             if group_id is not None else NoteGroup(user=request.user))
    name = ' '.join(request.POST.get('name', '').split())
    if not name or len(name) > 32:
        messages.error(request, _('Введите название группы от 1 до 32 символов.'))
    elif name.casefold() in {'все', 'важные', 'без группы', 'all', 'important', 'ungrouped'}:
        messages.error(request, _('Это название зарезервировано. Выберите другое.'))
    else:
        group.name = name
        try:
            with transaction.atomic():
                group.save()
        except IntegrityError:
            messages.error(request, _('У вас уже есть группа с таким названием.'))
        else:
            messages.success(request, _('Группа переименована') if group_id else _('Группа создана'))
            return action_response(request, 'meerkat_calendar:notes', category=str(group.pk))
    return action_response(request, 'meerkat_calendar:notes')


@login_required
@require_POST
def delete_note_group(request, group_id):
    group = get_object_or_404(NoteGroup, pk=group_id, user=request.user)
    group.delete()
    messages.success(request, _('Группа удалена. Заметки сохранены.'))
    return action_response(request, 'meerkat_calendar:notes', category='all')


@login_required
@require_POST
def create_note(request):
    return save_note(request, Note(user=request.user))


@login_required
@require_POST
def update_note(request, note_id):
    return save_note(request, get_object_or_404(Note, id=note_id, user=request.user))


def save_note(request, note):
    creating = note.pk is None
    note.title = request.POST.get('title', '').strip()
    note.content = request.POST.get('content', note.content or '')
    note.is_important = request.POST.get('is_important') == 'on'
    group_id = request.POST.get('group', '')
    note.group = None
    if group_id:
        if group_id.isascii() and group_id.isdecimal() and len(group_id) <= 18:
            note.group = NoteGroup.objects.filter(user=request.user, pk=group_id).first()
        if not note.group:
            messages.error(request, _('Группа недоступна. Выберите другую группу.'))
            return action_response(request, 'meerkat_calendar:notes')
    if not note.title or len(note.title) > Note.TITLE_LIMIT:
        messages.error(request, _('Введите заголовок от 1 до %(value)s символов.') % {'value': Note.TITLE_LIMIT})
        return action_response(request, 'meerkat_calendar:notes')
    note.save()
    if creating:
        update_user_streak(request.user, 'note_created')
        messages.success(request, _('Заметка создана!'))
        return action_response(request, 'meerkat_calendar:notes', created_note={
            'id': note.pk, 'group': note.group_id, 'important': note.is_important,
        })
    messages.success(request, _('Заметка обновлена!'))
    return action_response(request, 'meerkat_calendar:notes')


@login_required
def delete_note(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    
    if request.method == 'POST':
        note.delete()
        messages.success(request, _('Заметка удалена!'))
    
    return action_response(request, 'meerkat_calendar:notes')

@login_required
@require_POST
def toggle_note_importance(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    note.is_important = not note.is_important
    note.save()
    
    action = _("добавлена в важные") if note.is_important else _("убрана из важных")
    messages.success(request, _('Заметка %(value)s!') % {'value': action})
    
    return action_response(request, 'meerkat_calendar:notes')

def storage_summary(used):
    limit = settings.USER_STORAGE_LIMIT
    available = max(0, limit - used)
    return {'used': used, 'limit': limit, 'available': available, 'free_label': filesizeformat(available)}


@login_required
@vary_on_headers('X-Requested-With')
def files(request):
    user_files = list(UserFile.objects.filter(user=request.user).order_by('-uploaded_at', '-pk'))
    sizes = Counter()
    counts = Counter()
    for item in user_files:
        sizes[item.kind] += item.file_size
        counts[item.kind] += 1
    groups = [{'kind': kind, 'title': FILE_TYPES[kind][0], 'size': size, 'count': counts[kind]}
              for kind, size in sizes.most_common()]
    template = 'meerkat_calendar/file_list.html' if is_ajax(request) else 'meerkat_calendar/files.html'
    return render(request, template, {
        'user_files': user_files, 'groups': groups, 'storage': storage_summary(sum(sizes.values())),
    })

@login_required
@require_POST
def upload_file(request):
    upload = request.FILES.get('file')
    if not upload:
        messages.error(request, _('Выберите файл для загрузки.'))
    else:
        try:
            item = UserFile.store_upload(request.user, upload, request.POST.get('description', '').strip())
        except ValidationError as error:
            messages.error(request, ' '.join(error.messages))
        else:
            update_user_streak(request.user, 'file_upload')
            messages.success(request, _('Файл «%(value)s» загружен!') % {'value': item.name})
            return action_response(request, 'meerkat_calendar:files', uploaded=item.pk)
    return action_response(request, 'meerkat_calendar:files', storage=storage_summary(UserFile.used_bytes(request.user)))

@login_required
def delete_file(request, file_id):
    user_file = get_object_or_404(UserFile, id=file_id, user=request.user)
    
    if request.method == 'POST':
        file_name = user_file.name
        user_file.delete()
        messages.success(request, _('Файл "%(value)s" удален!') % {'value': file_name})
        return action_response(request, 'meerkat_calendar:files')
    
    return action_response(request, 'meerkat_calendar:files')

@login_required
def download_file(request, file_id):
    user_file = get_object_or_404(UserFile, id=file_id, user=request.user)
    try:
        stream = user_file.file.open('rb')
    except FileNotFoundError:
        raise Http404(_('Файл не найден.'))
    return FileResponse(stream, as_attachment=True, filename=user_file.name, content_type='application/octet-stream')

@login_required
@require_POST
def create_event(request):
    return save_event(request, CalendarEvent(user=request.user))


@login_required
@require_POST
def update_event(request, event_id):
    event = get_object_or_404(CalendarEvent, id=event_id, user=request.user)
    return save_event(request, event)


def save_event(request, event):
    new = event.pk is None
    event.title = request.POST.get('title', '').strip()
    event.description = request.POST.get('description', '').strip()
    event.date = request.POST.get('date')
    event.time = request.POST.get('time') or None
    event.color = request.POST.get('color', event.color)
    try:
        event.full_clean()
    except ValidationError as error:
        messages.error(request, ' '.join(error.messages))
        return action_response(request, 'meerkat_calendar:home')
    event.save()
    if new:
        update_user_streak(request.user, 'event_created')
    messages.success(request, _('Событие добавлено') if new else _('Изменения сохранены'))
    return action_response(request, 'meerkat_calendar:home')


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
    event = get_object_or_404(CalendarEvent, id=event_id, user=request.user)
    
    if request.method == 'POST':
        event_title = event.title
        event.delete()
        messages.success(request, _('Событие "%(value)s" удалено!') % {'value': event_title})
    
    return action_response(request, 'meerkat_calendar:home')

@login_required
def create_task(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        priority = request.POST.get('priority', 'medium')
        
        if title:
            task = Task(user=request.user, title=title, priority=priority)
            task.save()
            
            update_user_streak(request.user, 'task_created')
            
            messages.success(request, _('Задача добавлена!'))
    
    return action_response(request, 'meerkat_calendar:home')

@login_required
def change_task_priority(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        new_priority = request.POST.get('priority')
        if new_priority in ['low', 'medium', 'high']:
            task.priority = new_priority
            task.save(update_fields=['priority'])
            messages.success(request, _('Приоритет задачи обновлен!'))
    
    return action_response(request, 'meerkat_calendar:home')

@login_required
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    ajax = is_ajax(request)
    if ajax:
        completed = request.POST.get('completed')
        if completed not in ('true', 'false'):
            return JsonResponse({'error': _('Некорректный статус задачи.')}, status=400)
        task.completed = completed == 'true'
    else:
        task.completed = not task.completed
    task.save(update_fields=['completed'])
    if ajax:
        return JsonResponse({'completed': task.completed})
    return action_response(request, 'meerkat_calendar:home')

@login_required
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.delete()
    messages.success(request, _('Задача удалена!'))
    return action_response(request, 'meerkat_calendar:home')

def update_user_streak(user, activity_type):
    streak, _created = SurikatStreak.objects.get_or_create(user=user)
    streak.update_streak(activity_type)


STREAK_START = 3


def streak_info(user):
    streak = SurikatStreak.objects.filter(user=user).first() or SurikatStreak(user=user)
    gap = (timezone.localdate() - streak.last_activity_date).days if streak.last_activity_date else 0
    days = streak.current_streak if gap <= 1 else 0
    if not streak.total_activities:
        state = 'new'
    elif gap > 1:
        state = 'broken'
    elif gap == 1:
        state = 'paused'
    elif days < STREAK_START:
        state = 'starting'
    else:
        state = 'active'
    return {
        'state': state,
        'threshold': STREAK_START,
        'progress_days': days,
        'current_streak': days if days >= STREAK_START else 0,
        'longest_streak': streak.longest_streak if streak.longest_streak >= STREAK_START else 0,
        'total_activities': streak.total_activities,
        'last_activity_date': streak.last_activity_date.isoformat() if streak.total_activities else None,
    }


@login_required
def get_streak_info(request):
    return JsonResponse(streak_info(request.user))
