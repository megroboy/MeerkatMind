from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import connection, models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone

from .file_types import file_kind


class UserFile(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='user_files/%Y/%m/%d/')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_size = models.BigIntegerField(default=0)

    @property
    def kind(self):
        return file_kind(self.name)

    @classmethod
    def used_bytes(cls, user):
        return cls.objects.filter(user=user).aggregate(size=models.Sum('file_size', default=0))['size']

    @classmethod
    @transaction.atomic
    def store_upload(cls, user, upload, description):
        if connection.features.has_select_for_update:
            User.objects.select_for_update().get(pk=user.pk)
        # Reserve the bytes first. On SQLite this acquires the write lock before
        # the sum is read. An over-quota reservation rolls back before any file is stored.
        item = cls.objects.create(user=user, name=upload.name, description=description,
                                  file_size=upload.size)
        if cls.used_bytes(user) > settings.USER_STORAGE_LIMIT:
            raise ValidationError(_('Недостаточно места в хранилище. Удалите ненужные файлы и повторите загрузку.'))
        item.file = upload
        item.save(update_fields=['file'])
        return item
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if self.file:
            self.file_size = self.file.size
        super().save(*args, **kwargs)


@receiver(post_delete, sender=UserFile)
def remove_deleted_upload(sender, instance, using, **kwargs):
    if not instance.file:
        return
    storage, name = instance.file.storage, instance.file.name

    def remove_if_unused():
        if not sender.objects.using(using).filter(file=name).exists():
            storage.delete(name)

    # Keep the upload intact if the database transaction rolls back.
    transaction.on_commit(remove_if_unused, using=using)


class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', _('🟢 Низкий')),
        ('medium', _('🟡 Средний')),
        ('high', _('🔴 Высокий')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    completed = models.BooleanField(default=False)
    priority = models.CharField(
        max_length=10, 
        choices=PRIORITY_CHOICES, 
        default='medium'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title
    

class CalendarEvent(models.Model):
    COLOR_CHOICES = [
        ('#667eea', _('Синий')),
        ('#ff6b6b', _('Красный')),
        ('#51cf66', _('Зеленый')),
        ('#ffd43b', _('Желтый')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, verbose_name=_('Название'))
    description = models.TextField(blank=True, verbose_name=_('Описание'))
    date = models.DateField(verbose_name=_('Дата'))
    time = models.TimeField(null=True, blank=True, verbose_name=_('Время'))
    color = models.CharField(max_length=7, choices=COLOR_CHOICES, default='#667eea', verbose_name=_('Цвет'))
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.date}"
    
    class Meta:
        ordering = ['date', 'time']

class Goal(models.Model):
    STATUS_CHOICES = [
        ('in_progress', _('В процессе')),
        ('completed', _('Завершено')),
        ('not_started', _('Не начато')),
    ]
    
    PRIORITY_CHOICES = [
        ('low', _('Низкий')),
        ('medium', _('Средний')),
        ('high', _('Высокий')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=60, verbose_name=_('Название цели'))
    description = models.TextField(blank=True, verbose_name=_('Описание'))
    target_date = models.DateField(verbose_name=_('Срок выполнения'))
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='not_started',
        verbose_name=_('Статус')
    )
    priority = models.CharField(
        max_length=10, 
        choices=PRIORITY_CHOICES, 
        default='medium',
        verbose_name=_('Приоритет')
    )
    progress = models.IntegerField(
        default=0,
        verbose_name=_('Прогресс (%)')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    def save(self, *args, **kwargs):
        if not 0 <= self.progress <= 100:
            raise ValidationError(_('Прогресс должен быть от 0 до 100%.'))
        self.status = 'completed' if self.progress == 100 else 'in_progress' if self.progress else 'not_started'
        fields = kwargs.get('update_fields')
        if fields and 'progress' in fields:
            kwargs['update_fields'] = set(fields) | {'status'}
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']

class NoteGroup(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=32)
    name_key = models.CharField(max_length=96, editable=False)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'name_key'], name='unique_user_note_group')
        ]

    def save(self, *args, **kwargs):
        self.name = ' '.join(self.name.split())
        self.name_key = self.name.casefold()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Note(models.Model):
    TITLE_LIMIT = 30

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=TITLE_LIMIT)
    content = models.TextField()
    group = models.ForeignKey(NoteGroup, null=True, blank=True, on_delete=models.SET_NULL)
    is_important = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']

class SurikatStreak(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='surikat_streak')
    current_streak = models.IntegerField(default=0)
    longest_streak = models.IntegerField(default=0)
    last_activity_date = models.DateField(auto_now_add=True)
    total_activities = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.user.username} - {self.current_streak} дней"
    
    def update_streak(self, activity_type):
        today = timezone.localdate()
        
        gap = (today - self.last_activity_date).days
        if not self.total_activities or gap > 1:
            self.current_streak = 1
        elif gap == 1:
            self.current_streak += 1
        
        if self.current_streak > self.longest_streak:
            self.longest_streak = self.current_streak
            
        self.last_activity_date = today
        self.total_activities += 1
        self.save()
        
        UserActivity.objects.create(
            user=self.user,
            activity_type=activity_type,
            streak_count=self.current_streak
        )

class UserActivity(models.Model):
    ACTIVITY_CHOICES = [
        ('file_upload', _('Загрузка файла')),
        ('goal_created', _('Создание цели')),
        ('goal_updated', _('Обновление цели')),
        ('note_created', _('Создание заметки')),
        ('task_created', _('Создание задачи')),
        ('event_created', _('Создание события')),
        ('login', _('Вход в систему')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_CHOICES)
    streak_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_activity_type_display()} - {self.streak_count}"
