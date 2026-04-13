"""
HRM+ Root URL configuration.
All app routes are under /api/v1/{app}/
Admin panel lives at /admin/
"""

from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse


def health(request):
    return JsonResponse({"status": "ok", "service": "hrm-django"})


# Customise admin branding
admin.site.site_header = "HRM+ Administration"
admin.site.site_title = "HRM+"
admin.site.index_title = "HR Platform Admin"

urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),

    # API v1 — each app registers its own router
    path("api/v1/employees/", include("apps.employees.urls")),
    path("api/v1/leave/", include("apps.leave.urls")),
    path("api/v1/performance/", include("apps.performance.urls")),
    path("api/v1/recruitment/", include("apps.recruitment.urls")),
    path("api/v1/payroll/", include("apps.payroll.urls")),
    path("api/v1/planning/", include("apps.planning.urls")),
    path("api/v1/expenses/", include("apps.expenses.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),

    # Internal — used by FastAPI agents to write back results
    path("api/v1/internal/", include("shared.internal_urls")),
]
