"""
Admin configuration for models app.
"""

from django.contrib import admin
from .models import TrainedModel, ModelComparison, CrossValidationResult


@admin.register(TrainedModel)
class TrainedModelAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'model_type', 'status', 'created_by',
        'created_at', 'is_active', 'is_production'
    ]
    list_filter = ['model_type', 'status', 'is_active', 'is_production', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = [
        'created_at', 'updated_at', 'status', 'celery_task_id',
        'training_progress', 'training_log', 'error_message',
        'metrics', 'horizon_results', 'feature_importance',
        'training_samples', 'test_samples', 'training_time_seconds',
    ]


@admin.register(ModelComparison)
class ModelComparisonAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_by', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    filter_horizontal = ['trained_models']


@admin.register(CrossValidationResult)
class CrossValidationResultAdmin(admin.ModelAdmin):
    list_display = ['model', 'cv_type', 'n_folds', 'created_at']
    list_filter = ['cv_type', 'created_at']
