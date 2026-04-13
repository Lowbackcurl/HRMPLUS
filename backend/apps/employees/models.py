"""
Employee model — the central model of HRM+.
Every other app has a FK to Employee.
Employee IS the Django auth user (AbstractBaseUser).
"""

import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from shared.models import SoftDeleteModel


class EmployeeManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", Employee.Role.HR_ADMIN)
        return self.create_user(email, password, **extra_fields)

    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class Department(models.Model):
    """Organisational department. Employees belong to one department."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)  # e.g. "ENG", "HR", "SALES"
    head = models.ForeignKey(
        "Employee", null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="headed_departments"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "departments"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Employee(AbstractBaseUser, PermissionsMixin, SoftDeleteModel):
    """
    Central employee model. Also serves as Django auth user.
    Supabase Auth handles the actual authentication flow —
    this model mirrors the Supabase auth.users table via supabase_uid.
    """

    class Role(models.TextChoices):
        EMPLOYEE = "employee", "Employee"
        TEAM_LEAD = "team_lead", "Team Lead"
        HR_MANAGER = "hr_manager", "HR Manager"
        HR_ADMIN = "hr_admin", "HR Admin"
        DIRECTOR = "director", "Director"

    class Status(models.TextChoices):
        ONBOARDING = "onboarding", "Onboarding"
        ACTIVE = "active", "Active"
        ON_LEAVE = "on_leave", "On Leave"
        OFFBOARDING = "offboarding", "Offboarding"
        INACTIVE = "inactive", "Inactive"

    class ContractType(models.TextChoices):
        PERMANENT = "permanent", "Permanent"
        FIXED_TERM = "fixed_term", "Fixed Term"
        FREELANCE = "freelance", "Freelance / ZZP"
        INTERN = "intern", "Intern"

    # Identity
    email = models.EmailField(unique=True, db_index=True)
    supabase_uid = models.UUIDField(unique=True, null=True, blank=True)  # links to Supabase Auth
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    preferred_name = models.CharField(max_length=100, blank=True)
    avatar_url = models.URLField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    locale = models.CharField(max_length=10, default="nl")  # nl / en

    # Employment
    employee_number = models.CharField(max_length=20, unique=True, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYEE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ONBOARDING)
    contract_type = models.CharField(max_length=20, choices=ContractType.choices, default=ContractType.PERMANENT)
    department = models.ForeignKey(
        Department, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="employees"
    )
    manager = models.ForeignKey(
        "self", null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="direct_reports"
    )
    job_title = models.CharField(max_length=150)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)  # for fixed-term contracts

    # Payroll (non-sensitive — full salary data lives in apps.payroll)
    nmbrs_employee_id = models.CharField(max_length=50, blank=True)  # Nmbrs integration ID

    # Django auth fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = EmployeeManager()

    class Meta:
        db_table = "employees"
        ordering = ["last_name", "first_name"]
        indexes = [
            models.Index(fields=["department", "status"]),
            models.Index(fields=["manager"]),
            models.Index(fields=["role"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def display_name(self):
        return self.preferred_name or self.first_name

    @property
    def is_hr(self):
        return self.role in [self.Role.HR_MANAGER, self.Role.HR_ADMIN]

    @property
    def is_manager(self):
        return self.role in [self.Role.TEAM_LEAD, self.Role.HR_MANAGER, self.Role.HR_ADMIN, self.Role.DIRECTOR]


class EmployeeDocument(models.Model):
    """
    Stores metadata for employee documents.
    Actual files live in Supabase Storage bucket 'employee-documents'.
    Never store file content in the DB.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=50)  # contract / id / certificate / other
    name = models.CharField(max_length=200)
    storage_path = models.CharField(max_length=500)  # Supabase Storage path
    uploaded_by = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True,
        related_name="uploaded_documents"
    )
    expires_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "employee_documents"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.full_name} — {self.name}"
