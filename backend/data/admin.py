"""
Admin configuration for data app.
"""

from django.contrib import admin
from .models import Dataset, ProcessedDataset, DataFusionLog


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'dataset_type', 'status', 'uploaded_by',
        'uploaded_at', 'row_count', 'column_count'
    ]
    list_filter = ['dataset_type', 'status', 'uploaded_at']
    search_fields = ['name', 'description', 'original_filename']
    readonly_fields = [
        'uploaded_at', 'updated_at', 'file_size',
        'row_count', 'column_count', 'columns_json', 'column_types',
        'date_range_start', 'date_range_end', 'validation_errors'
    ]


@admin.register(ProcessedDataset)
class ProcessedDatasetAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'created_by', 'created_at', 'row_count',
        'n_lags', 'use_aggregated_categories'
    ]
    list_filter = ['use_aggregated_categories', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = [
        'created_at', 'updated_at', 'file_size',
        'row_count', 'date_range_start', 'date_range_end',
        'feature_columns', 'target_columns', 'all_columns', 'column_groups'
    ]
    filter_horizontal = ['source_datasets']


@admin.register(DataFusionLog)
class DataFusionLogAdmin(admin.ModelAdmin):
    list_display = [
        'processed_dataset', 'created_at',
        'initial_row_count', 'final_row_count', 'processing_time_seconds'
    ]
    list_filter = ['created_at']
    readonly_fields = ['created_at']
