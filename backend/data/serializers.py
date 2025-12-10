"""
Serializers for data management.
"""

import os
from rest_framework import serializers
from .models import Dataset, ProcessedDataset, DataFusionLog


class DatasetListSerializer(serializers.ModelSerializer):
    """Serializer for listing datasets."""

    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True)
    file_extension = serializers.ReadOnlyField()
    date_range_days = serializers.ReadOnlyField()

    class Meta:
        model = Dataset
        fields = [
            'id', 'name', 'description', 'dataset_type', 'status',
            'uploaded_by', 'uploaded_by_name', 'uploaded_at',
            'original_filename', 'file_extension', 'file_size',
            'row_count', 'column_count',
            'date_range_start', 'date_range_end', 'date_range_days',
            'columns_json',
        ]
        read_only_fields = [
            'id', 'uploaded_by', 'uploaded_at', 'file_size',
            'row_count', 'column_count', 'status',
            'date_range_start', 'date_range_end', 'columns_json',
        ]


class DatasetDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a single dataset."""

    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True)
    file_extension = serializers.ReadOnlyField()
    date_range_days = serializers.ReadOnlyField()

    class Meta:
        model = Dataset
        fields = [
            'id', 'name', 'description', 'dataset_type', 'status',
            'uploaded_by', 'uploaded_by_name', 'uploaded_at', 'updated_at',
            'file', 'original_filename', 'file_extension', 'file_size',
            'row_count', 'column_count',
            'date_range_start', 'date_range_end', 'date_range_days',
            'columns_json', 'column_types', 'date_column',
            'validation_errors',
        ]
        read_only_fields = [
            'id', 'uploaded_by', 'uploaded_at', 'updated_at',
            'file_size', 'row_count', 'column_count', 'status',
            'date_range_start', 'date_range_end',
            'columns_json', 'column_types', 'date_column',
            'validation_errors',
        ]


class DatasetUploadSerializer(serializers.ModelSerializer):
    """Serializer for uploading a new dataset."""

    file = serializers.FileField(required=True)

    class Meta:
        model = Dataset
        fields = ['name', 'description', 'dataset_type', 'file']

    def validate_file(self, value):
        """Validate file extension and size."""
        ext = os.path.splitext(value.name)[1].lower()
        allowed_extensions = ['.csv', '.xlsx', '.parquet']
        if ext not in allowed_extensions:
            raise serializers.ValidationError(
                f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )

        # Check file size (max 50MB)
        max_size = 50 * 1024 * 1024  # 50 MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File too large. Maximum size is 50MB."
            )

        return value

    def create(self, validated_data):
        """Create dataset and trigger validation."""
        validated_data['uploaded_by'] = self.context['request'].user
        validated_data['original_filename'] = validated_data['file'].name
        validated_data['file_size'] = validated_data['file'].size
        return super().create(validated_data)


class DatasetPreviewSerializer(serializers.Serializer):
    """Serializer for dataset preview response."""

    columns = serializers.ListField(child=serializers.CharField())
    data = serializers.ListField(child=serializers.DictField())
    total_rows = serializers.IntegerField()
    preview_rows = serializers.IntegerField()


class ProcessedDatasetSerializer(serializers.ModelSerializer):
    """Serializer for processed datasets."""

    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    source_dataset_names = serializers.SerializerMethodField()

    class Meta:
        model = ProcessedDataset
        fields = [
            'id', 'name', 'description', 'created_at', 'updated_at',
            'created_by', 'created_by_name',
            'source_datasets', 'source_dataset_names',
            'n_lags', 'use_aggregated_categories', 'drop_na_edges',
            'feature_config', 'parquet_file', 'file_size',
            'row_count', 'date_range_start', 'date_range_end',
            'feature_columns', 'target_columns', 'all_columns',
            'column_groups',
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by',
            'parquet_file', 'file_size', 'row_count',
            'date_range_start', 'date_range_end',
            'feature_columns', 'target_columns', 'all_columns',
            'column_groups',
        ]

    def get_source_dataset_names(self, obj):
        return [ds.name for ds in obj.source_datasets.all()]


class FeatureEngineeringSerializer(serializers.Serializer):
    """Serializer for feature engineering request."""

    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    patient_dataset_id = serializers.IntegerField(required=True)
    weather_dataset_id = serializers.IntegerField(required=False, allow_null=True)
    calendar_dataset_id = serializers.IntegerField(required=False, allow_null=True)
    reason_dataset_id = serializers.IntegerField(required=False, allow_null=True)
    n_lags = serializers.IntegerField(default=7, min_value=1, max_value=30)
    use_aggregated_categories = serializers.BooleanField(default=True)
    drop_na_edges = serializers.BooleanField(default=True)

    def validate_patient_dataset_id(self, value):
        """Validate patient dataset exists and is correct type."""
        try:
            dataset = Dataset.objects.get(pk=value)
            if dataset.dataset_type != 'patient':
                raise serializers.ValidationError(
                    "Selected dataset is not a patient arrivals dataset."
                )
            if dataset.status != 'validated':
                raise serializers.ValidationError(
                    "Patient dataset has not been validated."
                )
        except Dataset.DoesNotExist:
            raise serializers.ValidationError("Patient dataset not found.")
        return value

    def validate_weather_dataset_id(self, value):
        """Validate weather dataset if provided."""
        if value is None:
            return value
        try:
            dataset = Dataset.objects.get(pk=value)
            if dataset.dataset_type != 'weather':
                raise serializers.ValidationError(
                    "Selected dataset is not a weather dataset."
                )
        except Dataset.DoesNotExist:
            raise serializers.ValidationError("Weather dataset not found.")
        return value

    def validate_calendar_dataset_id(self, value):
        """Validate calendar dataset if provided."""
        if value is None:
            return value
        try:
            dataset = Dataset.objects.get(pk=value)
            if dataset.dataset_type != 'calendar':
                raise serializers.ValidationError(
                    "Selected dataset is not a calendar dataset."
                )
        except Dataset.DoesNotExist:
            raise serializers.ValidationError("Calendar dataset not found.")
        return value

    def validate_reason_dataset_id(self, value):
        """Validate reason dataset if provided."""
        if value is None:
            return value
        try:
            dataset = Dataset.objects.get(pk=value)
            if dataset.dataset_type != 'reason':
                raise serializers.ValidationError(
                    "Selected dataset is not a reason for visit dataset."
                )
        except Dataset.DoesNotExist:
            raise serializers.ValidationError("Reason dataset not found.")
        return value


class DataFusionLogSerializer(serializers.ModelSerializer):
    """Serializer for data fusion logs."""

    class Meta:
        model = DataFusionLog
        fields = '__all__'


class ColumnGroupsSerializer(serializers.Serializer):
    """Serializer for column groups response."""

    date_columns = serializers.ListField(child=serializers.CharField())
    calendar_features = serializers.ListField(child=serializers.CharField())
    weather_features = serializers.ListField(child=serializers.CharField())
    past_arrivals = serializers.ListField(child=serializers.CharField())
    future_targets = serializers.ListField(child=serializers.CharField())
    clinical_categories = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField())
    )
