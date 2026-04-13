"""Tests for Employee API views."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from apps.employees.models import Employee
from .factories import EmployeeFactory, HRManagerFactory, DepartmentFactory


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def employee(db):
    return EmployeeFactory()


@pytest.fixture
def hr_manager(db):
    return HRManagerFactory()


def auth(client, user):
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
class TestEmployeeListView:
    def test_unauthenticated_returns_401(self, api_client):
        response = api_client.get("/api/v1/employees/")
        assert response.status_code == 401

    def test_employee_sees_only_self(self, api_client, employee):
        EmployeeFactory()  # another employee
        auth(api_client, employee)
        response = api_client.get("/api/v1/employees/")
        assert response.status_code == 200
        assert response.data["count"] == 1
        assert response.data["results"][0]["email"] == employee.email

    def test_hr_manager_sees_all(self, api_client, hr_manager):
        EmployeeFactory.create_batch(3)
        auth(api_client, hr_manager)
        response = api_client.get("/api/v1/employees/")
        assert response.status_code == 200
        assert response.data["count"] >= 4  # 3 + hr_manager


@pytest.mark.django_db
class TestEmployeeMeEndpoint:
    def test_me_returns_own_profile(self, api_client, employee):
        auth(api_client, employee)
        response = api_client.get("/api/v1/employees/me/")
        assert response.status_code == 200
        assert response.data["email"] == employee.email

    def test_me_unauthenticated(self, api_client):
        response = api_client.get("/api/v1/employees/me/")
        assert response.status_code == 401


@pytest.mark.django_db
class TestEmployeeDetailView:
    def test_employee_can_access_own_detail(self, api_client, employee):
        auth(api_client, employee)
        response = api_client.get(f"/api/v1/employees/{employee.pk}/")
        assert response.status_code == 200
        assert response.data["email"] == employee.email

    def test_employee_cannot_access_other_employee(self, api_client, employee):
        other = EmployeeFactory()
        auth(api_client, employee)
        response = api_client.get(f"/api/v1/employees/{other.pk}/")
        # Queryset is scoped to self — other employee is not found, not forbidden
        assert response.status_code == 404

    def test_hr_manager_can_access_any_employee(self, api_client, hr_manager, employee):
        auth(api_client, hr_manager)
        response = api_client.get(f"/api/v1/employees/{employee.pk}/")
        assert response.status_code == 200


@pytest.mark.django_db
class TestDepartmentView:
    def test_list_departments(self, api_client, employee):
        DepartmentFactory.create_batch(3)
        auth(api_client, employee)
        response = api_client.get("/api/v1/employees/departments/")
        assert response.status_code == 200
        assert response.data["count"] >= 3
