"""
Forecast models for HealthForecast AI.
"""

from django.db import models
from django.conf import settings


class Forecast(models.Model):
    """
    Generated forecast for a specific date and horizon.
    """

    model = models.ForeignKey(
        'models.TrainedModel',
        on_delete=models.CASCADE,
        related_name='forecasts'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='forecasts',
        null=True
    )

    # Forecast identification
    forecast_date = models.DateField(
        help_text="The date being forecasted"
    )
    generation_date = models.DateField(
        auto_now_add=True,
        help_text="The date when forecast was generated"
    )
    horizon = models.IntegerField(
        help_text="Days ahead from generation date (1-7)"
    )

    # Predictions
    total_arrivals = models.FloatField(
        help_text="Predicted total patient arrivals"
    )
    total_arrivals_rounded = models.IntegerField(
        null=True,
        help_text="Rounded prediction for display"
    )

    # Category breakdown
    category_breakdown = models.JSONField(
        default=dict,
        help_text="Predictions by clinical category"
    )

    # Confidence intervals
    confidence_lower = models.FloatField(
        null=True,
        help_text="Lower bound of 95% confidence interval"
    )
    confidence_upper = models.FloatField(
        null=True,
        help_text="Upper bound of 95% confidence interval"
    )
    confidence_level = models.FloatField(
        default=0.95,
        help_text="Confidence level (e.g., 0.95 for 95%)"
    )

    # Additional predictions
    predictions_detail = models.JSONField(
        default=dict,
        help_text="Additional prediction details"
    )

    class Meta:
        db_table = 'forecasts'
        ordering = ['-created_at', 'horizon']
        unique_together = ['model', 'forecast_date', 'horizon']
        verbose_name = 'Forecast'
        verbose_name_plural = 'Forecasts'

    def __str__(self):
        return f"Forecast for {self.forecast_date} (H+{self.horizon})"

    def save(self, *args, **kwargs):
        # Round the prediction for display
        self.total_arrivals_rounded = round(self.total_arrivals)
        super().save(*args, **kwargs)


class DailyActual(models.Model):
    """
    Actual patient arrivals for tracking forecast accuracy.
    """

    date = models.DateField(
        unique=True,
        help_text="The date of actual arrivals"
    )
    recorded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Actual values
    total_arrivals = models.IntegerField(
        help_text="Actual total patient arrivals"
    )

    # Category breakdown
    category_breakdown = models.JSONField(
        default=dict,
        help_text="Actual arrivals by clinical category"
    )

    # Detailed breakdown (granular reasons)
    detailed_breakdown = models.JSONField(
        default=dict,
        help_text="Actual arrivals by specific reason"
    )

    # Data source
    source = models.CharField(
        max_length=100,
        default='upload',
        help_text="Source of actual data (upload, api, manual)"
    )

    class Meta:
        db_table = 'daily_actuals'
        ordering = ['-date']
        verbose_name = 'Daily Actual'
        verbose_name_plural = 'Daily Actuals'

    def __str__(self):
        return f"Actuals for {self.date}: {self.total_arrivals}"


class ForecastAccuracy(models.Model):
    """
    Computed accuracy metrics comparing forecasts to actuals.
    """

    forecast = models.OneToOneField(
        Forecast,
        on_delete=models.CASCADE,
        related_name='accuracy'
    )
    actual = models.ForeignKey(
        DailyActual,
        on_delete=models.CASCADE,
        related_name='accuracy_records'
    )
    computed_at = models.DateTimeField(auto_now_add=True)

    # Error metrics
    absolute_error = models.FloatField(
        help_text="Absolute error |predicted - actual|"
    )
    percentage_error = models.FloatField(
        help_text="Percentage error (predicted - actual) / actual * 100"
    )
    squared_error = models.FloatField(
        help_text="Squared error (predicted - actual)^2"
    )

    # Category-level errors
    category_errors = models.JSONField(
        default=dict,
        help_text="Error metrics by category"
    )

    class Meta:
        db_table = 'forecast_accuracy'
        ordering = ['-computed_at']

    def __str__(self):
        return f"Accuracy for forecast {self.forecast.id}"


class ForecastBatch(models.Model):
    """
    Batch of forecasts generated together.
    """

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='forecast_batches'
    )
    model = models.ForeignKey(
        'models.TrainedModel',
        on_delete=models.CASCADE,
        related_name='forecast_batches'
    )

    # Batch details
    forecasts = models.ManyToManyField(
        Forecast,
        related_name='batches'
    )
    horizons = models.JSONField(
        default=list,
        help_text="Horizons included in this batch"
    )

    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='pending'
    )
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = 'forecast_batches'
        ordering = ['-created_at']

    def __str__(self):
        return f"Forecast batch {self.id} - {self.created_at.date()}"
