"""
Task tracking models for async operations.
"""

from django.db import models
from django.conf import settings


class TaskLog(models.Model):
    """
    Log of async Celery tasks for monitoring and debugging.
    """

    class TaskType(models.TextChoices):
        DATA_PROCESSING = 'data_processing', 'Data Processing'
        FEATURE_ENGINEERING = 'feature_engineering', 'Feature Engineering'
        MODEL_TRAINING = 'model_training', 'Model Training'
        FORECASTING = 'forecasting', 'Forecasting'
        BACKTESTING = 'backtesting', 'Backtesting'
        EDA = 'eda', 'EDA Analysis'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        STARTED = 'started', 'Started'
        PROGRESS = 'progress', 'In Progress'
        SUCCESS = 'success', 'Success'
        FAILURE = 'failure', 'Failure'
        REVOKED = 'revoked', 'Revoked'

    task_id = models.CharField(
        max_length=255,
        unique=True,
        help_text="Celery task ID"
    )
    task_type = models.CharField(
        max_length=50,
        choices=TaskType.choices
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='task_logs'
    )

    # Task details
    name = models.CharField(max_length=255)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    progress = models.IntegerField(default=0)
    message = models.TextField(blank=True)

    # Timing
    started_at = models.DateTimeField(null=True)
    completed_at = models.DateTimeField(null=True)
    duration_seconds = models.FloatField(null=True)

    # Input/Output
    input_params = models.JSONField(default=dict)
    result = models.JSONField(default=dict)
    error_traceback = models.TextField(blank=True)

    # Related objects
    related_model_id = models.IntegerField(null=True)
    related_model_type = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'task_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.status})"
