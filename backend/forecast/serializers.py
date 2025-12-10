"""
Serializers for forecasting.
"""

from rest_framework import serializers
from .models import Forecast, DailyActual, ForecastAccuracy, ForecastBatch


class ForecastSerializer(serializers.ModelSerializer):
    """Serializer for forecasts."""

    model_name = serializers.CharField(source='model.name', read_only=True)
    model_type = serializers.CharField(source='model.model_type', read_only=True)

    class Meta:
        model = Forecast
        fields = [
            'id', 'model', 'model_name', 'model_type',
            'created_at', 'forecast_date', 'generation_date', 'horizon',
            'total_arrivals', 'total_arrivals_rounded',
            'category_breakdown',
            'confidence_lower', 'confidence_upper', 'confidence_level',
            'predictions_detail',
        ]
        read_only_fields = ['id', 'created_at', 'generation_date']


class GenerateForecastSerializer(serializers.Serializer):
    """Serializer for forecast generation request."""

    model_id = serializers.IntegerField()
    horizons = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=30),
        default=[1, 2, 3, 4, 5, 6, 7]
    )
    include_categories = serializers.BooleanField(default=True)

    def validate_model_id(self, value):
        """Validate model exists and is trained."""
        from models.models import TrainedModel
        try:
            model = TrainedModel.objects.get(pk=value)
            if model.status != 'completed':
                raise serializers.ValidationError("Model is not trained.")
        except TrainedModel.DoesNotExist:
            raise serializers.ValidationError("Model not found.")
        return value


class DailyActualSerializer(serializers.ModelSerializer):
    """Serializer for daily actuals."""

    class Meta:
        model = DailyActual
        fields = [
            'id', 'date', 'recorded_at', 'updated_at',
            'total_arrivals', 'category_breakdown', 'detailed_breakdown',
            'source',
        ]
        read_only_fields = ['id', 'recorded_at', 'updated_at']


class ForecastAccuracySerializer(serializers.ModelSerializer):
    """Serializer for forecast accuracy."""

    forecast_date = serializers.DateField(source='forecast.forecast_date', read_only=True)
    horizon = serializers.IntegerField(source='forecast.horizon', read_only=True)
    predicted = serializers.FloatField(source='forecast.total_arrivals', read_only=True)
    actual = serializers.IntegerField(source='actual.total_arrivals', read_only=True)

    class Meta:
        model = ForecastAccuracy
        fields = [
            'id', 'computed_at',
            'forecast_date', 'horizon', 'predicted', 'actual',
            'absolute_error', 'percentage_error', 'squared_error',
            'category_errors',
        ]
        read_only_fields = ['id', 'computed_at']


class ForecastBatchSerializer(serializers.ModelSerializer):
    """Serializer for forecast batches."""

    model_name = serializers.CharField(source='model.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    forecast_count = serializers.SerializerMethodField()

    class Meta:
        model = ForecastBatch
        fields = [
            'id', 'created_at', 'created_by', 'created_by_name',
            'model', 'model_name', 'horizons',
            'status', 'error_message', 'forecast_count',
        ]
        read_only_fields = ['id', 'created_at', 'status']

    def get_forecast_count(self, obj):
        return obj.forecasts.count()


class ForecastCardSerializer(serializers.Serializer):
    """Serializer for forecast cards (7-day horizon)."""

    date = serializers.DateField()
    day_name = serializers.CharField()
    predicted_arrivals = serializers.IntegerField()
    confidence = serializers.DictField()
    category_breakdown = serializers.DictField(required=False)
    trend = serializers.CharField()
    horizon = serializers.IntegerField()
