"""
shared/internal_views.py
Views called by FastAPI agents to push results back to Django.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from shared.permissions import IsAgentService
import logging

logger = logging.getLogger(__name__)


class AgentResultView(APIView):
    """
    FastAPI agents POST their results here after completing a run.
    Django updates the relevant record and triggers any downstream actions.
    """
    permission_classes = [IsAgentService]

    def post(self, request):
        agent_id = request.data.get("agent_id")
        trigger = request.data.get("trigger")
        record_id = request.data.get("record_id")
        result = request.data.get("result", {})

        logger.info(f"[INTERNAL] Agent callback: {agent_id} / {trigger} / {record_id}")

        try:
            if agent_id == "felix":
                self._handle_felix(record_id, result)
            elif agent_id == "lena":
                self._handle_lena(record_id, result)
            elif agent_id == "aria":
                self._handle_aria(record_id, result)
            elif agent_id == "petra":
                self._handle_petra(record_id, result)
            elif agent_id == "plex":
                self._handle_plex(result)
        except Exception as e:
            logger.error(f"[INTERNAL] Agent callback failed: {e}")
            return Response({"error": str(e)}, status=500)

        return Response({"received": True})

    def _handle_felix(self, claim_id, result):
        from apps.expenses.models import ExpenseClaim
        from django.utils import timezone
        claim = ExpenseClaim.objects.get(id=claim_id)
        claim.felix_audit_status = result.get("audit_status")
        claim.felix_result = result
        claim.felix_auto_approved = result.get("auto_approved", False)
        claim.felix_extracted_data = result.get("extracted_data")
        if result.get("auto_approved"):
            claim.status = "approved"
            claim.approved_at = timezone.now()
        else:
            claim.status = "felix_reviewed"
        claim.save()

    def _handle_lena(self, request_id, result):
        from apps.leave.models import LeaveRequest
        from django.utils import timezone
        req = LeaveRequest.objects.get(id=request_id)
        req.lena_recommendation = result.get("recommendation")
        req.lena_result = result
        req.lena_auto_approved = result.get("auto_approved", False)
        if result.get("auto_approved"):
            req.status = LeaveRequest.Status.APPROVED
            req.approved_at = timezone.now()
            from apps.leave.tasks import on_leave_request_approved
            on_leave_request_approved.delay(str(req.id))
        else:
            req.status = LeaveRequest.Status.LENA_REVIEWED
        req.save()

    def _handle_aria(self, application_id, result):
        # TODO: implement when recruitment app is built
        logger.info(f"[INTERNAL] ARIA result for application {application_id}")

    def _handle_petra(self, review_id, result):
        # TODO: implement when performance app is built
        logger.info(f"[INTERNAL] PETRA result for review {review_id}")

    def _handle_plex(self, result):
        from apps.planning.models import ShiftAssignment, ShiftTemplate
        from apps.employees.models import Employee
        for assignment in result.get("draft_assignments", []):
            try:
                ShiftAssignment.objects.get_or_create(
                    employee_id=assignment["employee_id"],
                    shift_id=assignment["shift_id"],
                    date=assignment["date"],
                    defaults={
                        "status": "draft",
                        "plex_rationale": assignment.get("rationale", ""),
                    }
                )
            except Exception as e:
                logger.error(f"[INTERNAL] PLEX draft assignment failed: {e}")


class InternalNotifyView(APIView):
    """
    Agents call this to send notifications without direct email access.
    Django handles the actual email/in-app notification delivery.
    """
    permission_classes = [IsAgentService]

    def post(self, request):
        employee_id = request.data.get("employee_id")
        message = request.data.get("message")
        notification_type = request.data.get("notification_type", "info")

        logger.info(f"[INTERNAL] Notify {employee_id}: {notification_type}")

        # TODO: implement when notifications app is built
        # For now, log and return success
        return Response({"sent": True})
