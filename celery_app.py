from celery import Celery

celery = Celery(
    "financial_worker",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

import tasks  # <-- ADD THIS LINE