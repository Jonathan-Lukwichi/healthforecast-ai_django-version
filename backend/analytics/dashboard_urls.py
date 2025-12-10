"""
URL configuration for dashboard endpoints.
"""

from django.urls import path
from .dashboard_views import DashboardSummaryView, DashboardTrendsView

app_name = 'dashboard'

urlpatterns = [
    path('summary/', DashboardSummaryView.as_view(), name='summary'),
    path('trends/', DashboardTrendsView.as_view(), name='trends'),
]
