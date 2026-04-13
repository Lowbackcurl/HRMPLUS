"""apps/employees/admin.py — HR admin panel for employee management."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import Employee, Department, EmployeeDocument


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "head", "employee_count"]
    search_fields = ["name", "code"]
    autocomplete_fields = ["head"]

    def employee_count(self, obj):
        return obj.employees.count()
    employee_count.short_description = "Employees"


@admin.register(Employee)
class EmployeeAdmin(UserAdmin):
    list_display = [
        "employee_number", "full_name", "email", "department",
        "role", "status", "contract_type", "start_date", "is_active",
    ]
    list_filter = ["role", "status", "contract_type", "department"]
    search_fields = ["email", "first_name", "last_name", "employee_number"]
    ordering = ["last_name", "first_name"]
    readonly_fields = ["id", "created_at", "updated_at", "deleted_at", "supabase_uid"]
    autocomplete_fields = ["manager"]

    fieldsets = (
        ("Identity", {
            "fields": ("id", "email", "supabase_uid", "first_name", "last_name", "preferred_name", "avatar_url", "phone", "locale"),
        }),
        ("Employment", {
            "fields": ("employee_number", "role", "status", "contract_type", "department", "manager", "job_title", "start_date", "end_date"),
        }),
        ("Integrations", {
            "fields": ("nmbrs_employee_id",),
            "classes": ("collapse",),
        }),
        ("System", {
            "fields": ("is_active", "is_staff", "is_superuser", "created_at", "updated_at", "deleted_at"),
            "classes": ("collapse",),
        }),
    )

    add_fieldsets = (
        ("New Employee", {
            "fields": ("email", "first_name", "last_name", "password1", "password2", "role", "department", "job_title"),
        }),
    )

    def get_queryset(self, request):
        # Show soft-deleted employees in admin (use all_objects)
        return Employee.all_objects.select_related("department", "manager")

    def full_name(self, obj):
        if obj.is_deleted:
            return format_html('<span style="color:#999">{} (deleted)</span>', obj.full_name)
        return obj.full_name
    full_name.short_description = "Name"
    full_name.admin_order_field = "last_name"


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = ["employee", "document_type", "name", "expires_at", "created_at"]
    list_filter = ["document_type"]
    search_fields = ["employee__email", "employee__last_name", "name"]
    readonly_fields = ["id", "created_at", "storage_path"]
    autocomplete_fields = ["employee", "uploaded_by"]
