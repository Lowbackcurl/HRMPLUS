"""apps/employees/views.py"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from shared.permissions import IsHRManager, IsHRAdmin, IsSelfOrHRManager, IsTeamLead
from .models import Employee, Department, EmployeeDocument
from .serializers import (
    EmployeeListSerializer, EmployeeDetailSerializer,
    DepartmentSerializer, EmployeeDocumentSerializer, OrgChartNodeSerializer,
)


class DepartmentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Department.objects.select_related("head").all()
    serializer_class = DepartmentSerializer
    filter_backends = [SearchFilter]
    search_fields = ["name", "code"]


class EmployeeViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSelfOrHRManager]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["role", "status", "contract_type", "department"]
    search_fields = ["email", "first_name", "last_name", "employee_number", "job_title"]
    ordering_fields = ["last_name", "start_date", "created_at"]
    ordering = ["last_name", "first_name"]

    def get_serializer_class(self):
        if self.action == "list":
            return EmployeeListSerializer
        if self.action == "org_chart":
            return OrgChartNodeSerializer
        return EmployeeDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Employee.objects.select_related("department", "manager")
        if user.is_hr:
            return qs.all()
        if user.is_manager:
            # Team leads see themselves + their direct reports
            return qs.filter(id=user.id) | qs.filter(manager=user)
        return qs.filter(id=user.id)

    def perform_destroy(self, instance):
        """Soft-delete only — never hard delete employees."""
        instance.delete(deleted_by=self.request.user)

    @action(detail=False, methods=["get"])
    def me(self, request):
        """Return the authenticated employee's own profile."""
        serializer = EmployeeDetailSerializer(request.user)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], permission_classes=[IsTeamLead])
    def team(self, request):
        """Return the authenticated manager's direct reports."""
        qs = Employee.objects.select_related("department").filter(
            manager=request.user
        )
        serializer = EmployeeListSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], permission_classes=[IsHRManager])
    def org_chart(self, request):
        """
        Full org chart — returns all active employees with manager_id links.
        Frontend renders this as a tree. Filtered to active employees only.
        """
        qs = Employee.objects.select_related("department").filter(
            status__in=[Employee.Status.ACTIVE, Employee.Status.ON_LEAVE]
        )
        serializer = OrgChartNodeSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"], permission_classes=[IsSelfOrHRManager])
    def documents(self, request, pk=None):
        """List documents for a specific employee."""
        employee = self.get_object()
        docs = EmployeeDocument.objects.filter(employee=employee)
        serializer = EmployeeDocumentSerializer(docs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsHRManager])
    def activate(self, request, pk=None):
        """Set employee status to active."""
        employee = self.get_object()
        employee.status = Employee.Status.ACTIVE
        employee.save(update_fields=["status", "updated_at"])
        return Response({"status": "activated"})

    @action(detail=True, methods=["post"], permission_classes=[IsHRAdmin])
    def offboard(self, request, pk=None):
        """Begin offboarding — sets status to offboarding."""
        employee = self.get_object()
        employee.status = Employee.Status.OFFBOARDING
        employee.save(update_fields=["status", "updated_at"])
        return Response({"status": "offboarding"})
