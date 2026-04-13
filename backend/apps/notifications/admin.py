"""apps/notifications/admin.py"""

from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        "employee", "notification_type", "title", "channel",
        "is_read", "email_sent", "source_agent", "created_at",
    ]
    list_filter = ["notification_type", "channel", "is_read", "email_sent", "source_agent"]
    search_fields = ["employee__email", "title", "body"]
    readonly_fields = ["created_at", "updated_at", "read_at", "email_sent_at", "email_message_id"]
    raw_id_fields = ["employee"]

    def has_add_permission(self, request):
        return False  # Notifications are only created programmatically
