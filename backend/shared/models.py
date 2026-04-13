"""
Shared base models for HRM+.
Every app model inherits from TimestampedModel.
Records that must survive deletions inherit SoftDeleteModel.
"""

import uuid
from django.db import models
from django.utils import timezone


class TimestampedModel(models.Model):
    """Base model with auto-managed timestamps. Use for everything."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class AllObjectsManager(models.Manager):
    """Includes soft-deleted records. Use for admin and audit views."""
    def get_queryset(self):
        return super().get_queryset()


class SoftDeleteModel(TimestampedModel):
    """
    For records that must never be hard-deleted (employees, contracts, payroll).
    HR data has legal retention requirements — always soft delete.
    """
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    deleted_by = models.ForeignKey(
        "employees.Employee",
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="%(class)s_deletions"
    )

    objects = SoftDeleteManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True

    def delete(self, deleted_by=None, using=None, keep_parents=False):
        self.deleted_at = timezone.now()
        self.deleted_by = deleted_by
        self.save(update_fields=["deleted_at", "deleted_by"])

    def restore(self):
        self.deleted_at = None
        self.deleted_by = None
        self.save(update_fields=["deleted_at", "deleted_by"])

    @property
    def is_deleted(self):
        return self.deleted_at is not None


class AgentLog(TimestampedModel):
    """
    Audit log for every AI agent run. Written by FastAPI, readable from Django admin.
    Do not add FKs here — this table must survive even if related records are deleted.
    """
    AGENT_CHOICES = [
        ("aria", "ARIA — Recruitment"),
        ("lena", "LENA — Leave"),
        ("petra", "PETRA — Performance"),
        ("nova", "NOVA — Onboarding"),
        ("hera", "HERA — Chatbot"),
        ("plex", "PLEX — Planning"),
        ("felix", "FELIX — Expenses"),
    ]

    STATUS_CHOICES = [
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("escalated", "Escalated to human"),
    ]

    agent_id = models.CharField(max_length=20, choices=AGENT_CHOICES, db_index=True)
    trigger = models.CharField(max_length=100)
    employee_id = models.UUIDField(null=True, blank=True, db_index=True)
    input_hash = models.CharField(max_length=64)  # SHA-256, not raw input
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="running")
    result_summary = models.TextField(blank=True)
    tokens_used = models.IntegerField(default=0)
    duration_ms = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "agent_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["agent_id", "status"]),
            models.Index(fields=["employee_id", "created_at"]),
        ]

    def __str__(self):
        return f"{self.agent_id.upper()} | {self.trigger} | {self.status}"
