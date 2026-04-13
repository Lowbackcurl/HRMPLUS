"""apps/employees/serializers.py"""

from rest_framework import serializers
from .models import Employee, Department, EmployeeDocument


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ["id", "name", "code", "head", "employee_count"]

    def get_employee_count(self, obj):
        return obj.employees.count()


class EmployeeListSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "full_name", "email", "job_title",
            "department_name", "status", "role", "avatar_url",
            "employee_number", "contract_type",
        ]


class EmployeeDetailSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    department_id = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), source="department",
        write_only=True, required=False, allow_null=True
    )
    manager_name = serializers.CharField(source="manager.full_name", read_only=True)
    manager_id = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects.all(), source="manager",
        write_only=True, required=False, allow_null=True
    )
    full_name = serializers.CharField(read_only=True)
    display_name = serializers.CharField(read_only=True)
    is_hr = serializers.BooleanField(read_only=True)
    is_manager = serializers.BooleanField(read_only=True)

    class Meta:
        model = Employee
        exclude = ["password", "nmbrs_employee_id", "deleted_by"]
        read_only_fields = [
            "id", "supabase_uid", "created_at", "updated_at", "deleted_at",
            "employee_number",
        ]


class EmployeeDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeDocument
        fields = [
            "id", "document_type", "name", "storage_path",
            "uploaded_by", "expires_at", "created_at",
        ]
        read_only_fields = ["id", "created_at", "storage_path"]


class OrgChartNodeSerializer(serializers.ModelSerializer):
    """Lightweight serializer for the org chart endpoint."""
    full_name = serializers.CharField(read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    direct_report_count = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id", "full_name", "job_title", "role",
            "department_name", "manager_id", "avatar_url",
            "direct_report_count",
        ]

    def get_direct_report_count(self, obj):
        return obj.direct_reports.filter(deleted_at__isnull=True).count()
