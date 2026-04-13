"""Tests for Employee and Department models."""

import pytest
from django.utils import timezone
from apps.employees.models import Employee, Department
from .factories import EmployeeFactory, DepartmentFactory, HRAdminFactory


@pytest.mark.django_db
class TestDepartment:
    def test_create_department(self):
        dept = DepartmentFactory(name="Engineering", code="ENG")
        assert dept.pk is not None
        assert str(dept) == "Engineering"

    def test_department_code_unique(self):
        from django.db import IntegrityError
        DepartmentFactory(code="ENG")
        with pytest.raises(IntegrityError):
            DepartmentFactory(code="ENG")


@pytest.mark.django_db
class TestEmployee:
    def test_create_employee(self):
        emp = EmployeeFactory(first_name="Jan", last_name="de Vries")
        assert emp.pk is not None
        assert emp.full_name == "Jan de Vries"
        assert emp.display_name == "Jan"

    def test_preferred_name_used_as_display_name(self):
        emp = EmployeeFactory(first_name="Johannes", preferred_name="Jan")
        assert emp.display_name == "Jan"

    def test_is_hr_true_for_hr_roles(self):
        hr = EmployeeFactory(role=Employee.Role.HR_MANAGER)
        admin = EmployeeFactory(role=Employee.Role.HR_ADMIN)
        emp = EmployeeFactory(role=Employee.Role.EMPLOYEE)
        assert hr.is_hr is True
        assert admin.is_hr is True
        assert emp.is_hr is False

    def test_is_manager_roles(self):
        for role in [Employee.Role.TEAM_LEAD, Employee.Role.HR_MANAGER, Employee.Role.HR_ADMIN, Employee.Role.DIRECTOR]:
            emp = EmployeeFactory(role=role)
            assert emp.is_manager is True
        emp = EmployeeFactory(role=Employee.Role.EMPLOYEE)
        assert emp.is_manager is False

    def test_soft_delete(self):
        deleter = HRAdminFactory()
        emp = EmployeeFactory()
        emp_id = emp.pk
        emp.delete(deleted_by=deleter)

        assert emp.is_deleted is True
        assert emp.deleted_at is not None
        assert emp.deleted_by == deleter

        # Default manager excludes deleted
        assert not Employee.objects.filter(pk=emp_id).exists()
        # all_objects includes deleted
        assert Employee.all_objects.filter(pk=emp_id).exists()

    def test_restore(self):
        emp = EmployeeFactory()
        emp.delete()
        emp.restore()
        assert emp.is_deleted is False
        assert emp.deleted_at is None
        assert Employee.objects.filter(pk=emp.pk).exists()

    def test_email_unique(self):
        from django.db import IntegrityError
        EmployeeFactory(email="unique@example.com")
        with pytest.raises(IntegrityError):
            EmployeeFactory(email="unique@example.com")

    def test_str_representation(self):
        emp = EmployeeFactory(first_name="Anna", last_name="Bakker", email="anna@example.com")
        assert "Anna Bakker" in str(emp)
        assert "anna@example.com" in str(emp)
