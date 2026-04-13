"""apps/performance/admin.py"""

from django.contrib import admin
from .models import ReviewCycle, OKR, CheckIn, PeerFeedback, PerformanceReview


@admin.register(ReviewCycle)
class ReviewCycleAdmin(admin.ModelAdmin):
    list_display = ["name", "period_start", "period_end", "status", "department"]
    list_filter = ["status", "department"]
    search_fields = ["name"]


@admin.register(OKR)
class OKRAdmin(admin.ModelAdmin):
    list_display = ["employee", "title", "status", "progress_pct", "due_date"]
    list_filter = ["status"]
    search_fields = ["employee__email", "title"]
    raw_id_fields = ["employee"]


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ["employee", "manager", "check_in_date", "rating"]
    list_filter = ["review_cycle"]
    search_fields = ["employee__email", "manager__email"]
    raw_id_fields = ["employee", "manager"]


@admin.register(PeerFeedback)
class PeerFeedbackAdmin(admin.ModelAdmin):
    list_display = ["subject", "reviewer", "review_cycle", "is_anonymous"]
    list_filter = ["review_cycle", "is_anonymous"]
    raw_id_fields = ["subject", "reviewer"]


@admin.register(PerformanceReview)
class PerformanceReviewAdmin(admin.ModelAdmin):
    list_display = ["employee", "review_cycle", "status", "petra_suggested_rating", "final_rating", "finalised_at"]
    list_filter = ["status", "final_rating", "review_cycle"]
    search_fields = ["employee__email", "employee__last_name"]
    readonly_fields = ["draft_summary", "petra_strengths", "petra_improvements", "petra_suggested_rating"]
    raw_id_fields = ["employee", "manager"]
