"""
apps/expenses/views.py
DRF ViewSets for expense claims.
FELIX is triggered automatically via Celery tasks on key status transitions.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from shared.permissions import IsSelfOrHRManager, IsHRManager, IsAgentService
from .models import ExpenseClaim, ExpenseCategory, ExpenseReport
from .serializers import (
    ExpenseClaimListSerializer,
    ExpenseClaimDetailSerializer,
    ExpenseClaimCreateSerializer,
    ExpenseCategorySerializer,
    ExpenseReportSerializer,
)


class ExpenseCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """Active expense categories — read-only for employees."""
    queryset = ExpenseCategory.objects.filter(is_active=True)
    serializer_class = ExpenseCategorySerializer


class ExpenseClaimViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]

    def get_serializer_class(self):
        if self.action == "list":
            return ExpenseClaimListSerializer
        if self.action == "create":
            return ExpenseClaimCreateSerializer
        return ExpenseClaimDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = ExpenseClaim.objects.select_related("employee", "category", "approved_by")
        if user.is_hr:
            return qs.all()
        return qs.filter(employee=user)

    def perform_create(self, serializer):
        serializer.save(employee=self.request.user)

    @action(detail=True, methods=["post"], url_path="upload-receipt")
    def upload_receipt(self, request, pk=None):
        """
        Accepts a receipt file, uploads to Supabase Storage, then triggers FELIX OCR.
        Frontend sends multipart/form-data with 'receipt' file field.
        """
        claim = self.get_object()
        receipt_file = request.FILES.get("receipt")

        if not receipt_file:
            return Response({"error": "No receipt file provided."}, status=400)

        if claim.employee != request.user and not request.user.is_hr:
            return Response({"error": "Not your claim."}, status=403)

        # Upload to Supabase Storage
        from core.supabase_client import get_supabase_uploader
        path = f"{claim.employee.id}/{claim.id}/{receipt_file.name}"

        try:
            get_supabase_uploader().upload_file(
                bucket="expense-receipts",
                path=path,
                file_data=receipt_file.read(),
                content_type=receipt_file.content_type,
            )
        except Exception as e:
            return Response({"error": f"Upload failed: {e}"}, status=500)

        claim.receipt_storage_path = path
        claim.receipt_uploaded_at = timezone.now()
        claim.save(update_fields=["receipt_storage_path", "receipt_uploaded_at"])

        # Trigger FELIX OCR asynchronously
        from .tasks import on_receipt_uploaded
        on_receipt_uploaded.delay(str(claim.id))

        return Response({"status": "processing", "message": "Bon ontvangen — FELIX verwerkt de declaratie."})

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Employee submits a draft claim for review."""
        claim = self.get_object()

        if claim.employee != request.user:
            return Response({"error": "Not your claim."}, status=403)

        if claim.status != "draft":
            return Response({"error": f"Claim is already {claim.status}."}, status=400)

        claim.status = "submitted"
        claim.save(update_fields=["status"])

        from .tasks import on_claim_submitted
        on_claim_submitted.delay(str(claim.id))

        return Response({"status": "submitted", "message": "Declaratie ingediend — FELIX controleert de claim."})

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """Manager or HR approves a claim."""
        if not request.user.is_hr and not request.user.role in ["team_lead", "director"]:
            return Response(status=403)

        claim = self.get_object()
        if claim.status not in ["submitted", "felix_reviewed"]:
            return Response({"error": "Claim cannot be approved in its current state."}, status=400)

        claim.status = "approved"
        claim.approved_by = request.user
        claim.approved_at = timezone.now()
        claim.manager_note = request.data.get("note", "")
        claim.save(update_fields=["status", "approved_by", "approved_at", "manager_note"])

        return Response({"status": "approved"})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        """Manager or HR rejects a claim."""
        if not request.user.is_hr and not request.user.role in ["team_lead", "director"]:
            return Response(status=403)

        claim = self.get_object()
        claim.status = "rejected"
        claim.rejection_reason = request.data.get("reason", "")
        claim.save(update_fields=["status", "rejection_reason"])

        return Response({"status": "rejected"})

    @action(detail=False, methods=["get"], url_path="pending-approval", permission_classes=[IsHRManager])
    def pending_approval(self, request):
        """HR dashboard: all claims awaiting human review."""
        claims = ExpenseClaim.objects.filter(
            status__in=["submitted", "felix_reviewed"],
            felix_auto_approved=False,
        ).select_related("employee", "category").order_by("-created_at")
        serializer = ExpenseClaimListSerializer(claims, many=True)
        return Response(serializer.data)


class ExpenseReportViewSet(viewsets.ReadOnlyModelViewSet):
    """Monthly expense reports — HR and self only."""
    serializer_class = ExpenseReportSerializer
    permission_classes = [IsSelfOrHRManager]

    def get_queryset(self):
        user = self.request.user
        qs = ExpenseReport.objects.select_related("employee").prefetch_related("claims")
        if user.is_hr:
            return qs.all()
        return qs.filter(employee=user)
