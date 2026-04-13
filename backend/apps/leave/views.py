"""apps/leave/views.py"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from shared.permissions import IsSelfOrHRManager, IsHRManager
from .models import LeaveRequest, LeaveBalance, LeaveType, LeavePolicy
from .serializers import (
    LeaveRequestListSerializer,
    LeaveRequestDetailSerializer,
    LeaveRequestCreateSerializer,
    LeaveBalanceSerializer,
    LeaveTypeSerializer,
)


class LeaveTypeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LeaveType.objects.all()
    serializer_class = LeaveTypeSerializer


class LeaveBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LeaveBalanceSerializer
    permission_classes = [IsSelfOrHRManager]

    def get_queryset(self):
        user = self.request.user
        year = self.request.query_params.get("year", timezone.now().year)
        qs = LeaveBalance.objects.select_related("employee", "leave_type").filter(year=year)
        if user.is_hr:
            return qs
        return qs.filter(employee=user)


class LeaveRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]

    def get_serializer_class(self):
        if self.action == "list":
            return LeaveRequestListSerializer
        if self.action == "create":
            return LeaveRequestCreateSerializer
        return LeaveRequestDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = LeaveRequest.objects.select_related("employee", "leave_type", "approved_by")
        if user.is_hr:
            return qs.all()
        if user.is_manager:
            # Managers see own + team
            from django.db.models import Q
            return qs.filter(Q(employee=user) | Q(employee__manager=user))
        return qs.filter(employee=user)

    def perform_create(self, serializer):
        req = serializer.save(employee=self.request.user, status="submitted")
        # Trigger LENA immediately
        from .tasks import on_leave_request_submitted
        on_leave_request_submitted.delay(str(req.id))

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """Manager approves — used when LENA escalated."""
        leave_req = self.get_object()

        if not request.user.is_hr and leave_req.employee.manager != request.user:
            return Response({"error": "Geen toestemming."}, status=403)

        leave_req.status = LeaveRequest.Status.APPROVED
        leave_req.approved_by = request.user
        leave_req.approved_at = timezone.now()
        leave_req.save(update_fields=["status", "approved_by", "approved_at"])

        from .tasks import on_leave_request_approved
        on_leave_request_approved.delay(str(leave_req.id))

        return Response({"status": "approved"})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        leave_req = self.get_object()
        if not request.user.is_hr and leave_req.employee.manager != request.user:
            return Response({"error": "Geen toestemming."}, status=403)

        leave_req.status = LeaveRequest.Status.REJECTED
        leave_req.rejection_reason = request.data.get("reason", "")
        leave_req.save(update_fields=["status", "rejection_reason"])
        return Response({"status": "rejected"})

    @action(detail=False, methods=["get"], url_path="team-calendar")
    def team_calendar(self, request):
        """Team leave overview for planning calendar."""
        from datetime import date, timedelta
        start = request.query_params.get("start", date.today().isoformat())
        end = request.query_params.get("end", (date.today() + timedelta(days=30)).isoformat())

        user = request.user
        if user.is_hr:
            qs = LeaveRequest.objects.filter(
                status=LeaveRequest.Status.APPROVED,
                start_date__lte=end,
                end_date__gte=start,
            )
        else:
            from django.db.models import Q
            qs = LeaveRequest.objects.filter(
                Q(employee=user) | Q(employee__manager=user),
                status=LeaveRequest.Status.APPROVED,
                start_date__lte=end,
                end_date__gte=start,
            )

        data = [
            {
                "employee_id": str(r.employee.id),
                "employee_name": r.employee.full_name,
                "leave_type": r.leave_type.name,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "color": r.leave_type.color,
            }
            for r in qs.select_related("employee", "leave_type")
        ]
        return Response(data)
