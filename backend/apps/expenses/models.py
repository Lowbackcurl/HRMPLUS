"""
Expense declaration models (apps/expenses/models.py)
FELIX agent reads and writes these.
"""

from django.db import models
from shared.models import TimestampedModel


class ExpenseCategory(models.Model):
    """
    Expense categories with policy rules. HR admin configures these.
    FELIX reads policy rules to audit claims.
    """
    name = models.CharField(max_length=100)          # "Reiskosten", "Maaltijden"
    name_en = models.CharField(max_length=100)        # "Travel", "Meals"
    code = models.CharField(max_length=20, unique=True)
    max_amount_per_claim = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    max_amount_per_month = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    requires_receipt = models.BooleanField(default=True)
    auto_approve_below = models.DecimalField(
        max_digits=8, decimal_places=2, default=75.00,
        help_text="FELIX auto-approves clean claims below this amount"
    )
    policy_notes = models.TextField(blank=True)       # fed to FELIX as grounding context
    icon = models.CharField(max_length=10, default="🧾")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "expense_categories"
        ordering = ["name"]
        verbose_name_plural = "Expense categories"

    def __str__(self):
        return self.name


class ExpenseClaim(TimestampedModel):
    """
    Core expense claim submitted by an employee.
    Status flow: draft → submitted → felix_reviewed → approved/rejected → exported
    FELIX processes on: receipt_uploaded and claim_submitted triggers.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        FELIX_REVIEWED = "felix_reviewed", "Reviewed by FELIX"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        EXPORTED = "exported", "Exported to payroll"

    class Currency(models.TextChoices):
        EUR = "EUR", "Euro"
        USD = "USD", "US Dollar"
        GBP = "GBP", "British Pound"

    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="expense_claims")
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.EUR)
    amount_eur = models.DecimalField(max_digits=10, decimal_places=2, null=True)  # converted if foreign currency
    date_incurred = models.DateField()
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    # Receipt — stored in Supabase Storage bucket 'expense-receipts'
    receipt_storage_path = models.CharField(max_length=500, blank=True)
    receipt_uploaded_at = models.DateTimeField(null=True, blank=True)

    # FELIX output — stored for full audit trail
    felix_audit_status = models.CharField(max_length=20, blank=True)  # clean/flagged/rejected
    felix_result = models.JSONField(null=True, blank=True)
    felix_auto_approved = models.BooleanField(default=False)
    felix_extracted_data = models.JSONField(null=True, blank=True)  # OCR output: {amount, vendor, date}

    # Human approval
    approved_by = models.ForeignKey(
        "employees.Employee", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="approved_expense_claims"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    manager_note = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    # Payroll export
    payroll_export_id = models.CharField(max_length=100, blank=True)  # Nmbrs reference
    exported_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "expense_claims"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "status"]),
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["date_incurred"]),
        ]

    def __str__(self):
        return f"{self.employee.full_name} | {self.category.name} | €{self.amount} | {self.status}"


class ExpenseReport(TimestampedModel):
    """
    Monthly rollup per employee, exported to Nmbrs/AFAS payroll.
    Celery beat task creates these on the 1st of each month.
    """
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="expense_reports")
    period_month = models.DateField()  # first day of month, e.g. 2026-04-01
    claims = models.ManyToManyField(ExpenseClaim, related_name="expense_reports")
    total_amount_eur = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    claim_count = models.IntegerField(default=0)

    # Payroll export payload — structured for Nmbrs API
    export_payload = models.JSONField(default=dict)
    exported_at = models.DateTimeField(null=True, blank=True)
    export_status = models.CharField(max_length=20, default="pending")  # pending/exported/failed

    class Meta:
        db_table = "expense_reports"
        unique_together = [("employee", "period_month")]
        ordering = ["-period_month"]

    def __str__(self):
        return f"{self.employee.full_name} | {self.period_month.strftime('%B %Y')} | €{self.total_amount_eur}"
