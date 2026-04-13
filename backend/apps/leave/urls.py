from rest_framework.routers import DefaultRouter
from .views import LeaveRequestViewSet, LeaveBalanceViewSet, LeaveTypeViewSet
router = DefaultRouter()
router.register("requests", LeaveRequestViewSet, basename="leave-request")
router.register("balances", LeaveBalanceViewSet, basename="leave-balance")
router.register("types", LeaveTypeViewSet, basename="leave-type")
urlpatterns = router.urls
