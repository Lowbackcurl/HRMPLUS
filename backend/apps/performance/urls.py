"""apps/performance/urls.py"""
from rest_framework.routers import DefaultRouter
from .views import ReviewCycleViewSet, OKRViewSet, CheckInViewSet, PeerFeedbackViewSet, PerformanceReviewViewSet

router = DefaultRouter()
router.register("cycles", ReviewCycleViewSet, basename="review-cycle")
router.register("okrs", OKRViewSet, basename="okr")
router.register("check-ins", CheckInViewSet, basename="check-in")
router.register("peer-feedback", PeerFeedbackViewSet, basename="peer-feedback")
router.register("reviews", PerformanceReviewViewSet, basename="performance-review")

urlpatterns = router.urls
