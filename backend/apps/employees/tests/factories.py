"""factory_boy factories for employee tests."""

import factory
import factory.fuzzy
from factory.django import DjangoModelFactory
from apps.employees.models import Employee, Department


class DepartmentFactory(DjangoModelFactory):
    class Meta:
        model = Department

    name = factory.Sequence(lambda n: f"Department {n}")
    code = factory.Sequence(lambda n: f"DEPT{n:02d}")
    head = None


class EmployeeFactory(DjangoModelFactory):
    class Meta:
        model = Employee

    email = factory.Sequence(lambda n: f"employee{n}@example.com")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    employee_number = factory.Sequence(lambda n: f"EMP{n:04d}")
    job_title = factory.Faker("job")
    role = Employee.Role.EMPLOYEE
    status = Employee.Status.ACTIVE
    contract_type = Employee.ContractType.PERMANENT
    department = factory.SubFactory(DepartmentFactory)
    is_active = True
    password = factory.PostGenerationMethodCall("set_password", "testpass123")


class HRManagerFactory(EmployeeFactory):
    role = Employee.Role.HR_MANAGER
    email = factory.Sequence(lambda n: f"hr{n}@example.com")


class HRAdminFactory(EmployeeFactory):
    role = Employee.Role.HR_ADMIN
    email = factory.Sequence(lambda n: f"hradmin{n}@example.com")
    is_staff = True
