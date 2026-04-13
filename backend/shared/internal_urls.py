"""
shared/internal_urls.py
Internal endpoints called by the FastAPI agent service to write results back to Django.
All routes protected by IsAgentService permission (X-Agent-Secret header).
"""

from django.urls import path
from . import internal_views

urlpatterns = [
    path("agent-result/", internal_views.AgentResultView.as_view()),
    path("notify/", internal_views.InternalNotifyView.as_view()),
]
