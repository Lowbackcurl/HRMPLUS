"""
apps/performance/models.py
Review cycles, OKRs, check-ins, 360 feedback. PETRA processes these.
"""

from django.db import models
from shared.models import TimestampedModel


class ReviewCycle(TimestampedModel):
    """
    Company-wide or department-level performance review period.
    HR creates these; PETRA generates draft reviews when a cycle opens.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        REVIEW_PHASE = "review_phase", "In Review"
        COMPLETED = "completed", "Completed"

    name = models.CharField(max_length=200)   # "H1 2026 Performance Review"
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    department = models.ForeignKey(
        "employees.Department", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="review_cycles",
        help_text="Null = company-wide cycle"
    )
    instructions = models.TextField(blank=True)  # HR guidance text for this cycle
    opened_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "review_cycles"
        ordering = ["-period_start"]

    def __str__(self):
        return f"{self.name} ({self.status})"


class OKR(TimestampedModel):
    """
    Objective and Key Result. PETRA reads these to assess progress.
    Can be set at employee or department level.
    """

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="okrs"
    )
    review_cycle = models.ForeignKey(
        ReviewCycle, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="okrs"
    )
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    progress_pct = models.IntegerField(default=0)   # 0–100
    due_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "okrs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.full_name} — {self.title[:60]}"


class CheckIn(TimestampedModel):
    """
    Monthly manager check-in note. PETRA aggregates these into the review draft.
    """
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="check_ins"
    )
    manager = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="check_ins_given"
    )
    review_cycle = models.ForeignKey(
        ReviewCycle, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="check_ins"
    )
    check_in_date = models.DateField()
    notes = models.TextField()           # Manager's observations
    rating = models.IntegerField(null=True, blank=True)  # 1–5 informal rating

    class Meta:
        db_table = "check_ins"
        ordering = ["-check_in_date"]

    def __str__(self):
        return f"{self.employee.full_name} — check-in {self.check_in_date}"


class PeerFeedback(TimestampedModel):
    """360 feedback from a colleague."""
    review_cycle = models.ForeignKey(ReviewCycle, on_delete=models.CASCADE, related_name="peer_feedback")
    subject = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="received_feedback"
    )
    reviewer = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="given_feedback"
    )
    strengths = models.TextField(blank=True)
    improvements = models.TextField(blank=True)
    is_anonymous = models.BooleanField(default=True)

    class Meta:
        db_table = "peer_feedback"
        unique_together = [("review_cycle", "subject", "reviewer")]

    def __str__(self):
        return f"Feedback for {self.subject.full_name} — cycle {self.review_cycle.name}"


class PerformanceReview(TimestampedModel):
    """
    Final review document per employee per cycle.
    PETRA generates draft_summary; manager edits + finalises.
    Status: draft → manager_review → employee_shared → finalised
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft (PETRA)"
        MANAGER_REVIEW = "manager_review", "Under Manager Review"
        EMPLOYEE_SHARED = "employee_shared", "Shared with Employee"
        FINALISED = "finalised", "Finalised"

    class Rating(models.TextChoices):
        EXCEEDS = "exceeds", "Exceeds Expectations"
        MEETS = "meets", "Meets Expectations"
        BELOW = "below", "Below Expectations"
        UNSATISFACTORY = "unsatisfactory", "Unsatisfactory"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="performance_reviews"
    )
    review_cycle = models.ForeignKey(ReviewCycle, on_delete=models.CASCADE, related_name="reviews")
    manager = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="authored_reviews"
    )

    # PETRA-generated draft content
    draft_summary = models.TextField(blank=True)
    petra_strengths = models.JSONField(default=list)     # list of str, max 3
    petra_improvements = models.JSONField(default=list)  # list of str, max 3
    petra_suggested_rating = models.CharField(max_length=20, choices=Rating.choices, blank=True)

    # Manager edits
    final_summary = models.TextField(blank=True)
    final_rating = models.CharField(max_length=20, choices=Rating.choices, blank=True)
    manager_notes = models.TextField(blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    finalised_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "performance_reviews"
        unique_together = [("employee", "review_cycle")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.full_name} — {self.review_cycle.name} ({self.status})"
