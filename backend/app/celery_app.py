"""
Celery configuration
For background tasks like monitoring expired leads
"""
from celery import Celery
from celery.schedules import crontab
from app.config import settings

# Create Celery app
celery_app = Celery(
    "lead_injector",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
)

# Beat schedule (periodic tasks)
celery_app.conf.beat_schedule = {
    "check-expired-leads": {
        "task": "app.tasks.check_expired_leads",
        "schedule": crontab(minute="*/5"),  # Every 5 minutes
    },
    "cleanup-old-logs": {
        "task": "app.tasks.cleanup_old_logs",
        "schedule": crontab(hour=3, minute=0),  # Daily at 3 AM
    },
}

# Auto-discover tasks
celery_app.autodiscover_tasks(["app"])
