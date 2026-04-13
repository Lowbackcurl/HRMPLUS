"""apps/planning/serializers.py"""

from rest_framework import serializers
from .models import AvailabilitySlot, ShiftTemplate, ShiftAssignment


class AvailabilitySlotSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.display_name", read_only=True)

    class Meta:
        model = AvailabilitySlot
        fields = [
            "id", "employee", "employee_name", "date", "slot_type",
            "hours", "note", "recurring_rule", "recurring_until",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "employee"]


class ShiftTemplateSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = ShiftTemplate
        fields = [
            "id", "name", "department", "department_name",
            "required_headcount", "start_time", "end_time",
            "applies_to_days", "is_active",
        ]


class ShiftAssignmentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.display_name", read_only=True)
    shift_name = serializers.CharField(source="shift.name", read_only=True)
    department_name = serializers.CharField(source="shift.department.name", read_only=True)

    class Meta:
        model = ShiftAssignment
        fields = [
            "id", "employee", "employee_name", "shift", "shift_name",
            "department_name", "date", "status", "assigned_by",
            "plex_rationale", "created_at",
        ]
        read_only_fields = ["id", "created_at", "plex_rationale"]


class TeamGridSlotSerializer(serializers.Serializer):
    """Flat structure for the planning grid endpoint."""
    employee_id = serializers.UUIDField()
    employee_name = serializers.CharField()
    department_name = serializers.CharField()
    date = serializers.DateField()
    slot_type = serializers.CharField()
    hours = serializers.DecimalField(max_digits=4, decimal_places=1)
    on_leave = serializers.BooleanField()
    leave_type = serializers.CharField(allow_null=True)
    shift = serializers.CharField(allow_null=True)
