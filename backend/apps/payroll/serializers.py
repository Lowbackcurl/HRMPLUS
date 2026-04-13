"""apps/payroll/serializers.py"""

from rest_framework import serializers
from .models import PayrollRecord, SalaryScale


class PayrollRecordListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    period_label = serializers.SerializerMethodField()

    class Meta:
        model = PayrollRecord
        fields = [
            "id", "employee_name", "period_month", "period_label",
            "net_pay", "status", "paid_at",
        ]

    def get_period_label(self, obj):
        return obj.period_month.strftime("%B %Y")


class PayrollRecordDetailSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    gross_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_deductions = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    period_label = serializers.SerializerMethodField()

    class Meta:
        model = PayrollRecord
        exclude = ["nmbrs_raw_response"]  # never expose raw Nmbrs response to API
        read_only_fields = [
            "id", "created_at", "updated_at", "nmbrs_run_id",
            "nmbrs_payslip_url", "processed_at", "paid_at",
        ]

    def get_period_label(self, obj):
        return obj.period_month.strftime("%B %Y")


class SalaryScaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalaryScale
        fields = "__all__"
