"""
URL configuration for forecast app.
"""

from django.urls import path
from .views import (
    GenerateForecastView,
    LatestForecastsView,
    ForecastCardsView,
    ForecastHistoryView,
    ForecastAccuracyView,
    DailyActualListView,
    DailyActualDetailView,
    ComputeAccuracyView,
    ForecastBatchListView,
)

app_name = 'forecast'

urlpatterns = [
    # Forecast generation
    path('generate/', GenerateForecastView.as_view(), name='generate_forecast'),

    # Forecast retrieval
    path('latest/', LatestForecastsView.as_view(), name='latest_forecasts'),
    path('cards/', ForecastCardsView.as_view(), name='forecast_cards'),
    path('history/', ForecastHistoryView.as_view(), name='forecast_history'),
    path('batches/', ForecastBatchListView.as_view(), name='forecast_batches'),

    # Accuracy
    path('accuracy/', ForecastAccuracyView.as_view(), name='forecast_accuracy'),
    path('accuracy/compute/', ComputeAccuracyView.as_view(), name='compute_accuracy'),

    # Daily actuals
    path('actuals/', DailyActualListView.as_view(), name='actual_list'),
    path('actuals/<int:pk>/', DailyActualDetailView.as_view(), name='actual_detail'),
]
