"""
URL configuration for data app.
"""

from django.urls import path
from .views import (
    DatasetListView,
    DatasetUploadView,
    DatasetDetailView,
    DatasetPreviewView,
    DatasetSchemaView,
    ProcessedDatasetListView,
    ProcessedDatasetDetailView,
    ProcessedDatasetDownloadView,
    FeatureEngineeringView,
    ColumnGroupsView,
)
from .supabase_views import (
    SupabaseConnectionListView,
    SupabaseConnectionDetailView,
    SupabaseTestConnectionView,
    SupabaseTablesView,
    SupabaseTableSchemaView,
    SupabasePreviewDataView,
    SupabaseImportDataView,
)

app_name = 'data'

urlpatterns = [
    # Raw datasets
    path('datasets/', DatasetListView.as_view(), name='dataset_list'),
    path('datasets/upload/', DatasetUploadView.as_view(), name='dataset_upload'),
    path('datasets/<int:pk>/', DatasetDetailView.as_view(), name='dataset_detail'),
    path('datasets/<int:pk>/preview/', DatasetPreviewView.as_view(), name='dataset_preview'),
    path('datasets/<int:pk>/schema/', DatasetSchemaView.as_view(), name='dataset_schema'),

    # Processed datasets
    path('processed/', ProcessedDatasetListView.as_view(), name='processed_list'),
    path('processed/<int:pk>/', ProcessedDatasetDetailView.as_view(), name='processed_detail'),
    path('processed/<int:pk>/download/', ProcessedDatasetDownloadView.as_view(), name='processed_download'),

    # Feature engineering
    path('features/engineer/', FeatureEngineeringView.as_view(), name='feature_engineer'),
    path('features/column-groups/<int:pk>/', ColumnGroupsView.as_view(), name='column_groups'),

    # Supabase integration
    path('supabase/connections/', SupabaseConnectionListView.as_view(), name='supabase_connections'),
    path('supabase/connections/<int:pk>/', SupabaseConnectionDetailView.as_view(), name='supabase_connection_detail'),
    path('supabase/connections/<int:pk>/test/', SupabaseTestConnectionView.as_view(), name='supabase_test'),
    path('supabase/connections/<int:pk>/tables/', SupabaseTablesView.as_view(), name='supabase_tables'),
    path('supabase/connections/<int:pk>/tables/<str:table_name>/schema/', SupabaseTableSchemaView.as_view(), name='supabase_table_schema'),
    path('supabase/connections/<int:pk>/preview/', SupabasePreviewDataView.as_view(), name='supabase_preview'),
    path('supabase/connections/<int:pk>/import/', SupabaseImportDataView.as_view(), name='supabase_import'),
]
