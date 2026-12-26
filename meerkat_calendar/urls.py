from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views

app_name = 'meerkat_calendar'

urlpatterns = [
    path('', views.home, name='home'),
    path('files/', views.files, name='files'),
    path('targets/', views.targets, name='targets'),
    path('notes/', views.notes, name='notes'),
    path('notes/groups/create/', views.save_note_group, name='create_note_group'),
    path('notes/groups/<int:group_id>/rename/', views.save_note_group, name='rename_note_group'),
    path('notes/groups/<int:group_id>/delete/', views.delete_note_group, name='delete_note_group'),
    path('files/upload/', views.upload_file, name='upload_file'),
    path('files/delete/<int:file_id>/', views.delete_file, name='delete_file'),
    path('files/download/<int:file_id>/', views.download_file, name='download_file'),
    path('tasks/create/', views.create_task, name='create_task'),
    path('tasks/toggle/<int:task_id>/', views.toggle_task, name='toggle_task'),
    path('tasks/delete/<int:task_id>/', views.delete_task, name='delete_task'),
    path('tasks/change-priority/<int:task_id>/', views.change_task_priority, name='change_task_priority'),
    path('events/create/', views.create_event, name='create_event'),
    path('events/update/<int:event_id>/', views.update_event, name='update_event'),
    path('events/delete/<int:event_id>/', views.delete_event, name='delete_event'),
    path('events/api/<int:year>/<int:month>/', views.get_events, name='get_events'),
    path('goals/create/', views.create_goal, name='create_goal'),
    path('goals/update/<int:goal_id>/', views.update_goal, name='update_goal'),
    path('goals/delete/<int:goal_id>/', views.delete_goal, name='delete_goal'),
    path('goals/update-progress/<int:goal_id>/', views.update_goal_progress, name='update_goal_progress'),
    path('notes/create/', views.create_note, name='create_note'),
    path('notes/update/<int:note_id>/', views.update_note, name='update_note'),
    path('notes/delete/<int:note_id>/', views.delete_note, name='delete_note'),
    path('notes/toggle-importance/<int:note_id>/', views.toggle_note_importance, name='toggle_note_importance'),
    path('streak/info/', views.get_streak_info, name='get_streak_info'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
