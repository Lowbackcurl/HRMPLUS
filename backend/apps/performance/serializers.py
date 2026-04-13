"""apps/performance/serializers.py"""

from rest_framework import serializers
from .models import ReviewCycle, OKR, CheckIn, PeerFeedback, PerformanceReview


class ReviewCycleSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = ReviewCycle
        fields = [
            "id", "name", "period_start", "period_end", "status",
            "department_name", "instructions", "opened_at", "created_at",
        ]
        read_only_fields = ["id", "created_at", "opened_at"]


class OKRSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = OKR
        fields = [
            "id", "employee_name", "review_cycle", "title", "description",
            "status", "progress_pct", "due_date", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CheckInSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    manager_name = serializers.CharField(source="manager.full_name", read_only=True)

    class Meta:
        model = CheckIn
        fields = [
            "id", "employee_name", "manager_name", "review_cycle",
            "check_in_date", "notes", "rating", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PeerFeedbackSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.SerializerMethodField()

    class Meta:
        model = PeerFeedback
        fields = [
            "id", "review_cycle", "subject", "reviewer_name",
            "strengths", "improvements", "is_anonymous",
        ]

    def get_reviewer_name(self, obj):
        if obj.is_anonymous:
            return "Anoniem"
        return obj.reviewer.full_name


class PerformanceReviewListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    cycle_name = serializers.CharField(source="review_cycle.name", read_only=True)

    class Meta:
        model = PerformanceReview
        fields = [
            "id", "employee_name", "cycle_name", "status",
            "petra_suggested_rating", "final_rating", "created_at",
        ]


class PerformanceReviewDetailSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    manager_name = serializers.CharField(source="manager.full_name", read_only=True)
    cycle_name = serializers.CharField(source="review_cycle.name", read_only=True)

    class Meta:
        model = PerformanceReview
        fields = "__all__"
        read_only_fields = [
            "id", "created_at", "updated_at",
            "draft_summary", "petra_strengths", "petra_improvements", "petra_suggested_rating",
        ]
