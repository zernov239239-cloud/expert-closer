from celery import Celery
from celery.schedules import crontab
from app.settings import settings

celery_app = Celery(
    "expert_closer",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.workers.tasks_parsing",
        "app.workers.tasks_analytics",
        "app.workers.tasks_outreach",
        "app.workers.tasks_sheets"
    ]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 минут
    task_soft_time_limit=25 * 60,  # 25 минут
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
)

# Периодические задачи
celery_app.conf.beat_schedule = {
    "reset-daily-account-stats": {
        "task": "app.workers.tasks_parsing.reset_daily_account_stats",
        "schedule": crontab(hour=0, minute=0),
    },
    "sync-all-to-sheets": {
        "task": "app.workers.tasks_sheets.sync_all_experts_to_sheets",
        "schedule": crontab(minute="*/30"),  # Каждые 30 минут
    },
    "send-call-reminders": {
        "task": "app.workers.tasks_outreach.send_call_reminders",
        "schedule": crontab(minute="*/15"),  # Каждые 15 минут
    },
    "update-scores": {
        "task": "app.workers.tasks_analytics.update_all_scores",
        "schedule": crontab(hour="*/6"),  # Каждые 6 часов
    },
    "check-stuck-dialogs": {
        "task": "app.workers.tasks_outreach.check_stuck_dialogs",
        "schedule": crontab(hour="*/2"),  # Каждые 2 часа
    },
}