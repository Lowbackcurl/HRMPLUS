"""apps/expenses/urls.py"""
from rest_framework.routers import DefaultRouter
from .views import ExpenseClaimViewSet, ExpenseCategoryViewSet, ExpenseReportViewSet

router = DefaultRouter()
router.register("claims", ExpenseClaimViewSet, basename="expense-claim")
router.register("categories", ExpenseCategoryViewSet, basename="expense-category")
router.register("reports", ExpenseReportViewSet, basename="expense-report")

urlpatterns = router.urls
