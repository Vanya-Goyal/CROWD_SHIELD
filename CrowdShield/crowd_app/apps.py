from django.apps import AppConfig


class CrowdAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'crowd_app'

    def ready(self):
        import crowd_app.signals  # noqa