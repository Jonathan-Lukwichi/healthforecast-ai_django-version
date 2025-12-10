"""
Admin configuration for analytics app.
"""

from django.contrib import admin
from .models import EDAReport, TimeSeriesDecomposition, FeatureImportanceAnalysis


@admin.register(EDAReport)
class EDAReportAdmin(admin.ModelAdmin):
    list_display = ['dataset', 'created_by', 'created_at']
    list_filter = ['created_at']


@admin.register(TimeSeriesDecomposition)
class TimeSeriesDecompositionAdmin(admin.ModelAdmin):
    list_display = ['dataset', 'column', 'method', 'period', 'created_at']
    list_filter = ['method', 'created_at']


@admin.register(FeatureImportanceAnalysis)
class FeatureImportanceAnalysisAdmin(admin.ModelAdmin):
    list_display = ['processed_dataset', 'target_column', 'method', 'created_at']
    list_filter = ['method', 'created_at']
