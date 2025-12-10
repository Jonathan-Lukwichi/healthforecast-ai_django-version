"""
Views for forecasting.
"""

from datetime import date, timedelta
from django.db.models import Avg, Q
from rest_framework import status, generics, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdminRole, IsAdminOrReadOnly
from .models import Forecast, DailyActual, ForecastAccuracy, ForecastBatch
from .serializers import (
    ForecastSerializer,
    GenerateForecastSerializer,
    DailyActualSerializer,
    ForecastAccuracySerializer,
    ForecastBatchSerializer,
    ForecastCardSerializer,
)
from tasks.training import generate_forecast_task


class GenerateForecastView(views.APIView):
    """Generate forecasts for specified horizons."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        serializer = GenerateForecastSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        # Start async task
        task = generate_forecast_task.delay(
            model_id=data['model_id'],
            horizons=data['horizons'],
            include_categories=data['include_categories'],
        )

        return Response({
            'message': 'Forecast generation started',
            'task_id': task.id,
        }, status=status.HTTP_202_ACCEPTED)


class LatestForecastsView(views.APIView):
    """Get the most recent forecasts."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Get the latest batch of forecasts
        latest_batch = ForecastBatch.objects.filter(
            status='completed'
        ).order_by('-created_at').first()

        if not latest_batch:
            # Get most recent individual forecasts
            forecasts = Forecast.objects.order_by('-created_at')[:7]
        else:
            forecasts = latest_batch.forecasts.all().order_by('horizon')

        serializer = ForecastSerializer(forecasts, many=True)
        return Response(serializer.data)


class ForecastCardsView(views.APIView):
    """Get forecast cards for 7-day horizon display."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Get production model forecasts or most recent
        from models.models import TrainedModel

        production_model = TrainedModel.objects.filter(
            is_production=True,
            status='completed'
        ).first()

        if production_model:
            forecasts = Forecast.objects.filter(
                model=production_model
            ).order_by('-created_at', 'horizon')[:7]
        else:
            forecasts = Forecast.objects.order_by('-created_at')[:7]

        # Build forecast cards
        cards = []
        today = date.today()

        for f in forecasts:
            # Determine trend (compare to previous day)
            prev_forecast = Forecast.objects.filter(
                model=f.model,
                forecast_date=f.forecast_date - timedelta(days=1)
            ).first()

            if prev_forecast:
                diff = f.total_arrivals - prev_forecast.total_arrivals
                if diff > 5:
                    trend = 'up'
                elif diff < -5:
                    trend = 'down'
                else:
                    trend = 'stable'
            else:
                trend = 'stable'

            card = {
                'date': f.forecast_date,
                'day_name': f.forecast_date.strftime('%A'),
                'predicted_arrivals': f.total_arrivals_rounded,
                'confidence': {
                    'lower': f.confidence_lower,
                    'upper': f.confidence_upper,
                },
                'category_breakdown': f.category_breakdown,
                'trend': trend,
                'horizon': f.horizon,
            }
            cards.append(card)

        serializer = ForecastCardSerializer(cards, many=True)
        return Response(serializer.data)


class ForecastHistoryView(generics.ListAPIView):
    """Get historical forecasts."""

    serializer_class = ForecastSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['model', 'horizon']
    ordering_fields = ['created_at', 'forecast_date']

    def get_queryset(self):
        queryset = Forecast.objects.all().order_by('-created_at')

        # Date range filter
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')

        if start_date:
            queryset = queryset.filter(forecast_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(forecast_date__lte=end_date)

        return queryset


class ForecastAccuracyView(views.APIView):
    """Get forecast vs actual comparison."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Get accuracy records
        accuracy_records = ForecastAccuracy.objects.select_related(
            'forecast', 'actual'
        ).order_by('-computed_at')[:100]

        serializer = ForecastAccuracySerializer(accuracy_records, many=True)

        # Calculate summary metrics
        if accuracy_records:
            avg_mae = accuracy_records.aggregate(
                avg_mae=Avg('absolute_error')
            )['avg_mae']
            avg_mape = accuracy_records.aggregate(
                avg_mape=Avg('percentage_error')
            )['avg_mape']
        else:
            avg_mae = None
            avg_mape = None

        return Response({
            'records': serializer.data,
            'summary': {
                'avg_mae': avg_mae,
                'avg_mape': avg_mape,
                'record_count': len(accuracy_records),
            }
        })


class DailyActualListView(generics.ListCreateAPIView):
    """List or create daily actuals."""

    queryset = DailyActual.objects.all()
    serializer_class = DailyActualSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    filterset_fields = ['date', 'source']
    ordering_fields = ['date']


class DailyActualDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a daily actual."""

    queryset = DailyActual.objects.all()
    serializer_class = DailyActualSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


class ComputeAccuracyView(views.APIView):
    """Compute accuracy for forecasts with matching actuals."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        # Find forecasts without accuracy records that have matching actuals
        uncomputed = Forecast.objects.filter(
            accuracy__isnull=True
        ).select_related('model')

        computed_count = 0

        for forecast in uncomputed:
            try:
                actual = DailyActual.objects.get(date=forecast.forecast_date)

                # Compute errors
                abs_error = abs(forecast.total_arrivals - actual.total_arrivals)
                pct_error = (
                    (forecast.total_arrivals - actual.total_arrivals) /
                    actual.total_arrivals * 100
                ) if actual.total_arrivals != 0 else 0
                sq_error = abs_error ** 2

                ForecastAccuracy.objects.create(
                    forecast=forecast,
                    actual=actual,
                    absolute_error=abs_error,
                    percentage_error=pct_error,
                    squared_error=sq_error,
                )
                computed_count += 1

            except DailyActual.DoesNotExist:
                continue

        return Response({
            'message': f'Computed accuracy for {computed_count} forecasts',
            'computed_count': computed_count,
        })


class ForecastBatchListView(generics.ListAPIView):
    """List forecast batches."""

    queryset = ForecastBatch.objects.all()
    serializer_class = ForecastBatchSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['model', 'status']
    ordering_fields = ['created_at']
