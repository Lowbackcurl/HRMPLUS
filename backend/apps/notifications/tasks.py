"""
apps/notifications/tasks.py
Notification delivery: in-app record creation + Resend email dispatch.
Called by other apps' tasks and the internal agent callback endpoint.
"""

import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="notifications.send_notification")
def send_notification(
    employee_id: str,
    notification_type: str,
    title: str,
    body: str,
    channel: str = "both",
    action_url: str = "",
    source_agent: str = "",
    source_record_id: str = "",
):
    """
    Create an in-app Notification record and optionally send an email via Resend.
    Called by agent tasks and internal callbacks.
    """
    from apps.notifications.models import Notification
    from apps.employees.models import Employee

    try:
        employee = Employee.objects.get(id=employee_id)
    except Employee.DoesNotExist:
        logger.error(f"[NOTIFY] Employee {employee_id} not found")
        return

    notification = Notification.objects.create(
        employee=employee,
        notification_type=notification_type,
        title=title,
        body=body,
        channel=channel,
        action_url=action_url,
        source_agent=source_agent,
        source_record_id=source_record_id,
    )

    if channel in ("email", "both"):
        _send_email(employee, title, body, action_url, notification)

    logger.info(f"[NOTIFY] Sent {notification_type} notification to {employee.email}")


def _send_email(employee, title: str, body: str, action_url: str, notification) -> None:
    """Send email via Resend. Updates notification.email_sent on success."""
    import resend
    from django.conf import settings
    from django.utils import timezone

    resend.api_key = getattr(settings, "RESEND_API_KEY", "")
    if not resend.api_key or resend.api_key.startswith("test"):
        logger.info(f"[NOTIFY] Email skipped (no Resend key) for {employee.email}")
        return

    try:
        html_body = f"""
        <p>Hallo {employee.display_name},</p>
        <p>{body}</p>
        {"<p><a href='" + action_url + "'>Bekijk in HRM+</a></p>" if action_url else ""}
        <p>Met vriendelijke groet,<br>HRM+ Platform</p>
        """
        params = {
            "from": getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@hrm.local"),
            "to": [employee.email],
            "subject": title,
            "html": html_body,
        }
        response = resend.Emails.send(params)
        notification.email_sent = True
        notification.email_sent_at = timezone.now()
        notification.email_message_id = response.get("id", "")
        notification.save(update_fields=["email_sent", "email_sent_at", "email_message_id"])

    except Exception as e:
        logger.error(f"[NOTIFY] Email send failed for {employee.email}: {e}")
