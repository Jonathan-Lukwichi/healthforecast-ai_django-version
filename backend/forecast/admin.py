"""
Admin configuration for forecast app.
"""

from django.contrib import admin
from .models import Forecast, DailyActual, ForecastAccuracy, ForecastBatch


@admin.register(Forecast)
class ForecastAdmin(admin.ModelAdmin):
    list_display = [
        'forecast_date', 'horizon', 'total_arrivals_rounded',
        'model', 'created_at'
    ]
    list_filter = ['model', 'horizon', 'created_at', 'forecast_date']
    search_fields = ['model__name']
    date_hierarchy = 'forecast_date'


@admin.register(DailyActual)
class DailyActualAdmin(admin.ModelAdmin):
    list_display = ['date', 'total_arrivals', 'source', 'recorded_at']
    list_filter = ['source', 'date']
    date_hierarchy = 'date'


@admin.register(ForecastAccuracy)
class ForecastAccuracyAdmin(admin.ModelAdmin):
    list_display = [
        'forecast', 'absolute_error', 'percentage_error', 'computed_at'
    ]
    list_filter = ['computed_at']


@admin.register(ForecastBatch)
class ForecastBatchAdmin(admin.ModelAdmin):
    list_display = ['id', 'model', 'status', 'created_at']
    list_filter = ['status', 'created_at']
