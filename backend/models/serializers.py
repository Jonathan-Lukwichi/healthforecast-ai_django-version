"""
Serializers for ML models.
"""

from rest_framework import serializers
from .models import TrainedModel, ModelComparison, CrossValidationResult


class TrainedModelListSerializer(serializers.ModelSerializer):
    """Serializer for listing trained models."""

    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    dataset_name = serializers.CharField(source='dataset.name', read_only=True)

    class Meta:
        model = TrainedModel
        fields = [
            'id', 'name', 'description', 'model_type', 'status',
            'created_at', 'created_by', 'created_by_name',
            'dataset', 'dataset_name',
            'metrics', 'is_active', 'is_production',
            'training_time_seconds',
        ]
        read_only_fields = ['id', 'created_at', 'created_by', 'status', 'metrics']


class TrainedModelDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a trained model."""

    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    dataset_name = serializers.CharField(source='dataset.name', read_only=True)

    class Meta:
        model = TrainedModel
        fields = [
            'id', 'name', 'description', 'model_type', 'status',
            'created_at', 'updated_at', 'created_by', 'created_by_name',
            'dataset', 'dataset_name',
            'target_column', 'feature_columns', 'horizons', 'train_test_split',
            'hyperparameters', 'metrics', 'horizon_results', 'feature_importance',
            'training_samples', 'test_samples', 'training_time_seconds',
            'training_progress', 'training_log', 'error_message',
            'celery_task_id', 'is_active', 'is_production',
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by',
            'status', 'metrics', 'horizon_results', 'feature_importance',
            'training_samples', 'test_samples', 'training_time_seconds',
            'training_progress', 'training_log', 'error_message',
            'celery_task_id',
        ]


class TrainModelSerializer(serializers.Serializer):
    """Serializer for model training request."""

    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    dataset_id = serializers.IntegerField()
    model_type = serializers.ChoiceField(choices=[
        ('arima', 'ARIMA'),
        ('sarimax', 'SARIMAX'),
        ('xgboost', 'XGBoost'),
        ('lstm', 'LSTM'),
        ('ann', 'ANN'),
        ('ensemble', 'Ensemble'),
    ])
    target_column = serializers.CharField(default='Target_1')
    feature_columns = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    horizons = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=30),
        default=[1, 2, 3, 4, 5, 6, 7]
    )
    hyperparameters = serializers.DictField(required=False, default=dict)
    train_test_split = serializers.FloatField(
        default=0.8,
        min_value=0.5,
        max_value=0.95
    )

    def validate_dataset_id(self, value):
        """Validate dataset exists."""
        from data.models import ProcessedDataset
        try:
            ProcessedDataset.objects.get(pk=value)
        except ProcessedDataset.DoesNotExist:
            raise serializers.ValidationError("Processed dataset not found.")
        return value


class TrainingStatusSerializer(serializers.Serializer):
    """Serializer for training status response."""

    task_id = serializers.CharField()
    status = serializers.CharField()
    progress = serializers.IntegerField()
    message = serializers.CharField(required=False)
    result = serializers.DictField(required=False)


class FeatureImportanceSerializer(serializers.Serializer):
    """Serializer for feature importance response."""

    features = serializers.ListField(
        child=serializers.DictField()
    )
    model_type = serializers.CharField()


class ModelComparisonSerializer(serializers.ModelSerializer):
    """Serializer for model comparisons."""

    created_by_name = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = ModelComparison
        fields = [
            'id', 'name', 'description', 'created_at',
            'created_by', 'created_by_name',
            'models', 'dataset',
            'comparison_metrics', 'best_model_by_metric',
        ]
        read_only_fields = ['id', 'created_at', 'created_by']


class CrossValidationResultSerializer(serializers.ModelSerializer):
    """Serializer for cross-validation results."""

    model_name = serializers.CharField(source='model.name', read_only=True)

    class Meta:
        model = CrossValidationResult
        fields = [
            'id', 'model', 'model_name', 'created_at',
            'cv_type', 'n_folds', 'gap',
            'fold_results', 'mean_metrics', 'std_metrics',
        ]
        read_only_fields = ['id', 'created_at']


class BacktestSerializer(serializers.Serializer):
    """Serializer for backtest request."""

    model_id = serializers.IntegerField()
    cv_folds = serializers.IntegerField(default=5, min_value=2, max_value=20)
    cv_type = serializers.ChoiceField(
        choices=['expanding', 'rolling', 'walk_forward'],
        default='expanding'
    )
