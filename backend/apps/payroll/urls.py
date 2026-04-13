"""apps/payroll/urls.py"""
from rest_framework.routers import DefaultRouter
from .views import PayrollRecordViewSet, SalaryScaleViewSet

router = DefaultRouter()
router.register("records", PayrollRecordViewSet, basename="payroll-record")
router.register("salary-scales", SalaryScaleViewSet, basename="salary-scale")

urlpatterns = router.urls
