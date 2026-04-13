"""apps/recruitment/admin.py"""

from django.contrib import admin
from .models import Job, Application


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ["title", "department", "status", "contract_type", "headcount", "published_at"]
    list_filter = ["status", "contract_type", "department"]
    search_fields = ["title", "description"]
    raw_id_fields = ["hiring_manager"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["candidate_name", "candidate_email", "job", "stage", "aria_score", "created_at"]
    list_filter = ["stage", "source"]
    search_fields = ["candidate_name", "candidate_email"]
    readonly_fields = ["aria_score", "aria_result", "aria_briefing", "aria_recommended_stage", "cv_text"]
    raw_id_fields = ["referral_employee", "interviewer"]
