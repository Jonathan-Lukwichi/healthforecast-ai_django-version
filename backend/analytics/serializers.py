"""
Serializers for analytics.
"""

from rest_framework import serializers
from .models import EDAReport, TimeSeriesDecomposition, FeatureImportanceAnalysis


class EDAReportSerializer(serializers.ModelSerializer):
    """Serializer for EDA reports."""

    dataset_name = serializers.CharField(source='dataset.name', read_only=True)

    class Meta:
        model = EDAReport
        fields = [
            'id', 'dataset', 'dataset_name', 'created_at',
            'summary_statistics', 'missing_values', 'data_types',
            'time_series_stats', 'decomposition',
            'correlations', 'distributions', 'outliers',
        ]
        read_only_fields = ['id', 'created_at']


class TimeSeriesDecompositionSerializer(serializers.ModelSerializer):
    """Serializer for time series decomposition."""

    dataset_name = serializers.CharField(source='dataset.name', read_only=True)

    class Meta:
        model = TimeSeriesDecomposition
        fields = [
            'id', 'dataset', 'dataset_name', 'created_at',
            'column', 'method', 'period',
            'trend', 'seasonal', 'residual', 'dates',
            'seasonal_strength', 'trend_strength',
        ]
        read_only_fields = ['id', 'created_at']


class FeatureImportanceAnalysisSerializer(serializers.ModelSerializer):
    """Serializer for feature importance analysis."""

    dataset_name = serializers.CharField(source='processed_dataset.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = FeatureImportanceAnalysis
        fields = [
            'id', 'processed_dataset', 'dataset_name',
            'created_at', 'created_by', 'created_by_name',
            'target_column', 'method',
            'importance_scores', 'selected_features', 'analysis_metadata',
        ]
        read_only_fields = ['id', 'created_at']
