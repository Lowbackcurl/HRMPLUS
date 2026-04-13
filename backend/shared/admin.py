"""shared/admin.py — Admin registration for shared models."""

from django.contrib import admin
from .models import AgentLog


@admin.register(AgentLog)
class AgentLogAdmin(admin.ModelAdmin):
    list_display = ["agent_id", "trigger", "status", "tokens_used", "duration_ms", "created_at"]
    list_filter = ["agent_id", "status"]
    search_fields = ["trigger", "result_summary", "error_message"]
    readonly_fields = [
        "agent_id", "trigger", "employee_id", "input_hash",
        "status", "result_summary", "tokens_used", "duration_ms",
        "error_message", "created_at", "updated_at",
    ]
    ordering = ["-created_at"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
