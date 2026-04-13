"""apps/performance/views.py"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from shared.permissions import IsHRManager, IsSelfOrHRManager, IsManagerOfEmployee
from .models import ReviewCycle, OKR, CheckIn, PeerFeedback, PerformanceReview
from .serializers import (
    ReviewCycleSerializer, OKRSerializer, CheckInSerializer,
    PeerFeedbackSerializer, PerformanceReviewListSerializer, PerformanceReviewDetailSerializer,
)


class ReviewCycleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHRManager]
    serializer_class = ReviewCycleSerializer

    def get_queryset(self):
        return ReviewCycle.objects.select_related("department").all()

    @action(detail=True, methods=["post"])
    def open(self, request, pk=None):
        """Open a review cycle — triggers PETRA for all employees in scope."""
        cycle = self.get_object()
        cycle.status = ReviewCycle.Status.ACTIVE
        cycle.opened_at = timezone.now()
        cycle.save(update_fields=["status", "opened_at"])

        from .tasks import on_review_cycle_opened
        on_review_cycle_opened.delay(str(cycle.id))
        return Response({"status": "active"})

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        cycle = self.get_object()
        cycle.status = ReviewCycle.Status.COMPLETED
        cycle.save(update_fields=["status"])
        return Response({"status": "completed"})


class OKRViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]
    serializer_class = OKRSerializer

    def get_queryset(self):
        user = self.request.user
        qs = OKR.objects.select_related("employee", "review_cycle")
        if user.is_hr:
            return qs.all()
        if user.is_manager:
            from django.db.models import Q
            return qs.filter(Q(employee=user) | Q(employee__manager=user))
        return qs.filter(employee=user)

    def perform_create(self, serializer):
        serializer.save(employee=self.request.user)


class CheckInViewSet(viewsets.ModelViewSet):
    permission_classes = [IsManagerOfEmployee]
    serializer_class = CheckInSerializer

    def get_queryset(self):
        user = self.request.user
        qs = CheckIn.objects.select_related("employee", "manager", "review_cycle")
        if user.is_hr:
            return qs.all()
        return qs.filter(manager=user)

    def perform_create(self, serializer):
        serializer.save(manager=self.request.user)


class PeerFeedbackViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]
    serializer_class = PeerFeedbackSerializer

    def get_queryset(self):
        user = self.request.user
        qs = PeerFeedback.objects.select_related("review_cycle", "subject", "reviewer")
        if user.is_hr:
            return qs.all()
        return qs.filter(reviewer=user)

    def perform_create(self, serializer):
        serializer.save(reviewer=self.request.user)


class PerformanceReviewViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]

    def get_serializer_class(self):
        if self.action == "list":
            return PerformanceReviewListSerializer
        return PerformanceReviewDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = PerformanceReview.objects.select_related("employee", "review_cycle", "manager")
        if user.is_hr:
            return qs.all()
        if user.is_manager:
            from django.db.models import Q
            return qs.filter(Q(employee=user) | Q(manager=user))
        # Employees only see reviews that have been shared with them
        return qs.filter(employee=user, status__in=["employee_shared", "finalised"])

    @action(detail=True, methods=["post"], url_path="share-with-employee")
    def share_with_employee(self, request, pk=None):
        """Manager marks a review as ready to share with the employee."""
        review = self.get_object()
        if review.status not in ["manager_review", "draft"]:
            return Response({"error": "Review cannot be shared in current state."}, status=400)
        review.status = PerformanceReview.Status.EMPLOYEE_SHARED
        review.save(update_fields=["status"])
        return Response({"status": "shared"})

    @action(detail=True, methods=["post"])
    def finalise(self, request, pk=None):
        review = self.get_object()
        review.status = PerformanceReview.Status.FINALISED
        review.final_rating = request.data.get("final_rating", review.petra_suggested_rating)
        review.final_summary = request.data.get("final_summary", review.draft_summary)
        review.manager_notes = request.data.get("manager_notes", "")
        review.finalised_at = timezone.now()
        review.save()
        return Response({"status": "finalised"})
