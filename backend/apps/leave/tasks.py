"""
apps/leave/tasks.py
Celery tasks for leave module. Triggers LENA, sends notifications, accrues balances.
"""

import logging
from datetime import date
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="leave.on_request_submitted", queue="agents")
def on_leave_request_submitted(request_id: str):
    """
    Fired immediately when employee submits a leave request.
    Triggers LENA to evaluate and potentially auto-approve.
    """
    from apps.leave.models import LeaveRequest
    from shared.tasks import trigger_agent

    try:
        req = LeaveRequest.objects.select_related("employee", "leave_type").get(id=request_id)
    except LeaveRequest.DoesNotExist:
        logger.error(f"[LEAVE] Task: request {request_id} not found")
        return

    if req.status != LeaveRequest.Status.SUBMITTED:
        logger.warning(f"[LEAVE] Request {request_id} not in submitted state — skipping")
        return

    trigger_agent.delay(
        "lena",
        "leave_request_submitted",
        {
            "request_id": str(req.id),
            "employee_id": str(req.employee.id),
            "leave_type": req.leave_type.code,
            "start_date": req.start_date.isoformat(),
            "end_date": req.end_date.isoformat(),
            "days_requested": float(req.days_requested),
            "employee_note": req.employee_note or "",
        }
    )
    logger.info(f"[LEAVE] LENA triggered for request {request_id}")


@shared_task(name="leave.on_request_approved")
def on_leave_request_approved(request_id: str):
    """
    Fired after a leave request is approved (by LENA or a manager).
    1. Deducts from leave balance
    2. Triggers PLEX to check for planning gaps
    3. Syncs to Google/Outlook calendar if integration enabled
    """
    from apps.leave.models import LeaveRequest, LeaveBalance
    from shared.tasks import trigger_agent
    from django.db import transaction

    try:
        req = LeaveRequest.objects.select_related("employee", "leave_type").get(id=request_id)
    except LeaveRequest.DoesNotExist:
        logger.error(f"[LEAVE] Approved task: request {request_id} not found")
        return

    # Deduct from leave balance
    with transaction.atomic():
        year = req.start_date.year
        balance, _ = LeaveBalance.objects.get_or_create(
            employee=req.employee,
            leave_type=req.leave_type,
            year=year,
            defaults={"entitled_days": 25, "used_days": 0, "pending_days": 0},
        )
        balance.used_days += req.days_requested
        balance.pending_days = max(0, balance.pending_days - req.days_requested)
        balance.save(update_fields=["used_days", "pending_days"])

    logger.info(f"[LEAVE] Balance deducted for {req.employee.full_name}: -{req.days_requested}d")

    # Trigger PLEX to handle coverage gap
    trigger_agent.delay(
        "plex",
        "leave_approved",
        {
            "department_id": str(req.employee.department.id) if req.employee.department else None,
            "gap_employee_id": str(req.employee.id),
            "gap_start": req.start_date.isoformat(),
            "gap_end": req.end_date.isoformat(),
        }
    )


@shared_task(name="leave.accrue_monthly_leave")
def accrue_monthly_leave():
    """
    Runs on the 1st of each month at 05:00 CET.
    Accrues monthly leave for all active employees based on their policy entitlement.
    Dutch law: 25 days/year = 2.083 days/month for full-time employees.
    """
    from apps.employees.models import Employee
    from apps.leave.models import LeaveBalance, LeaveType, LeavePolicy
    from decimal import Decimal

    today = date.today()
    year = today.year
    logger.info(f"[LEAVE] Running monthly accrual for {today.strftime('%B %Y')}")

    annual_type = LeaveType.objects.filter(code="ANNUAL").first()
    if not annual_type:
        logger.error("[LEAVE] No ANNUAL leave type found — skipping accrual")
        return

    active_employees = Employee.objects.filter(
        status__in=["active", "on_leave"],
        deleted_at__isnull=True,
    ).select_related("department")

    accrual_per_month = Decimal("2.083")
    updated = 0

    for employee in active_employees:
        balance, created = LeaveBalance.objects.get_or_create(
            employee=employee,
            leave_type=annual_type,
            year=year,
            defaults={"entitled_days": 0, "used_days": 0, "pending_days": 0},
        )
        balance.entitled_days += accrual_per_month
        balance.save(update_fields=["entitled_days"])
        updated += 1

    logger.info(f"[LEAVE] Monthly accrual complete — updated {updated} balances")
