"""shared migration: AgentLog initial schema."""

import uuid
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AgentLog",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("agent_id", models.CharField(
                    choices=[
                        ("aria", "ARIA — Recruitment"),
                        ("lena", "LENA — Leave"),
                        ("petra", "PETRA — Performance"),
                        ("nova", "NOVA — Onboarding"),
                        ("hera", "HERA — Chatbot"),
                        ("plex", "PLEX — Planning"),
                        ("felix", "FELIX — Expenses"),
                    ],
                    db_index=True,
                    max_length=20,
                )),
                ("trigger", models.CharField(max_length=100)),
                ("employee_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("input_hash", models.CharField(max_length=64)),
                ("status", models.CharField(
                    choices=[
                        ("running", "Running"),
                        ("completed", "Completed"),
                        ("failed", "Failed"),
                        ("escalated", "Escalated to human"),
                    ],
                    default="running",
                    max_length=20,
                )),
                ("result_summary", models.TextField(blank=True)),
                ("tokens_used", models.IntegerField(default=0)),
                ("duration_ms", models.IntegerField(default=0)),
                ("error_message", models.TextField(blank=True)),
            ],
            options={
                "db_table": "agent_logs",
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["agent_id", "status"], name="agent_logs_agent_id_status_idx"),
                    models.Index(fields=["employee_id", "created_at"], name="agent_logs_employee_id_created_at_idx"),
                ],
            },
        ),
    ]
