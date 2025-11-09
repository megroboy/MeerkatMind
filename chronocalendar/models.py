from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

class UserFile(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='user_files/%Y/%m/%d/')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_size = models.BigIntegerField(default=0)
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if self.file:
            self.file_size = self.file.size
        super().save(*args, **kwargs)

class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', '🟢 Низкий'),
        ('medium', '🟡 Средний'),
        ('high', '🔴 Высокий'),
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
    
    def get_priority_icon(self):
        icons = {
            'low': '🟢',
            'medium': '🟡', 
            'high': '🔴'
        }
        return icons.get(self.priority, '🟡')

class CalendarEvent(models.Model):
    COLOR_CHOICES = [
        ('#667eea', 'Синий'),
        ('#ff6b6b', 'Красный'),
        ('#51cf66', 'Зеленый'),
        ('#ffd43b', 'Желтый'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    date = models.DateField(verbose_name='Дата')
    time = models.TimeField(null=True, blank=True, verbose_name='Время')
    color = models.CharField(max_length=7, choices=COLOR_CHOICES, default='#667eea', verbose_name='Цвет')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.date}"
    
    class Meta:
        ordering = ['date', 'time']

class Goal(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'В процессе'),
        ('completed', 'Завершено'),
        ('not_started', 'Не начато'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Низкий'),
        ('medium', 'Средний'),
        ('high', 'Высокий'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=15, verbose_name='Название цели')
    description = models.TextField(blank=True, verbose_name='Описание')
    target_date = models.DateField(verbose_name='Срок выполнения')
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='not_started',
        verbose_name='Статус'
    )
    priority = models.CharField(
        max_length=10, 
        choices=PRIORITY_CHOICES, 
        default='medium',
        verbose_name='Приоритет'
    )
    progress = models.IntegerField(
        default=0,
        verbose_name='Прогресс (%)'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    def get_status_class(self):
        status_classes = {
            'in_progress': 'in-progress',
            'completed': 'completed',
            'not_started': 'not-started'
        }
        return status_classes.get(self.status, 'not-started')
    
    def get_priority_icon(self):
        icons = {
            'low': '🟢',
            'medium': '🟡',
            'high': '🔴'
        }
        return icons.get(self.priority, '🟡')
    
    def is_overdue(self):
        return self.target_date < timezone.now().date() and self.status != 'completed'
    
    class Meta:
        ordering = ['-created_at']

class Note(models.Model):
    CATEGORY_CHOICES = [
        ('work', 'Работа'),
        ('personal', 'Личное'), 
        ('ideas', 'Идеи'),
        ('study', 'Учеба'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=15)
    content = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='personal')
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
        today = timezone.now().date()
        
        if self.last_activity_date == today - timezone.timedelta(days=1):
            self.current_streak += 1
        elif self.last_activity_date < today - timezone.timedelta(days=1):
            self.current_streak = 1
        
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
        ('file_upload', 'Загрузка файла'),
        ('goal_created', 'Создание цели'),
        ('goal_updated', 'Обновление цели'),
        ('note_created', 'Создание заметки'),
        ('task_created', 'Создание задачи'),
        ('event_created', 'Создание события'),
        ('login', 'Вход в систему'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_CHOICES)
    streak_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_activity_type_display()} - {self.streak_count}"