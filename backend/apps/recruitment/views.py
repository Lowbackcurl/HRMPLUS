"""apps/recruitment/views.py"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from shared.permissions import IsHRManager
from .models import Job, Application
from .serializers import (
    JobListSerializer, JobDetailSerializer,
    ApplicationListSerializer, ApplicationDetailSerializer, ApplicationCreateSerializer,
)


class JobViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHRManager]
    filterset_fields = ["status", "department", "contract_type"]

    def get_serializer_class(self):
        if self.action == "list":
            return JobListSerializer
        return JobDetailSerializer

    def get_queryset(self):
        return Job.objects.select_related("department", "hiring_manager").all()

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        job = self.get_object()
        job.status = Job.Status.OPEN
        job.published_at = timezone.now()
        job.save(update_fields=["status", "published_at"])
        return Response({"status": "published"})

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        job = self.get_object()
        job.status = Job.Status.CLOSED
        job.closed_at = timezone.now()
        job.save(update_fields=["status", "closed_at"])
        return Response({"status": "closed"})

    @action(detail=True, methods=["get"])
    def applications(self, request, pk=None):
        """All applications for a job, sorted by ARIA score descending."""
        job = self.get_object()
        apps = job.applications.select_related("job").order_by("-aria_score", "-created_at")
        serializer = ApplicationListSerializer(apps, many=True)
        return Response(serializer.data)


class ApplicationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHRManager]
    filterset_fields = ["stage", "job", "source"]

    def get_serializer_class(self):
        if self.action == "list":
            return ApplicationListSerializer
        if self.action == "create":
            return ApplicationCreateSerializer
        return ApplicationDetailSerializer

    def get_queryset(self):
        return Application.objects.select_related("job", "interviewer").all()

    @action(detail=True, methods=["post"], url_path="upload-cv")
    def upload_cv(self, request, pk=None):
        """Upload candidate CV to Supabase Storage then trigger ARIA."""
        application = self.get_object()
        cv_file = request.FILES.get("cv")
        if not cv_file:
            return Response({"error": "No CV file provided."}, status=400)

        from core.supabase_client import get_supabase_uploader
        path = f"{application.job.id}/{application.id}/{cv_file.name}"
        try:
            get_supabase_uploader().upload_file(
                bucket="cv-uploads",
                path=path,
                file_data=cv_file.read(),
                content_type=cv_file.content_type,
            )
        except Exception as e:
            return Response({"error": f"Upload failed: {e}"}, status=500)

        application.cv_storage_path = path
        application.cv_uploaded_at = timezone.now()
        application.stage = Application.Stage.SCREENING
        application.save(update_fields=["cv_storage_path", "cv_uploaded_at", "stage"])

        from .tasks import on_cv_uploaded
        on_cv_uploaded.delay(str(application.id))

        return Response({"status": "processing", "message": "CV ontvangen — ARIA analyseert de kandidaat."})

    @action(detail=True, methods=["post"], url_path="advance-stage")
    def advance_stage(self, request, pk=None):
        """Move application to a new pipeline stage."""
        application = self.get_object()
        new_stage = request.data.get("stage")
        if new_stage not in Application.Stage.values:
            return Response({"error": f"Invalid stage: {new_stage}"}, status=400)

        application.stage = new_stage
        application.recruiter_notes = request.data.get("notes", application.recruiter_notes)
        if new_stage == Application.Stage.INTERVIEW:
            application.interview_date = request.data.get("interview_date")
            application.interviewer_id = request.data.get("interviewer_id")
        application.save()
        return Response(ApplicationDetailSerializer(application).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        application = self.get_object()
        application.stage = Application.Stage.REJECTED
        application.rejection_reason = request.data.get("reason", "")
        application.save(update_fields=["stage", "rejection_reason"])
        return Response({"status": "rejected"})
