from django.apps import AppConfig


class MeerkatCalendarConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'meerkat_calendar'
    verbose_name = 'MeerkatMind · Календарь'
    # Keep the existing database tables, permissions and migration history.
    label = 'chronocalendar'
