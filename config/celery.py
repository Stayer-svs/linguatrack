import os
from celery import Celery
from celery.schedules import crontab
from celery import platforms

# Исправление для Windows
platforms.C_FORCE_ROOT = True


# Установка переменной окружения для Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

# Используем настройки Django для Celery
app.config_from_object('django.conf:settings', namespace='CELERY')

# Автоматическое обнаружение задач в приложениях
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

app.conf.beat_schedule = {
    'send-daily-reminders': {
        'task': 'cards.tasks.send_daily_reminders',
        'schedule': crontab(hour=9, minute=0),  # Каждый день в 9:00
    },
    'send-weekly-progress': {
        'task': 'cards.tasks.send_weekly_progress',
        'schedule': crontab(day_of_week=1, hour=10, minute=0),  # Каждый понедельник в 10:00
    },
}
