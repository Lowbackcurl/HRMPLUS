"""apps/payroll/tasks.py — Nmbrs API bridge + monthly payroll sync."""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="payroll.sync_nmbrs_record")
def sync_nmbrs_record(record_id: str):
    """
    Sync a single PayrollRecord to Nmbrs.
    Called after monthly expense report is generated and approved.
    """
    from apps.payroll.models import PayrollRecord
    from django.conf import settings
    from django.utils import timezone

    try:
        record = PayrollRecord.objects.select_related("employee").get(id=record_id)
    except PayrollRecord.DoesNotExist:
        logger.error(f"[PAYROLL] record {record_id} not found")
        return

    nmbrs_id = record.employee.nmbrs_employee_id
    if not nmbrs_id:
        logger.warning(f"[PAYROLL] Employee {record.employee.email} has no Nmbrs ID — skipping sync")
        record.status = PayrollRecord.Status.ERROR
        record.error_message = "No Nmbrs employee ID configured."
        record.save(update_fields=["status", "error_message"])
        return

    try:
        result = _call_nmbrs_api(
            nmbrs_id=nmbrs_id,
            period=record.period_month.strftime("%Y-%m"),
            expense_reimbursement=float(record.expense_reimbursement),
            bonus=float(record.bonus),
        )
        record.nmbrs_run_id = result.get("run_id", "")
        record.nmbrs_payslip_url = result.get("payslip_url", "")
        record.status = PayrollRecord.Status.SUBMITTED
        record.processed_at = timezone.now()
        record.save(update_fields=["nmbrs_run_id", "nmbrs_payslip_url", "status", "processed_at"])
        logger.info(f"[PAYROLL] Nmbrs sync OK for {record.employee.email} — {record.period_month}")

    except Exception as e:
        logger.error(f"[PAYROLL] Nmbrs sync failed for {record_id}: {e}")
        record.status = PayrollRecord.Status.ERROR
        record.error_message = str(e)
        record.save(update_fields=["status", "error_message"])


@shared_task(name="payroll.monthly_payroll_sync")
def monthly_payroll_sync():
    """
    Runs 1st of each month at 07:00 CET via Celery beat.
    Creates PayrollRecord shells for all active employees and queues Nmbrs sync.
    """
    from apps.payroll.models import PayrollRecord
    from apps.employees.models import Employee
    from datetime import date
    from dateutil.relativedelta import relativedelta

    today = date.today()
    period = today.replace(day=1) - relativedelta(months=1)

    employees = Employee.objects.filter(status="active", deleted_at__isnull=True)
    created_count = 0

    for employee in employees:
        record, created = PayrollRecord.objects.get_or_create(
            employee=employee,
            period_month=period,
            defaults={
                "gross_salary": 0,
                "status": PayrollRecord.Status.DRAFT,
            }
        )
        if created:
            created_count += 1

    logger.info(f"[PAYROLL] Monthly sync: created {created_count} records for {period.strftime('%B %Y')}")


def _call_nmbrs_api(nmbrs_id: str, period: str, expense_reimbursement: float, bonus: float) -> dict:
    """
    Call the Nmbrs REST API to post the expense reimbursement component.
    Returns response dict with run_id and payslip_url.
    """
    import httpx
    from django.conf import settings

    nmbrs_key = getattr(settings, "NMBRS_API_KEY", "")
    nmbrs_domain = getattr(settings, "NMBRS_DOMAIN", "")

    if not nmbrs_key or not nmbrs_domain:
        raise RuntimeError("Nmbrs API credentials not configured.")

    with httpx.Client(timeout=30) as client:
        response = client.post(
            f"https://{nmbrs_domain}/api/v3/employees/{nmbrs_id}/salary-components",
            headers={"Authorization": f"Bearer {nmbrs_key}", "Content-Type": "application/json"},
            json={
                "period": period,
                "components": [
                    {"code": "EXPENSE_REIMB", "amount": expense_reimbursement},
                    {"code": "BONUS", "amount": bonus},
                ]
            }
        )
        response.raise_for_status()
        return response.json()
