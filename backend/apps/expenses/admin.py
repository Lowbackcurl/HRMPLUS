"""apps/expenses/admin.py"""

from django.contrib import admin
from .models import ExpenseCategory, ExpenseClaim, ExpenseReport


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "max_amount_per_claim", "auto_approve_below", "requires_receipt", "is_active"]
    list_filter = ["is_active", "requires_receipt"]
    search_fields = ["name", "code"]


@admin.register(ExpenseClaim)
class ExpenseClaimAdmin(admin.ModelAdmin):
    list_display = [
        "employee", "category", "amount", "currency", "date_incurred",
        "status", "felix_auto_approved", "felix_audit_status", "created_at",
    ]
    list_filter = ["status", "felix_auto_approved", "felix_audit_status", "category"]
    search_fields = ["employee__email", "employee__last_name", "description"]
    readonly_fields = [
        "felix_audit_status", "felix_result", "felix_auto_approved",
        "felix_extracted_data", "created_at", "updated_at",
    ]
    raw_id_fields = ["employee", "approved_by"]


@admin.register(ExpenseReport)
class ExpenseReportAdmin(admin.ModelAdmin):
    list_display = ["employee", "period_month", "total_amount_eur", "claim_count", "export_status", "exported_at"]
    list_filter = ["export_status"]
    search_fields = ["employee__email", "employee__last_name"]
    raw_id_fields = ["employee"]
