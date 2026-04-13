"""apps/planning/views.py"""

from datetime import date, timedelta
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from shared.permissions import IsSelfOrHRManager, IsHRManager, IsTeamLead
from .models import AvailabilitySlot, ShiftTemplate, ShiftAssignment
from .serializers import (
    AvailabilitySlotSerializer, ShiftTemplateSerializer,
    ShiftAssignmentSerializer,
)


class AvailabilitySlotViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]
    serializer_class = AvailabilitySlotSerializer
    filterset_fields = ["slot_type"]

    def get_queryset(self):
        user = self.request.user
        qs = AvailabilitySlot.objects.select_related("employee")
        start = self.request.query_params.get("start")
        end = self.request.query_params.get("end")
        if start:
            qs = qs.filter(date__gte=start)
        if end:
            qs = qs.filter(date__lte=end)
        if user.is_hr:
            return qs.all()
        if user.is_manager:
            from django.db.models import Q
            return qs.filter(Q(employee=user) | Q(employee__manager=user))
        return qs.filter(employee=user)

    def perform_create(self, serializer):
        serializer.save(employee=self.request.user)


class ShiftTemplateViewSet(viewsets.ModelViewSet):
    permission_classes = [IsHRManager]
    serializer_class = ShiftTemplateSerializer
    filterset_fields = ["department", "is_active"]

    def get_queryset(self):
        return ShiftTemplate.objects.select_related("department").all()


class ShiftAssignmentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsTeamLead]
    serializer_class = ShiftAssignmentSerializer
    filterset_fields = ["employee", "shift", "status"]

    def get_queryset(self):
        user = self.request.user
        qs = ShiftAssignment.objects.select_related("employee", "shift__department", "assigned_by")
        start = self.request.query_params.get("start")
        end = self.request.query_params.get("end")
        if start:
            qs = qs.filter(date__gte=start)
        if end:
            qs = qs.filter(date__lte=end)
        if user.is_hr:
            return qs.all()
        return qs.filter(employee__manager=user)

    def perform_create(self, serializer):
        serializer.save(assigned_by=self.request.user)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        assignment = self.get_object()
        assignment.status = ShiftAssignment.Status.CONFIRMED
        assignment.save(update_fields=["status"])
        return Response({"status": "confirmed"})


class TeamGridViewSet(viewsets.ViewSet):
    """
    Planning grid: merged availability + approved leave for a date range.
    PLEX reads this to generate draft shift assignments.
    """
    permission_classes = [IsTeamLead]

    def list(self, request):
        start_str = request.query_params.get("start", date.today().isoformat())
        end_str = request.query_params.get("end", (date.today() + timedelta(days=6)).isoformat())
        department_id = request.query_params.get("department")

        from apps.employees.models import Employee
        from apps.leave.models import LeaveRequest

        employees = Employee.objects.select_related("department").filter(
            status__in=["active", "on_leave"], deleted_at__isnull=True
        )
        if department_id:
            employees = employees.filter(department_id=department_id)
        elif not request.user.is_hr:
            employees = employees.filter(manager=request.user)

        slots = (
            AvailabilitySlot.objects
            .filter(employee__in=employees, date__gte=start_str, date__lte=end_str)
            .select_related("employee")
        )
        slot_map = {(s.employee_id, s.date): s for s in slots}

        approved_leave = (
            LeaveRequest.objects
            .filter(
                employee__in=employees,
                status="approved",
                start_date__lte=end_str,
                end_date__gte=start_str,
            )
            .select_related("employee", "leave_type")
        )
        leave_map = {}
        for lr in approved_leave:
            cur = lr.start_date
            while cur <= lr.end_date:
                leave_map[(lr.employee_id, cur)] = lr.leave_type.name
                cur += timedelta(days=1)

        grid = []
        start_date = date.fromisoformat(start_str)
        end_date = date.fromisoformat(end_str)

        for employee in employees:
            cur = start_date
            while cur <= end_date:
                slot = slot_map.get((employee.id, cur))
                on_leave = (employee.id, cur) in leave_map
                grid.append({
                    "employee_id": str(employee.id),
                    "employee_name": employee.display_name,
                    "department_name": employee.department.name if employee.department else "",
                    "date": cur.isoformat(),
                    "slot_type": slot.slot_type if slot else ("unavailable" if on_leave else "office"),
                    "hours": float(slot.hours) if slot else (0 if on_leave else 8),
                    "on_leave": on_leave,
                    "leave_type": leave_map.get((employee.id, cur)),
                    "shift": None,
                })
                cur += timedelta(days=1)

        return Response(grid)
