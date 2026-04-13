"""
Leave & absence management models.
LENA agent reads from and writes to these tables.
"""

from django.db import models
from shared.models import TimestampedModel


class LeaveType(models.Model):
    """
    Configurable leave types. HR admin manages these.
    Dutch law requires: annual (vakantiedagen), sick (ziekte), parental (ouderschapsverlof).
    """
    name = models.CharField(max_length=100)           # "Vakantie", "Ziekteverlof"
    name_en = models.CharField(max_length=100)        # "Annual Leave", "Sick Leave"
    code = models.CharField(max_length=20, unique=True)  # ANNUAL, SICK, PARENTAL
    is_paid = models.BooleanField(default=True)
    requires_approval = models.BooleanField(default=True)
    requires_doctor_note = models.BooleanField(default=False)  # after X days sick
    max_consecutive_days = models.IntegerField(null=True, blank=True)
    color = models.CharField(max_length=7, default="#E8611A")  # hex for calendar display

    class Meta:
        db_table = "leave_types"
        ordering = ["name"]

    def __str__(self):
        return self.name


class LeavePolicy(models.Model):
    """
    Per-department or company-wide leave rules.
    LENA reads these to make auto-approval decisions.
    """
    name = models.CharField(max_length=100)
    department = models.ForeignKey(
        "employees.Department", null=True, blank=True,
        on_delete=models.CASCADE,
        help_text="Null = company-wide policy"
    )
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE)
    days_per_year = models.DecimalField(max_digits=5, decimal_places=1, default=25)
    min_notice_days = models.IntegerField(default=2)  # LENA enforces this
    max_consecutive_days = models.IntegerField(null=True, blank=True)
    min_team_coverage_pct = models.IntegerField(default=60)  # LENA/PLEX check this
    blackout_periods = models.JSONField(default=list)  # [{start, end, reason}]
    auto_approve_below_days = models.IntegerField(default=2)  # LENA auto-approves

    class Meta:
        db_table = "leave_policies"

    def __str__(self):
        return f"{self.name} — {self.leave_type.name}"


class LeaveBalance(TimestampedModel):
    """
    Per-employee leave balance per year.
    Updated by: HR admin (initial), approved requests (deduct), accrual tasks (add).
    """
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="leave_balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE)
    year = models.IntegerField()
    entitled_days = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    used_days = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    pending_days = models.DecimalField(max_digits=5, decimal_places=1, default=0)

    class Meta:
        db_table = "leave_balances"
        unique_together = [("employee", "leave_type", "year")]

    @property
    def remaining_days(self):
        return self.entitled_days - self.used_days - self.pending_days

    def __str__(self):
        return f"{self.employee.full_name} | {self.leave_type.name} | {self.year} | {self.remaining_days}d left"


class LeaveRequest(TimestampedModel):
    """
    Core leave request. LENA processes these on submission.
    Status flow: draft → submitted → [lena_reviewed] → approved/rejected
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        LENA_REVIEWED = "lena_reviewed", "Reviewed by LENA"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT)
    start_date = models.DateField()
    end_date = models.DateField()
    days_requested = models.DecimalField(max_digits=4, decimal_places=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    employee_note = models.TextField(blank=True)

    # Approval tracking
    approved_by = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="approved_leave_requests"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    # LENA output — stored for audit trail
    lena_recommendation = models.CharField(max_length=20, blank=True)  # auto_approve/escalate/reject
    lena_result = models.JSONField(null=True, blank=True)   # full LENA output
    lena_auto_approved = models.BooleanField(default=False)

    class Meta:
        db_table = "leave_requests"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "status"]),
            models.Index(fields=["start_date", "end_date"]),
        ]

    @property
    def duration_label(self):
        return f"{self.days_requested} {'dag' if self.days_requested == 1 else 'dagen'}"

    def __str__(self):
        return f"{self.employee.full_name} | {self.leave_type.name} | {self.start_date}–{self.end_date}"
