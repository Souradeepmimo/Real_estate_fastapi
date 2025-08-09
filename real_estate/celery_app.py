
from celery import Celery

celery_app = Celery(
    "real_estate_tasks",
    broker="redis://localhost:6379/0",       
    backend="redis://localhost:6379/0"      
)


celery_app.autodiscover_tasks([
    "real_estate.task.email_utils",
    "real_estate.task.sms_utils"
])
