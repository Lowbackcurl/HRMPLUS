"""apps/notifications/views.py"""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from shared.permissions import IsSelfOrHRManager
from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Employees see only their own notifications.
    Supports mark-as-read and mark-all-read actions.
    Frontend also subscribes via Supabase Realtime for live updates.
    """
    serializer_class = NotificationSerializer
    permission_classes = [IsSelfOrHRManager]

    def get_queryset(self):
        user = self.request.user
        qs = Notification.objects.filter(employee=user).order_by("-created_at")
        # Allow filtering unread only
        if self.request.query_params.get("unread") == "true":
            qs = qs.filter(is_read=False)
        return qs

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=["is_read", "read_at"])
        return Response({"status": "read"})

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        updated = Notification.objects.filter(
            employee=request.user, is_read=False
        ).update(is_read=True, read_at=timezone.now())
        return Response({"marked_read": updated})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        count = Notification.objects.filter(employee=request.user, is_read=False).count()
        return Response({"unread_count": count})
