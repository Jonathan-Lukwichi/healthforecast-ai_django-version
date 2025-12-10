"""
ML Model models for HealthForecast AI.
"""

import os
from django.db import models
from django.conf import settings


def model_upload_path(instance, filename):
    """Generate upload path for trained model files."""
    return f'trained_models/{instance.model_type}/{filename}'


class TrainedModel(models.Model):
    """
    Trained ML/Statistical model.

    Stores metadata and artifacts for trained forecasting models,
    including hyperparameters, performance metrics, and model files.
    """

    class ModelType(models.TextChoices):
        ARIMA = 'arima', 'ARIMA'
        SARIMAX = 'sarimax', 'SARIMAX'
        XGBOOST = 'xgboost', 'XGBoost'
        LSTM = 'lstm', 'LSTM'
        ANN = 'ann', 'ANN (Neural Network)'
        ENSEMBLE = 'ensemble', 'Ensemble'
        STACKING = 'stacking', 'Stacking'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        TRAINING = 'training', 'Training'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'

    name = models.CharField(
        max_length=255,
        help_text="Human-readable name for the model"
    )
    description = models.TextField(
        blank=True,
        help_text="Description of the model"
    )
    model_type = models.CharField(
        max_length=20,
        choices=ModelType.choices,
        help_text="Type of ML/statistical model"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='trained_models'
    )

    # Source dataset
    dataset = models.ForeignKey(
        'data.ProcessedDataset',
        on_delete=models.CASCADE,
        related_name='trained_models'
    )

    # Training configuration
    target_column = models.CharField(
        max_length=100,
        default='Target_1',
        help_text="Primary target column"
    )
    feature_columns = models.JSONField(
        default=list,
        help_text="List of feature columns used"
    )
    horizons = models.JSONField(
        default=list,
        help_text="Forecast horizons (e.g., [1, 2, 3, 4, 5, 6, 7])"
    )
    train_test_split = models.FloatField(
        default=0.8,
        help_text="Proportion of data used for training"
    )

    # Hyperparameters
    hyperparameters = models.JSONField(
        default=dict,
        help_text="Model hyperparameters"
    )

    # Model artifacts
    model_file = models.FileField(
        upload_to=model_upload_path,
        null=True,
        blank=True,
        help_text="Serialized model file (joblib/pickle/h5)"
    )
    scaler_file = models.FileField(
        upload_to=model_upload_path,
        null=True,
        blank=True,
        help_text="Feature scaler file if applicable"
    )
    file_size = models.BigIntegerField(null=True, help_text="Model file size in bytes")

    # Training status
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    celery_task_id = models.CharField(
        max_length=255,
        blank=True,
        help_text="Celery task ID for async training"
    )
    training_progress = models.IntegerField(
        default=0,
        help_text="Training progress percentage (0-100)"
    )
    training_log = models.TextField(
        blank=True,
        help_text="Training log messages"
    )
    error_message = models.TextField(
        blank=True,
        help_text="Error message if training failed"
    )

    # Performance metrics (overall)
    metrics = models.JSONField(
        default=dict,
        help_text="Overall metrics: {mae, rmse, mape, r2, mse}"
    )

    # Multi-horizon results
    horizon_results = models.JSONField(
        default=dict,
        help_text="Per-horizon metrics: {1: {mae, rmse, ...}, 2: {...}, ...}"
    )

    # Feature importance
    feature_importance = models.JSONField(
        default=dict,
        help_text="Feature importance scores"
    )

    # Training metadata
    training_samples = models.IntegerField(null=True)
    test_samples = models.IntegerField(null=True)
    training_time_seconds = models.FloatField(null=True)

    # Model state
    is_active = models.BooleanField(
        default=True,
        help_text="Whether model is active for forecasting"
    )
    is_production = models.BooleanField(
        default=False,
        help_text="Whether model is the production model"
    )

    class Meta:
        db_table = 'trained_models'
        ordering = ['-created_at']
        verbose_name = 'Trained Model'
        verbose_name_plural = 'Trained Models'

    def __str__(self):
        return f"{self.name} ({self.get_model_type_display()})"

    def delete(self, *args, **kwargs):
        """Delete model files when the instance is deleted."""
        if self.model_file:
            if os.path.isfile(self.model_file.path):
                os.remove(self.model_file.path)
        if self.scaler_file:
            if os.path.isfile(self.scaler_file.path):
                os.remove(self.scaler_file.path)
        super().delete(*args, **kwargs)

    @property
    def is_trained(self):
        """Check if model training is completed."""
        return self.status == self.Status.COMPLETED


class ModelComparison(models.Model):
    """
    Comparison of multiple models for benchmarking.
    """

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='model_comparisons'
    )

    trained_models = models.ManyToManyField(
        TrainedModel,
        related_name='comparisons'
    )
    dataset = models.ForeignKey(
        'data.ProcessedDataset',
        on_delete=models.CASCADE,
        related_name='model_comparisons'
    )

    # Comparison results
    comparison_metrics = models.JSONField(
        default=dict,
        help_text="Comparison metrics by model and horizon"
    )
    best_model_by_metric = models.JSONField(
        default=dict,
        help_text="Best model ID for each metric"
    )

    class Meta:
        db_table = 'model_comparisons'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class CrossValidationResult(models.Model):
    """
    Cross-validation results for time series backtesting.
    """

    model = models.ForeignKey(
        TrainedModel,
        on_delete=models.CASCADE,
        related_name='cv_results'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # CV configuration
    cv_type = models.CharField(
        max_length=50,
        choices=[
            ('expanding', 'Expanding Window'),
            ('rolling', 'Rolling Window'),
            ('walk_forward', 'Walk-Forward'),
        ],
        default='expanding'
    )
    n_folds = models.IntegerField(default=5)
    gap = models.IntegerField(
        default=0,
        help_text="Gap between train and test sets"
    )

    # Results
    fold_results = models.JSONField(
        default=list,
        help_text="List of metrics for each fold"
    )
    mean_metrics = models.JSONField(
        default=dict,
        help_text="Mean metrics across all folds"
    )
    std_metrics = models.JSONField(
        default=dict,
        help_text="Standard deviation of metrics"
    )

    class Meta:
        db_table = 'cv_results'
        ordering = ['-created_at']

    def __str__(self):
        return f"CV Results for {self.model.name}"
