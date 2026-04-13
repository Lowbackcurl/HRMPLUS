"""apps/recruitment/serializers.py"""

from rest_framework import serializers
from .models import Job, Application


class JobListSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    application_count = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            "id", "title", "department_name", "contract_type", "location",
            "status", "salary_min", "salary_max", "application_count",
            "target_hire_date", "headcount", "created_at",
        ]

    def get_application_count(self, obj):
        return obj.applications.count()


class JobDetailSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    hiring_manager_name = serializers.CharField(source="hiring_manager.full_name", read_only=True)

    class Meta:
        model = Job
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


class ApplicationListSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)

    class Meta:
        model = Application
        fields = [
            "id", "job_title", "candidate_name", "candidate_email",
            "stage", "aria_score", "source", "cv_uploaded_at", "created_at",
        ]


class ApplicationDetailSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    interviewer_name = serializers.CharField(source="interviewer.full_name", read_only=True)

    class Meta:
        model = Application
        fields = "__all__"
        read_only_fields = [
            "id", "created_at", "updated_at",
            "aria_score", "aria_result", "aria_briefing", "aria_recommended_stage",
            "cv_text",
        ]


class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = [
            "job", "candidate_name", "candidate_email",
            "candidate_phone", "source", "referral_employee",
        ]
