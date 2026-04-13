"""
Celery configuration for HRM+.
Two queues: 'default' for normal tasks, 'agents' for AI triggers (higher priority).
"""

import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("hrm")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


# ─── Scheduled tasks (Celery Beat) ───────────────────────────────────────────
# These are also configurable via Django Admin → Periodic Tasks

from celery.schedules import crontab

app.conf.beat_schedule = {
    # PLEX weekly planning report — every Monday 07:00 CET
    "plex-weekly-planning": {
        "task": "planning.weekly_plex_run",
        "schedule": crontab(hour=7, minute=0, day_of_week=1),
    },
    # Monthly expense report generation — 1st of each month at 06:00
    "expense-monthly-report": {
        "task": "expenses.generate_monthly_reports",
        "schedule": crontab(hour=6, minute=0, day_of_month=1),
    },
    # Leave balance accrual — 1st of each month at 05:00
    "leave-monthly-accrual": {
        "task": "leave.accrue_monthly_leave",
        "schedule": crontab(hour=5, minute=0, day_of_month=1),
    },
    # Performance cycle reminder — every Monday 09:00
    "performance-cycle-check": {
        "task": "performance.check_pending_reviews",
        "schedule": crontab(hour=9, minute=0, day_of_week=1),
    },
}
