"""
apps/payroll/models.py
Payroll records + Nmbrs/AFAS integration bridge.
Salary data is sensitive — never expose in list endpoints without IsHRAdmin permission.
"""

from django.db import models
from shared.models import TimestampedModel


class PayrollRecord(TimestampedModel):
    """
    Monthly payroll entry per employee.
    Created by: Nmbrs sync task (read from Nmbrs API) or manually by HR admin.
    Expense reimbursements flow in from ExpenseReport.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted to payroll"
        PROCESSED = "processed", "Processed"
        PAID = "paid", "Paid"
        ERROR = "error", "Error"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="payroll_records"
    )
    period_month = models.DateField()   # first day of month

    # Gross salary components
    gross_salary = models.DecimalField(max_digits=10, decimal_places=2)
    holiday_allowance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expense_reimbursement = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_additions = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Deductions
    tax_withholding = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    pension_contribution = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    net_pay = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    # Nmbrs integration
    nmbrs_run_id = models.CharField(max_length=100, blank=True)
    nmbrs_payslip_url = models.URLField(blank=True)
    nmbrs_raw_response = models.JSONField(null=True, blank=True)

    # Audit
    processed_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "payroll_records"
        unique_together = [("employee", "period_month")]
        ordering = ["-period_month"]

    def __str__(self):
        return f"{self.employee.full_name} | {self.period_month.strftime('%B %Y')} | €{self.net_pay}"

    @property
    def gross_total(self):
        return (
            self.gross_salary
            + self.holiday_allowance
            + self.bonus
            + self.expense_reimbursement
            + self.other_additions
        )

    @property
    def total_deductions(self):
        return self.tax_withholding + self.pension_contribution + self.other_deductions


class SalaryScale(models.Model):
    """
    Company salary bands per role/level. Used by PETRA and HR admin for benchmarking.
    Never exposed to employees — HR admin only.
    """
    role = models.CharField(max_length=50)      # maps to Employee.Role
    level = models.CharField(max_length=20)     # junior / medior / senior / lead
    min_salary = models.DecimalField(max_digits=10, decimal_places=2)
    max_salary = models.DecimalField(max_digits=10, decimal_places=2)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "salary_scales"
        ordering = ["role", "level"]

    def __str__(self):
        return f"{self.role} {self.level}: €{self.min_salary}–€{self.max_salary}"
