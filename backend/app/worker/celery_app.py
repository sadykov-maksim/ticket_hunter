from celery import Celery

from app.config import settings

celery_app = Celery(
    "ticket_hunter",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.worker.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "monitor-active-events": {
            "task": "app.worker.tasks.monitor_active_events",
            "schedule": 30.0,
        },
        "expire-started-events": {
            "task": "app.worker.tasks.expire_started_events",
            "schedule": 300.0,
        },
    },
)
