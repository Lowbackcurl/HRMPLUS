"""
Custom DRF permission classes for HRM+.
Import these in any ViewSet — never use IsAuthenticated alone for HR data.

Usage:
    class LeaveRequestViewSet(ModelViewSet):
        permission_classes = [IsHRManager | IsSelfOrHRManager]
"""

from rest_framework.permissions import BasePermission


class IsHRAdmin(BasePermission):
    """Full system access. Payroll, system settings, user management."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role == "hr_admin"
        )


class IsHRManager(BasePermission):
    """HR manager — full access to all employee data across the company."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ["hr_manager", "hr_admin"]
        )


class IsTeamLead(BasePermission):
    """Team lead — read/write access to their direct reports only."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ["team_lead", "hr_manager", "hr_admin", "director"]
        )

    def has_object_permission(self, request, view, obj):
        """Object-level: only allow access to own team members."""
        if request.user.role in ["hr_manager", "hr_admin"]:
            return True
        # obj is expected to have an .employee attribute or be an Employee itself
        employee = getattr(obj, "employee", obj)
        return (
            employee == request.user or
            employee.manager == request.user
        )


class IsSelfOrHRManager(BasePermission):
    """
    Employees can access their own data.
    HR managers can access all data.
    Use for: leave requests, expense claims, performance reviews.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.role in ["hr_manager", "hr_admin"]:
            return True
        employee = getattr(obj, "employee", obj)
        return employee == request.user


class IsManagerOfEmployee(BasePermission):
    """Direct manager of the employee in the object."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.role in ["hr_manager", "hr_admin"]:
            return True
        employee = getattr(obj, "employee", obj)
        return employee.manager == request.user


class IsAgentService(BasePermission):
    """
    Used on internal endpoints that FastAPI agents call back to.
    Verifies the X-Agent-Secret header matches the shared secret.
    """
    def has_permission(self, request, view):
        from django.conf import settings
        secret = request.headers.get("X-Agent-Secret")
        return secret == getattr(settings, "AGENT_SERVICE_SECRET", None)
