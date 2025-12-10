"""
URL configuration for models app.
"""

from django.urls import path
from .views import (
    TrainedModelListView,
    TrainedModelDetailView,
    TrainModelView,
    TrainingStatusView,
    FeatureImportanceView,
    ModelComparisonListView,
    ModelComparisonDetailView,
    BacktestView,
    CrossValidationResultListView,
    SetProductionModelView,
)

app_name = 'models'

urlpatterns = [
    # Trained models
    path('', TrainedModelListView.as_view(), name='model_list'),
    path('<int:pk>/', TrainedModelDetailView.as_view(), name='model_detail'),
    path('train/', TrainModelView.as_view(), name='train_model'),
    path('train/<str:task_id>/status/', TrainingStatusView.as_view(), name='training_status'),
    path('<int:pk>/feature-importance/', FeatureImportanceView.as_view(), name='feature_importance'),
    path('<int:pk>/set-production/', SetProductionModelView.as_view(), name='set_production'),

    # Backtesting
    path('backtest/', BacktestView.as_view(), name='backtest'),
    path('cv-results/', CrossValidationResultListView.as_view(), name='cv_results'),

    # Comparisons
    path('comparisons/', ModelComparisonListView.as_view(), name='comparison_list'),
    path('comparisons/<int:pk>/', ModelComparisonDetailView.as_view(), name='comparison_detail'),
]
