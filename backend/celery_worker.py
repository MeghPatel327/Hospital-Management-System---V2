import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

from backend.app import app

def make_celery(app):
    """
    Initialize Celery instance, configure broker and backend (Redis),
    set timezone and execute tasks within the Flask app context.
    """
    celery = Celery(
        app.import_name,
        backend="redis://localhost:6379/0",
        broker="redis://localhost:6379/0"
    )
    
    # Configure Celery with Flask app's configuration
    celery.conf.update(app.config)
    
    # Set proper timezone
    celery.conf.timezone = 'Asia/Kolkata'
    celery.conf.enable_utc = False
    
    from celery.schedules import crontab
    
    # Celery Beat scheduler configuration
    celery.conf.beat_schedule = {
        "send-daily-reminders": {
            "task": "backend.tasks.reminder_tasks.send_daily_reminders",
            "schedule": crontab(hour=8, minute=0),
        },
        "generate-monthly-report": {
            "task": "backend.tasks.report_tasks.generate_monthly_report",
            "schedule": crontab(day_of_month=1, hour=0, minute=0),
        },
    }

    # Ensure Celery has access to Flask app context safely to execute DB queries
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery

# Initialize celery instance to be importable across the project
celery = make_celery(app)

# Import tasks module so the worker registers all tasks
from backend import tasks
