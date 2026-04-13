"""apps/performance/tasks.py — Triggers PETRA for review cycle processing."""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="performance.on_review_cycle_opened")
def on_review_cycle_opened(cycle_id: str):
    """
    Fired when HR opens a review cycle.
    Triggers PETRA for each employee in scope to generate a draft review.
    """
    from apps.performance.models import ReviewCycle, PerformanceReview
    from apps.employees.models import Employee
    from shared.tasks import trigger_agent

    try:
        cycle = ReviewCycle.objects.select_related("department").get(id=cycle_id)
    except ReviewCycle.DoesNotExist:
        logger.error(f"[PERFORMANCE] cycle {cycle_id} not found")
        return

    if cycle.department:
        employees = Employee.objects.filter(
            department=cycle.department, status="active", deleted_at__isnull=True
        )
    else:
        employees = Employee.objects.filter(status="active", deleted_at__isnull=True)

    for employee in employees:
        # Create draft review shell
        review, created = PerformanceReview.objects.get_or_create(
            employee=employee,
            review_cycle=cycle,
            defaults={"manager": employee.manager, "status": "draft"},
        )
        if created:
            trigger_agent.delay(
                "petra",
                "review_cycle_opened",
                {
                    "employee_id": str(employee.id),
                    "review_cycle_id": str(cycle.id),
                    "period_start": cycle.period_start.isoformat(),
                    "period_end": cycle.period_end.isoformat(),
                }
            )

    logger.info(f"[PERFORMANCE] PETRA triggered for cycle {cycle_id} — {employees.count()} employees")


@shared_task(name="performance.on_checkin_logged")
def on_checkin_logged(checkin_id: str):
    """Trigger PETRA when a manager logs a check-in (monthly update)."""
    from apps.performance.models import CheckIn
    from shared.tasks import trigger_agent

    try:
        checkin = CheckIn.objects.select_related("employee", "review_cycle").get(id=checkin_id)
    except CheckIn.DoesNotExist:
        logger.error(f"[PERFORMANCE] check-in {checkin_id} not found")
        return

    if not checkin.review_cycle:
        return

    trigger_agent.delay(
        "petra",
        "checkin_logged",
        {
            "employee_id": str(checkin.employee.id),
            "review_cycle_id": str(checkin.review_cycle.id),
            "period_start": checkin.review_cycle.period_start.isoformat(),
            "period_end": checkin.review_cycle.period_end.isoformat(),
        }
    )


@shared_task(name="performance.check_pending_reviews")
def check_pending_reviews():
    """
    Runs every Monday at 09:00 CET via Celery beat.
    Finds reviews stuck in 'draft' or 'manager_review' for >7 days and
    sends reminder notifications to the relevant manager.
    """
    from apps.performance.models import PerformanceReview
    from apps.notifications.models import Notification
    from django.utils import timezone
    from datetime import timedelta

    cutoff = timezone.now() - timedelta(days=7)

    stale_drafts = PerformanceReview.objects.filter(
        status="draft",
        updated_at__lt=cutoff,
    ).select_related("manager", "employee", "review_cycle")

    stale_manager_reviews = PerformanceReview.objects.filter(
        status="manager_review",
        updated_at__lt=cutoff,
    ).select_related("manager", "employee", "review_cycle")

    reminder_count = 0

    for review in stale_drafts:
        if review.manager:
            Notification.objects.create(
                recipient=review.manager,
                type="performance_review_reminder",
                title=f"Herinnering: beoordeling {review.employee.full_name} staat nog open",
                body=(
                    f"De conceptbeoordeling van {review.employee.full_name} voor "
                    f"'{review.review_cycle.name}' staat al meer dan 7 dagen open. "
                    f"Neem een moment om de beoordeling af te ronden."
                ),
                related_object_id=str(review.id),
                related_object_type="PerformanceReview",
            )
            reminder_count += 1

    for review in stale_manager_reviews:
        if review.manager:
            Notification.objects.create(
                recipient=review.manager,
                type="performance_review_reminder",
                title=f"Herinnering: beoordeling {review.employee.full_name} wacht op actie",
                body=(
                    f"De beoordeling van {review.employee.full_name} voor "
                    f"'{review.review_cycle.name}' is al meer dan 7 dagen in de status "
                    f"'Manager review'. Keur deze goed of stuur terug voor revisie."
                ),
                related_object_id=str(review.id),
                related_object_type="PerformanceReview",
            )
            reminder_count += 1

    logger.info(f"[PERFORMANCE] Sent {reminder_count} review reminders")
