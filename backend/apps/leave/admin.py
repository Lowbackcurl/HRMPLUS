"""apps/leave/admin.py"""

from django.contrib import admin
from .models import LeaveType, LeavePolicy, LeaveBalance, LeaveRequest


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "is_paid", "requires_approval", "color"]
    search_fields = ["name", "code"]


@admin.register(LeavePolicy)
class LeavePolicyAdmin(admin.ModelAdmin):
    list_display = ["name", "leave_type", "department", "days_per_year", "auto_approve_below_days"]
    list_filter = ["leave_type", "department"]
    search_fields = ["name"]


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ["employee", "leave_type", "year", "entitled_days", "used_days", "pending_days"]
    list_filter = ["year", "leave_type"]
    search_fields = ["employee__email", "employee__last_name"]
    raw_id_fields = ["employee"]


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = [
        "employee", "leave_type", "start_date", "end_date",
        "days_requested", "status", "lena_auto_approved", "created_at",
    ]
    list_filter = ["status", "leave_type", "lena_auto_approved"]
    search_fields = ["employee__email", "employee__last_name"]
    readonly_fields = ["lena_recommendation", "lena_result", "lena_auto_approved", "created_at", "updated_at"]
    raw_id_fields = ["employee", "approved_by"]
