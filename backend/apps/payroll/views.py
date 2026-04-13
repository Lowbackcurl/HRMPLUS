"""apps/payroll/views.py — Payroll records API. HR Admin only for sensitive data."""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from shared.permissions import IsHRAdmin, IsHRManager, IsSelfOrHRManager
from .models import PayrollRecord, SalaryScale
from .serializers import PayrollRecordListSerializer, PayrollRecordDetailSerializer, SalaryScaleSerializer


class PayrollRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Payroll records are read-only via the API.
    Created/updated by Nmbrs sync task and HR admin via Django admin.
    Employees can view their own records; HR admin sees all.
    """
    permission_classes = [IsSelfOrHRManager]

    def get_serializer_class(self):
        if self.action == "list":
            return PayrollRecordListSerializer
        return PayrollRecordDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = PayrollRecord.objects.select_related("employee")
        if user.is_hr:
            return qs.all()
        # Employees only see their own, and only non-draft records
        return qs.filter(employee=user, status__in=["processed", "paid"])

    @action(detail=False, methods=["get"], url_path="my-payslips")
    def my_payslips(self, request):
        """Employee's own payslip history, most recent first."""
        records = PayrollRecord.objects.filter(
            employee=request.user, status="paid"
        ).order_by("-period_month")[:12]  # last 12 months
        serializer = PayrollRecordListSerializer(records, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsHRAdmin], url_path="sync-nmbrs")
    def sync_nmbrs(self, request, pk=None):
        """Trigger Nmbrs sync for a specific payroll record."""
        record = self.get_object()
        from .tasks import sync_nmbrs_record
        sync_nmbrs_record.delay(str(record.id))
        return Response({"status": "sync_triggered"})


class SalaryScaleViewSet(viewsets.ReadOnlyModelViewSet):
    """Salary bands — HR admin only."""
    permission_classes = [IsHRAdmin]
    serializer_class = SalaryScaleSerializer
    queryset = SalaryScale.objects.all()
