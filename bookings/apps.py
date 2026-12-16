from django.apps import AppConfig


class BookingsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "bookings"

    def ready(self):
        # app 啟動時 import，@receiver 才會把門鈴裝上去（不 import 就不會響）
        from . import signals  # noqa: F401
