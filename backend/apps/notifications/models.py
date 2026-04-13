"""
apps/notifications/models.py
In-app + email notification store. All agents write through shared.tasks.trigger_agent
→ Django internal endpoint → NotificationService.
"""

from django.db import models
from shared.models import TimestampedModel


class Notification(TimestampedModel):
    """
    In-app notification for an employee.
    Frontend reads these via Supabase Realtime subscription.
    Email delivery is handled separately by Resend.
    """

    class Type(models.TextChoices):
        LEAVE_APPROVED = "leave_approved", "Leave approved"
        LEAVE_REJECTED = "leave_rejected", "Leave rejected"
        LEAVE_PENDING = "leave_pending", "Leave pending manager review"
        EXPENSE_APPROVED = "expense_approved", "Expense approved"
        EXPENSE_REJECTED = "expense_rejected", "Expense rejected"
        EXPENSE_FLAGGED = "expense_flagged", "Expense flagged by FELIX"
        REVIEW_READY = "review_ready", "Performance review ready"
        ONBOARDING = "onboarding", "Onboarding message"
        PLANNING = "planning", "Planning update"
        SYSTEM = "system", "System notification"
        HR_MESSAGE = "hr_message", "Message from HR"

    class Channel(models.TextChoices):
        IN_APP = "in_app", "In-app"
        EMAIL = "email", "Email"
        BOTH = "both", "In-app + Email"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="notifications"
    )
    notification_type = models.CharField(max_length=30, choices=Type.choices)
    title = models.CharField(max_length=200)
    body = models.TextField()
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.BOTH)

    # Deep link — frontend uses this to navigate to the relevant record
    action_url = models.CharField(max_length=300, blank=True)

    # Source — which agent or system action triggered this
    source_agent = models.CharField(max_length=20, blank=True)
    source_record_id = models.CharField(max_length=36, blank=True)  # UUID of triggering record

    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    # Email delivery tracking
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    email_message_id = models.CharField(max_length=200, blank=True)  # Resend message ID

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "is_read"]),
            models.Index(fields=["employee", "created_at"]),
        ]

    def __str__(self):
        return f"{self.employee.display_name} — {self.notification_type} ({'read' if self.is_read else 'unread'})"
