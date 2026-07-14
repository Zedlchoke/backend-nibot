# app/core/celery_app.py
import os
from celery import Celery

# Redis URL (chạy qua Docker Compose ở localhost:6379)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "nibot_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.services.sync_service"] # Khai báo nơi chứa các file Task
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    # Cấu hình cực kỳ quan trọng: Giết worker và khởi động lại sau 50 task để tránh tràn RAM do Chromium
    worker_max_tasks_per_child=50 
)