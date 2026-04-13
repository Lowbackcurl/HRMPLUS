"""
apps/expenses/tasks.py
Celery tasks for the expense module.
These are the Django-side triggers that fire FELIX via the agent service.
"""

import logging
from decimal import Decimal
from datetime import date
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name="expenses.on_receipt_uploaded", queue="agents")
def on_receipt_uploaded(claim_id: str):
    """
    Fired by the expense claim view when a receipt is uploaded.
    Triggers FELIX receipt OCR + pre-audit.
    """
    from apps.expenses.models import ExpenseClaim
    from shared.tasks import trigger_agent

    try:
        claim = ExpenseClaim.objects.select_related("employee", "category").get(id=claim_id)
    except ExpenseClaim.DoesNotExist:
        logger.error(f"[EXPENSES] Receipt uploaded task: claim {claim_id} not found")
        return

    trigger_agent.delay(
        "felix",
        "receipt_uploaded",
        {
            "claim_id": str(claim.id),
            "employee_id": str(claim.employee.id),
            "receipt_storage_path": claim.receipt_storage_path,
            "amount": float(claim.amount) if claim.amount else None,
            "category_id": str(claim.category.id) if claim.category else None,
            "description": claim.description,
            "date_incurred": claim.date_incurred.isoformat() if claim.date_incurred else None,
        }
    )
    logger.info(f"[EXPENSES] FELIX triggered for receipt on claim {claim_id}")


@shared_task(name="expenses.on_claim_submitted", queue="agents")
def on_claim_submitted(claim_id: str):
    """
    Fired when employee submits a claim (without receipt, or re-submission).
    Triggers FELIX policy audit.
    """
    from apps.expenses.models import ExpenseClaim
    from shared.tasks import trigger_agent

    try:
        claim = ExpenseClaim.objects.select_related("employee", "category").get(id=claim_id)
    except ExpenseClaim.DoesNotExist:
        logger.error(f"[EXPENSES] Claim submitted task: claim {claim_id} not found")
        return

    if claim.status != "submitted":
        logger.warning(f"[EXPENSES] Claim {claim_id} is not in submitted state — skipping FELIX")
        return

    trigger_agent.delay(
        "felix",
        "claim_submitted",
        {
            "claim_id": str(claim.id),
            "employee_id": str(claim.employee.id),
            "receipt_storage_path": claim.receipt_storage_path or None,
            "amount": float(claim.amount),
            "category_id": str(claim.category.id),
            "description": claim.description,
            "date_incurred": claim.date_incurred.isoformat(),
        }
    )
    logger.info(f"[EXPENSES] FELIX audit triggered for claim {claim_id}")


@shared_task(name="expenses.generate_monthly_reports")
def generate_monthly_reports():
    """
    Runs on the 1st of each month at 06:00 CET (configured in config/celery.py).
    Aggregates all approved claims from the previous month per employee
    and creates ExpenseReport records ready for payroll export.
    """
    from apps.expenses.models import ExpenseClaim, ExpenseReport
    from apps.employees.models import Employee
    from django.db.models import Sum
    from dateutil.relativedelta import relativedelta

    # Previous month
    today = date.today()
    first_of_last_month = (today.replace(day=1) - relativedelta(months=1))
    last_of_last_month = today.replace(day=1) - relativedelta(days=1)

    logger.info(f"[EXPENSES] Generating monthly reports for {first_of_last_month.strftime('%B %Y')}")

    employees_with_claims = (
        ExpenseClaim.objects
        .filter(
            status="approved",
            date_incurred__gte=first_of_last_month,
            date_incurred__lte=last_of_last_month,
            exported_at__isnull=True,
        )
        .values_list("employee_id", flat=True)
        .distinct()
    )

    created_count = 0
    for employee_id in employees_with_claims:
        claims = ExpenseClaim.objects.filter(
            employee_id=employee_id,
            status="approved",
            date_incurred__gte=first_of_last_month,
            date_incurred__lte=last_of_last_month,
            exported_at__isnull=True,
        )

        total = claims.aggregate(total=Sum("amount_eur"))["total"] or Decimal("0")

        report, created = ExpenseReport.objects.get_or_create(
            employee_id=employee_id,
            period_month=first_of_last_month,
            defaults={
                "total_amount_eur": total,
                "claim_count": claims.count(),
                "export_payload": _build_nmbrs_payload(employee_id, claims, first_of_last_month),
            }
        )

        if created:
            report.claims.set(claims)
            created_count += 1

    logger.info(f"[EXPENSES] Created {created_count} expense reports for {first_of_last_month.strftime('%B %Y')}")


def _build_nmbrs_payload(employee_id, claims, period_month) -> dict:
    """Build the Nmbrs-compatible export payload for a set of claims."""
    from apps.employees.models import Employee
    try:
        employee = Employee.objects.get(id=employee_id)
        nmbrs_id = employee.nmbrs_employee_id
    except Employee.DoesNotExist:
        nmbrs_id = ""

    return {
        "nmbrs_employee_id": nmbrs_id,
        "period": period_month.strftime("%Y-%m"),
        "claims": [
            {
                "id": str(c.id),
                "category": c.category.code,
                "amount_eur": float(c.amount_eur or c.amount),
                "date": c.date_incurred.isoformat(),
                "description": c.description[:100],
            }
            for c in claims
        ]
    }
