from django.apps import AppConfig


class MeerkatSiteConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'meerkat_site'
    verbose_name = 'MeerkatMind · Сайт'
    # Keep the existing database tables, permissions and migration history.
    label = 'chronosite'
