"""apps/leave/serializers.py"""
from rest_framework import serializers
from .models import LeaveRequest, LeaveBalance, LeaveType

class LeaveTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveType
        fields = ["id","name","name_en","code","is_paid","color"]

class LeaveBalanceSerializer(serializers.ModelSerializer):
    leave_type = LeaveTypeSerializer(read_only=True)
    remaining_days = serializers.ReadOnlyField()
    class Meta:
        model = LeaveBalance
        fields = ["id","leave_type","year","entitled_days","used_days","pending_days","remaining_days"]

class LeaveRequestListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)
    class Meta:
        model = LeaveRequest
        fields = ["id","employee_name","leave_type_name","start_date","end_date",
                  "days_requested","status","lena_auto_approved","created_at"]

class LeaveRequestDetailSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    leave_type = LeaveTypeSerializer(read_only=True)
    class Meta:
        model = LeaveRequest
        fields = "__all__"

class LeaveRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRequest
        fields = ["leave_type","start_date","end_date","days_requested","employee_note"]
