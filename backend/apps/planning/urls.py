"""apps/planning/urls.py"""
from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import AvailabilitySlotViewSet, ShiftTemplateViewSet, ShiftAssignmentViewSet, TeamGridViewSet

router = DefaultRouter()
router.register("slots", AvailabilitySlotViewSet, basename="availability-slot")
router.register("templates", ShiftTemplateViewSet, basename="shift-template")
router.register("assignments", ShiftAssignmentViewSet, basename="shift-assignment")

team_grid = TeamGridViewSet.as_view({"get": "list"})

urlpatterns = router.urls + [
    path("team-grid/", team_grid, name="team-grid"),
]
