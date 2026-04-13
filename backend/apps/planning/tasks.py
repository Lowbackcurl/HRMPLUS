"""apps/planning/tasks.py — Triggers PLEX for weekly planning optimisation."""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="planning.weekly_plex_run")
def weekly_plex_run():
    """
    Runs every Monday at 07:00 CET via Celery beat.
    Triggers PLEX to generate draft shift assignments for the coming week.
    """
    from datetime import date, timedelta
    from shared.tasks import trigger_agent

    today = date.today()
    # Find next Monday (or today if already Monday)
    days_to_monday = (7 - today.weekday()) % 7 or 7
    week_start = today + timedelta(days=days_to_monday)

    trigger_agent.delay(
        "plex",
        "weekly_planning_cron",
        {
            "department_id": None,  # all departments
            "week_start": week_start.isoformat(),
            "gap_employee_id": None,
            "gap_start": None,
            "gap_end": None,
        }
    )
    logger.info(f"[PLANNING] PLEX weekly run triggered for week of {week_start}")
