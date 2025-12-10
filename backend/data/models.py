"""
Data models for HealthForecast AI.
"""

import os
from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator


def dataset_upload_path(instance, filename):
    """Generate upload path for dataset files."""
    return f'datasets/{instance.dataset_type}/{filename}'


def processed_upload_path(instance, filename):
    """Generate upload path for processed dataset files."""
    return f'processed/{filename}'


class Dataset(models.Model):
    """
    Uploaded dataset metadata.

    Stores information about raw datasets uploaded by users,
    including patient arrivals, weather data, calendar/holidays,
    and reason for visit data.
    """

    class DatasetType(models.TextChoices):
        PATIENT = 'patient', 'Patient Arrivals'
        WEATHER = 'weather', 'Weather Data'
        CALENDAR = 'calendar', 'Calendar/Holidays'
        REASON = 'reason', 'Reason for Visit'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending Validation'
        VALIDATED = 'validated', 'Validated'
        ERROR = 'error', 'Validation Error'

    name = models.CharField(
        max_length=255,
        help_text="Human-readable name for the dataset"
    )
    description = models.TextField(
        blank=True,
        help_text="Description of the dataset contents"
    )
    dataset_type = models.CharField(
        max_length=20,
        choices=DatasetType.choices,
        help_text="Type of data contained in the dataset"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='datasets'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # File storage
    file = models.FileField(
        upload_to=dataset_upload_path,
        validators=[FileExtensionValidator(allowed_extensions=['csv', 'xlsx', 'parquet'])]
    )
    original_filename = models.CharField(max_length=255)
    file_size = models.BigIntegerField(null=True, help_text="File size in bytes")

    # Dataset statistics
    row_count = models.IntegerField(null=True)
    column_count = models.IntegerField(null=True)
    date_range_start = models.DateField(null=True)
    date_range_end = models.DateField(null=True)

    # Schema information
    columns_json = models.JSONField(
        default=list,
        help_text="List of column names"
    )
    column_types = models.JSONField(
        default=dict,
        help_text="Mapping of column names to data types"
    )
    date_column = models.CharField(
        max_length=100,
        blank=True,
        help_text="Detected or specified date column"
    )

    # Validation
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    validation_errors = models.JSONField(
        default=list,
        help_text="List of validation error messages"
    )

    class Meta:
        db_table = 'datasets'
        ordering = ['-uploaded_at']
        verbose_name = 'Dataset'
        verbose_name_plural = 'Datasets'

    def __str__(self):
        return f"{self.name} ({self.get_dataset_type_display()})"

    def delete(self, *args, **kwargs):
        """Delete the file when the model instance is deleted."""
        if self.file:
            if os.path.isfile(self.file.path):
                os.remove(self.file.path)
        super().delete(*args, **kwargs)

    @property
    def file_extension(self):
        """Get the file extension."""
        if self.file:
            return os.path.splitext(self.file.name)[1].lower()
        return ''

    @property
    def date_range_days(self):
        """Calculate the number of days in the date range."""
        if self.date_range_start and self.date_range_end:
            return (self.date_range_end - self.date_range_start).days + 1
        return None


class ProcessedDataset(models.Model):
    """
    Feature-engineered dataset ready for training.

    Created by fusing multiple datasets (patient, weather, calendar, reason)
    and applying feature engineering transformations.
    """

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='processed_datasets'
    )

    # Source datasets
    source_datasets = models.ManyToManyField(
        Dataset,
        related_name='processed_versions'
    )

    # Feature engineering configuration
    n_lags = models.IntegerField(
        default=7,
        help_text="Number of lag features created"
    )
    use_aggregated_categories = models.BooleanField(
        default=True,
        help_text="Whether clinical categories are aggregated"
    )
    drop_na_edges = models.BooleanField(
        default=True,
        help_text="Whether NaN rows at edges were dropped"
    )
    feature_config = models.JSONField(
        default=dict,
        help_text="Additional feature engineering configuration"
    )

    # Storage
    parquet_file = models.FileField(
        upload_to=processed_upload_path,
        validators=[FileExtensionValidator(allowed_extensions=['parquet'])]
    )
    file_size = models.BigIntegerField(null=True, help_text="File size in bytes")

    # Dataset statistics
    row_count = models.IntegerField()
    date_range_start = models.DateField(null=True)
    date_range_end = models.DateField(null=True)

    # Column information
    feature_columns = models.JSONField(
        default=list,
        help_text="List of feature column names"
    )
    target_columns = models.JSONField(
        default=list,
        help_text="List of target column names (Target_1, Target_2, etc.)"
    )
    all_columns = models.JSONField(
        default=list,
        help_text="All column names in the processed dataset"
    )

    # Column groups for easier access
    column_groups = models.JSONField(
        default=dict,
        help_text="Categorized columns: date, calendar, weather, arrivals, targets, categories"
    )

    class Meta:
        db_table = 'processed_datasets'
        ordering = ['-created_at']
        verbose_name = 'Processed Dataset'
        verbose_name_plural = 'Processed Datasets'

    def __str__(self):
        return f"{self.name} ({self.row_count} rows)"

    def delete(self, *args, **kwargs):
        """Delete the parquet file when the model instance is deleted."""
        if self.parquet_file:
            if os.path.isfile(self.parquet_file.path):
                os.remove(self.parquet_file.path)
        super().delete(*args, **kwargs)


