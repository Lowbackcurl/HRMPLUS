"""
Planning & availability models (apps/planning/models.py)
PLEX agent reads and writes these.
"""

from django.db import models
from shared.models import TimestampedModel


class AvailabilitySlot(TimestampedModel):
    """
    Employee declares their availability per day.
    PLEX reads these to build the team planning grid.
    Frontend shows these in the week/month overview.
    """

    class SlotType(models.TextChoices):
        OFFICE = "office", "Office"
        REMOTE = "remote", "Remote"
        PARTIAL = "partial", "Partial day"
        UNAVAILABLE = "unavailable", "Unavailable"

    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="availability_slots")
    date = models.DateField(db_index=True)
    slot_type = models.CharField(max_length=20, choices=SlotType.choices)
    hours = models.DecimalField(max_digits=4, decimal_places=1, default=8.0)
    note = models.CharField(max_length=200, blank=True)

    # Recurring rule — iCal RRULE string, e.g. "FREQ=WEEKLY;BYDAY=MO,WE,FR"
    # Null = one-off declaration
    recurring_rule = models.CharField(max_length=200, blank=True)
    recurring_until = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "availability_slots"
        unique_together = [("employee", "date")]
        ordering = ["date", "employee"]
        indexes = [
            models.Index(fields=["date"]),
            models.Index(fields=["employee", "date"]),
        ]

    def __str__(self):
        return f"{self.employee.display_name} | {self.date} | {self.slot_type}"


class ShiftTemplate(models.Model):
    """
    Defines a recurring shift type for a department.
    PLEX uses these to calculate coverage requirements.
    """
    name = models.CharField(max_length=100)          # "Early shift", "Support rotation"
    department = models.ForeignKey("employees.Department", on_delete=models.CASCADE, related_name="shift_templates")
    required_headcount = models.IntegerField(default=1)
    start_time = models.TimeField()
    end_time = models.TimeField()
    applies_to_days = models.JSONField(default=list)  # [0,1,2,3,4] = Mon–Fri (0=Mon)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "shift_templates"

    def __str__(self):
        return f"{self.department.name} — {self.name}"


class ShiftAssignment(TimestampedModel):
    """
    PLEX creates these as 'draft'. Manager confirms or overrides.
    Status: draft → confirmed / swapped / cancelled
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft (PLEX suggestion)"
        CONFIRMED = "confirmed", "Confirmed"
        SWAPPED = "swapped", "Swapped"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="shift_assignments")
    shift = models.ForeignKey(ShiftTemplate, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    assigned_by = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="assignments_made"
    )
    plex_rationale = models.TextField(blank=True)  # PLEX's reasoning for this assignment

    class Meta:
        db_table = "shift_assignments"
        unique_together = [("employee", "shift", "date")]
        indexes = [
            models.Index(fields=["date", "status"]),
        ]

    def __str__(self):
        return f"{self.employee.display_name} | {self.shift.name} | {self.date}"
