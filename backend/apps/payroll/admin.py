"""apps/payroll/admin.py — HR Admin only. Salary data is sensitive."""

from django.contrib import admin
from .models import PayrollRecord, SalaryScale


@admin.register(PayrollRecord)
class PayrollRecordAdmin(admin.ModelAdmin):
    list_display = [
        "employee", "period_month", "gross_salary", "expense_reimbursement",
        "net_pay", "status", "paid_at",
    ]
    list_filter = ["status"]
    search_fields = ["employee__email", "employee__last_name"]
    readonly_fields = [
        "nmbrs_run_id", "nmbrs_payslip_url", "nmbrs_raw_response",
        "processed_at", "paid_at", "created_at", "updated_at",
    ]
    raw_id_fields = ["employee"]

    def has_module_perms(self, request):
        """Only HR admins can see payroll data in admin."""
        return request.user.is_superuser or getattr(request.user, "role", "") == "hr_admin"


@admin.register(SalaryScale)
class SalaryScaleAdmin(admin.ModelAdmin):
    list_display = ["role", "level", "min_salary", "max_salary", "effective_from"]
    list_filter = ["role", "level"]
