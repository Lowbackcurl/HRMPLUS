"""employees migration: initial schema — Department, Employee, EmployeeDocument."""

import uuid
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Department",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=100)),
                ("code", models.CharField(max_length=20, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "db_table": "departments",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Employee",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("deleted_at", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False)),
                ("email", models.EmailField(db_index=True, max_length=254, unique=True)),
                ("supabase_uid", models.UUIDField(blank=True, null=True, unique=True)),
                ("first_name", models.CharField(max_length=100)),
                ("last_name", models.CharField(max_length=100)),
                ("preferred_name", models.CharField(blank=True, max_length=100)),
                ("avatar_url", models.URLField(blank=True)),
                ("phone", models.CharField(blank=True, max_length=30)),
                ("locale", models.CharField(default="nl", max_length=10)),
                ("employee_number", models.CharField(blank=True, max_length=20, unique=True)),
                ("role", models.CharField(
                    choices=[
                        ("employee", "Employee"),
                        ("team_lead", "Team Lead"),
                        ("hr_manager", "HR Manager"),
                        ("hr_admin", "HR Admin"),
                        ("director", "Director"),
                    ],
                    default="employee",
                    max_length=20,
                )),
                ("status", models.CharField(
                    choices=[
                        ("onboarding", "Onboarding"),
                        ("active", "Active"),
                        ("on_leave", "On Leave"),
                        ("offboarding", "Offboarding"),
                        ("inactive", "Inactive"),
                    ],
                    default="onboarding",
                    max_length=20,
                )),
                ("contract_type", models.CharField(
                    choices=[
                        ("permanent", "Permanent"),
                        ("fixed_term", "Fixed Term"),
                        ("freelance", "Freelance / ZZP"),
                        ("intern", "Intern"),
                    ],
                    default="permanent",
                    max_length=20,
                )),
                ("job_title", models.CharField(max_length=150)),
                ("start_date", models.DateField(blank=True, null=True)),
                ("end_date", models.DateField(blank=True, null=True)),
                ("nmbrs_employee_id", models.CharField(blank=True, max_length=50)),
                ("is_active", models.BooleanField(default=True)),
                ("is_staff", models.BooleanField(default=False)),
                ("department", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="employees",
                    to="employees.department",
                )),
                ("manager", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="direct_reports",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("deleted_by", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="employee_deletions",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "db_table": "employees",
                "ordering": ["last_name", "first_name"],
            },
        ),
        migrations.CreateModel(
            name="EmployeeDocument",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("document_type", models.CharField(max_length=50)),
                ("name", models.CharField(max_length=200)),
                ("storage_path", models.CharField(max_length=500)),
                ("expires_at", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("employee", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="documents",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("uploaded_by", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="uploaded_documents",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "db_table": "employee_documents",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddField(
            model_name="department",
            name="head",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="headed_departments",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddIndex(
            model_name="employee",
            index=models.Index(fields=["department", "status"], name="employees_dept_status_idx"),
        ),
        migrations.AddIndex(
            model_name="employee",
            index=models.Index(fields=["manager"], name="employees_manager_idx"),
        ),
        migrations.AddIndex(
            model_name="employee",
            index=models.Index(fields=["role"], name="employees_role_idx"),
        ),
    ]
