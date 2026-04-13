"""apps/expenses/serializers.py"""

from rest_framework import serializers
from .models import ExpenseClaim, ExpenseCategory, ExpenseReport


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ["id", "name", "name_en", "code", "max_amount_per_claim",
                  "requires_receipt", "auto_approve_below", "icon"]


class ExpenseClaimListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_icon = serializers.CharField(source="category.icon", read_only=True)

    class Meta:
        model = ExpenseClaim
        fields = [
            "id", "employee_name", "category_name", "category_icon",
            "amount", "currency", "date_incurred", "status",
            "felix_auto_approved", "felix_audit_status", "created_at",
        ]


class ExpenseClaimDetailSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    category = ExpenseCategorySerializer(read_only=True)
    approved_by_name = serializers.CharField(source="approved_by.full_name", read_only=True)

    class Meta:
        model = ExpenseClaim
        fields = [
            "id", "employee_name", "category", "amount", "currency",
            "amount_eur", "date_incurred", "description", "status",
            "receipt_storage_path", "receipt_uploaded_at",
            "felix_audit_status", "felix_result", "felix_auto_approved",
            "felix_extracted_data", "approved_by_name", "approved_at",
            "manager_note", "rejection_reason", "created_at", "updated_at",
        ]
        read_only_fields = [
            "felix_audit_status", "felix_result", "felix_auto_approved",
            "felix_extracted_data", "approved_by_name", "approved_at",
            "amount_eur", "status",
        ]


class ExpenseClaimCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseClaim
        fields = ["category", "amount", "currency", "date_incurred", "description"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Bedrag moet groter zijn dan 0.")
        if value > 10000:
            raise serializers.ValidationError("Bedrag overschrijdt het maximum van €10.000.")
        return value


class ExpenseReportSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    period_label = serializers.SerializerMethodField()

    class Meta:
        model = ExpenseReport
        fields = [
            "id", "employee_name", "period_month", "period_label",
            "total_amount_eur", "claim_count", "export_status", "exported_at",
        ]

    def get_period_label(self, obj):
        return obj.period_month.strftime("%B %Y")
