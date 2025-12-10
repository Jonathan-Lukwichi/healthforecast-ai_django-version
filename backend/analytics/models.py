"""
Analytics models for HealthForecast AI.
"""

from django.db import models
from django.conf import settings


class EDAReport(models.Model):
    """
    Exploratory Data Analysis report for a dataset.
    """

    dataset = models.ForeignKey(
        'data.Dataset',
        on_delete=models.CASCADE,
        related_name='eda_reports'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='eda_reports'
    )

    # Basic statistics
    summary_statistics = models.JSONField(
        default=dict,
        help_text="Mean, median, std, min, max for numeric columns"
    )
    missing_values = models.JSONField(
        default=dict,
        help_text="Missing value counts and percentages"
    )
    data_types = models.JSONField(
        default=dict,
        help_text="Inferred data types for each column"
    )

    # Time series analysis
    time_series_stats = models.JSONField(
        default=dict,
        help_text="Trend, seasonality, stationarity tests"
    )
    decomposition = models.JSONField(
        default=dict,
        help_text="Time series decomposition results"
    )

    # Correlation analysis
    correlations = models.JSONField(
        default=dict,
        help_text="Correlation matrix for numeric columns"
    )

    # Distribution analysis
    distributions = models.JSONField(
        default=dict,
        help_text="Distribution statistics and normality tests"
    )

    # Outlier detection
    outliers = models.JSONField(
        default=dict,
        help_text="Detected outliers by column"
    )

    class Meta:
        db_table = 'eda_reports'
        ordering = ['-created_at']

    def __str__(self):
        return f"EDA Report for {self.dataset.name}"


class TimeSeriesDecomposition(models.Model):
    """
    Stored time series decomposition for a dataset.
    """

    dataset = models.ForeignKey(
        'data.ProcessedDataset',
        on_delete=models.CASCADE,
        related_name='decompositions'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # Decomposition configuration
    column = models.CharField(max_length=100)
    method = models.CharField(
        max_length=50,
        choices=[
            ('additive', 'Additive'),
            ('multiplicative', 'Multiplicative'),
        ],
        default='additive'
    )
    period = models.IntegerField(default=7)

    # Components (stored as JSON arrays)
    trend = models.JSONField(default=list)
    seasonal = models.JSONField(default=list)
    residual = models.JSONField(default=list)
    dates = models.JSONField(default=list)

    # Statistics
    seasonal_strength = models.FloatField(null=True)
    trend_strength = models.FloatField(null=True)

    class Meta:
        db_table = 'ts_decompositions'
        ordering = ['-created_at']

    def __str__(self):
        return f"Decomposition of {self.column} - {self.dataset.name}"


class FeatureImportanceAnalysis(models.Model):
    """
    Feature importance analysis results.
    """

    processed_dataset = models.ForeignKey(
        'data.ProcessedDataset',
        on_delete=models.CASCADE,
        related_name='feature_analyses'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feature_analyses'
    )

    # Analysis configuration
    target_column = models.CharField(max_length=100)
    method = models.CharField(
        max_length=50,
        choices=[
            ('permutation', 'Permutation Importance'),
            ('lasso', 'LASSO Selection'),
            ('gradient_boosting', 'Gradient Boosting'),
            ('correlation', 'Correlation Analysis'),
            ('mutual_info', 'Mutual Information'),
        ]
    )

    # Results
    importance_scores = models.JSONField(
        default=dict,
        help_text="Feature importance scores"
    )
    selected_features = models.JSONField(
        default=list,
        help_text="Top selected features"
    )
    analysis_metadata = models.JSONField(
        default=dict,
        help_text="Additional analysis metadata"
    )

    class Meta:
        db_table = 'feature_importance_analyses'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.method} analysis for {self.processed_dataset.name}"
