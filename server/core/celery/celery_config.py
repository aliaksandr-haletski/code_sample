from celery import Celery
from datetime import timedelta
from celery.schedules import crontab
from server.config import Settings


class CeleryConfig:
    def __init__(self):
        settings = Settings()
        self.broker_url = settings.CELERY_BROKER_URL
        self.result_backend = settings.CELERY_RESULT_BACKEND
        self.redbeat_redis_url = settings.REDBEAT_REDIS_URL
    
    task_serializer = "json"
    result_serializer = "json"
    accept_content = ["json"]
    timezone = "UTC"
    enable_utc = True


def create_celery_app():
    config = CeleryConfig()
    celery_app = Celery(
        __name__,
        broker=config.broker_url,
        backend=config.result_backend,
    )
    celery_app.config_from_object(config)
    return celery_app


celery_app = create_celery_app()

CELERY_BEAT_SCHEDULE = {
    "calculate_session_daily_stats_daily": {
        "task": "calculate_session_daily_stats_periodic",
        "schedule": crontab(hour=1, minute=0),
        "args": (),
    },
    "calculate_user_retention_daily": {
        "task": "calculate_user_retention_daily",
        "schedule": crontab(hour=2, minute=30),
        "args": (),
    },
    "close_inactive_sessions": {
        "task": "close_inactive_sessions",
        "schedule": timedelta(minutes=5),
        "args": (),
    },
    "cleanup_old_background_tasks": {
        "task": "cleanup_old_background_tasks",
        "schedule": crontab(hour=3, minute=0),
        "args": (),
    },
}
