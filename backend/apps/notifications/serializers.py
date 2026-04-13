"""apps/notifications/serializers.py"""

from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id", "notification_type", "title", "body", "channel",
            "action_url", "source_agent", "is_read", "read_at",
            "email_sent", "created_at",
        ]
        read_only_fields = [
            "id", "created_at", "email_sent", "read_at", "source_agent",
        ]
