"""
URL configuration for analytics app.
"""

from django.urls import path
from .views import (
    EDAView,
    TimeSeriesDecompositionView,
    CorrelationAnalysisView,
    FeatureImportanceAnalysisView,
)

app_name = 'analytics'

urlpatterns = [
    path('eda/<int:dataset_id>/', EDAView.as_view(), name='eda'),
    path('decomposition/', TimeSeriesDecompositionView.as_view(), name='decomposition'),
    path('correlations/', CorrelationAnalysisView.as_view(), name='correlations'),
    path('feature-importance/', FeatureImportanceAnalysisView.as_view(), name='feature_importance'),
]