class DataFusionLog(models.Model):
    """
    Log of data fusion operations for debugging and auditing.
    """

    processed_dataset = models.ForeignKey(
        ProcessedDataset,
        on_delete=models.CASCADE,
        related_name='fusion_logs'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # Fusion details
    patient_dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        related_name='patient_fusion_logs'
    )
    weather_dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        related_name='weather_fusion_logs'
    )
    calendar_dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        related_name='calendar_fusion_logs'
    )
    reason_dataset = models.ForeignKey(
        Dataset,
        on_delete=models.SET_NULL,
        null=True,
        related_name='reason_fusion_logs'
    )

    # Fusion statistics
    initial_row_count = models.IntegerField(null=True)
    final_row_count = models.IntegerField(null=True)
    dropped_rows = models.IntegerField(null=True)
    merge_warnings = models.JSONField(default=list)

    # Processing time
    processing_time_seconds = models.FloatField(null=True)

    class Meta:
        db_table = 'data_fusion_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f"Fusion log for {self.processed_dataset.name}"


class SupabaseConnection(models.Model):
    """
    Supabase connection configuration.
    Stores credentials for connecting to external Supabase databases.
    """

    name = models.CharField(
        max_length=255,
        help_text="Name for this connection"
    )
    description = models.TextField(
        blank=True,
        help_text="Description of the Supabase project"
    )
    supabase_url = models.URLField(
        help_text="Supabase project URL (e.g., https://xxx.supabase.co)"
    )
    supabase_key = models.CharField(
        max_length=500,
        help_text="Supabase anon or service role key"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this connection is active"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='supabase_connections'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Connection status
    last_tested = models.DateTimeField(null=True, blank=True)
    last_test_success = models.BooleanField(null=True)
    last_test_message = models.TextField(blank=True)

    # Cached table list
    cached_tables = models.JSONField(
        default=list,
        help_text="Cached list of available tables"
    )

    class Meta:
        db_table = 'supabase_connections'
        ordering = ['-created_at']
        verbose_name = 'Supabase Connection'
        verbose_name_plural = 'Supabase Connections'

    def __str__(self):
        return f"{self.name} ({self.supabase_url})"

    def get_masked_key(self):
        """Return masked API key for display."""
        if len(self.supabase_key) > 10:
            return f"{self.supabase_key[:10]}...{self.supabase_key[-4:]}"
        return "***"
