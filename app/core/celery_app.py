from celery import Celery
from app.config import settings

def create_celery_app():
    celery_app = Celery(
        "report_generation",
        broker=settings.redis_url_broker,
        backend=settings.redis_url_backend,
        include=['app.tasks.report_tasks']
    )

    celery_app.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        broker_connection_retry_on_startup=True,
        task_default_queue='report_generation',
        task_routes={
            'app.tasks.report_tasks.generate_report_task': {'queue': 'report_generation'}
        }
    )
    return celery_app
    
celery_app=create_celery_app()