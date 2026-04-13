"""apps/planning/admin.py"""

from django.contrib import admin
from .models import AvailabilitySlot, ShiftTemplate, ShiftAssignment


@admin.register(AvailabilitySlot)
class AvailabilitySlotAdmin(admin.ModelAdmin):
    list_display = ["employee", "date", "slot_type", "hours"]
    list_filter = ["slot_type"]
    search_fields = ["employee__email", "employee__last_name"]
    raw_id_fields = ["employee"]


@admin.register(ShiftTemplate)
class ShiftTemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "department", "required_headcount", "start_time", "end_time", "is_active"]
    list_filter = ["department", "is_active"]
    search_fields = ["name"]


@admin.register(ShiftAssignment)
class ShiftAssignmentAdmin(admin.ModelAdmin):
    list_display = ["employee", "shift", "date", "status", "assigned_by"]
    list_filter = ["status", "shift__department"]
    search_fields = ["employee__email", "employee__last_name"]
    raw_id_fields = ["employee", "assigned_by"]
