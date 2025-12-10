"""
Dashboard views for KPIs and trends.
"""

from datetime import date, timedelta
from django.db.models import Avg, Count, Max
from django.core.cache import cache
from django.conf import settings
from rest_framework import views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated


class DashboardSummaryView(views.APIView):
    """Get dashboard summary KPIs."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Check cache
        cache_key = 'dashboard_summary'
        cached_result = cache.get(cache_key)
        if cached_result:
            return Response(cached_result)

        from models.models import TrainedModel
        from forecast.models import Forecast, DailyActual, ForecastAccuracy
        from data.models import Dataset, ProcessedDataset

        today = date.today()

        # Get production model
        production_model = TrainedModel.objects.filter(
            is_production=True,
            status='completed'
        ).first()

        # Today's forecast
        today_forecast = None
        tomorrow_forecast = None
        if production_model:
            today_fc = Forecast.objects.filter(
                model=production_model,
                forecast_date=today
            ).first()
            if today_fc:
                today_forecast = today_fc.total_arrivals_rounded

            tomorrow_fc = Forecast.objects.filter(
                model=production_model,
                forecast_date=today + timedelta(days=1)
            ).first()
            if tomorrow_fc:
                tomorrow_forecast = tomorrow_fc.total_arrivals_rounded

        # Weekly trend
        week_ago = today - timedelta(days=7)
        recent_actuals = DailyActual.objects.filter(
            date__gte=week_ago
        ).order_by('date')

        weekly_trend = 'stable'
        if recent_actuals.count() >= 2:
            first_half = list(recent_actuals[:len(recent_actuals)//2])
            second_half = list(recent_actuals[len(recent_actuals)//2:])
            if first_half and second_half:
                first_avg = sum(a.total_arrivals for a in first_half) / len(first_half)
                second_avg = sum(a.total_arrivals for a in second_half) / len(second_half)
                diff_pct = (second_avg - first_avg) / first_avg * 100 if first_avg > 0 else 0
                if diff_pct > 5:
                    weekly_trend = 'up'
                elif diff_pct < -5:
                    weekly_trend = 'down'

        # Model accuracy
        model_accuracy = None
        if production_model and production_model.metrics:
            r2 = production_model.metrics.get('r2')
            mape = production_model.metrics.get('mape')
            model_accuracy = {
                'r2': r2,
                'mape': mape,
            }

        # Counts
        dataset_count = Dataset.objects.filter(status='validated').count()
        processed_count = ProcessedDataset.objects.count()
        model_count = TrainedModel.objects.filter(status='completed').count()

        # Recent forecasts
        recent_forecasts = Forecast.objects.filter(
            forecast_date__gte=today
        ).order_by('forecast_date')[:7]

        forecast_preview = [
            {
                'date': f.forecast_date.isoformat(),
                'day': f.forecast_date.strftime('%a'),
                'arrivals': f.total_arrivals_rounded,
            }
            for f in recent_forecasts
        ]

        result = {
            'today_forecast': today_forecast,
            'tomorrow_forecast': tomorrow_forecast,
            'weekly_trend': weekly_trend,
            'model_accuracy': model_accuracy,
            'counts': {
                'datasets': dataset_count,
                'processed_datasets': processed_count,
                'trained_models': model_count,
            },
            'production_model': {
                'id': production_model.id,
                'name': production_model.name,
                'type': production_model.model_type,
            } if production_model else None,
            'forecast_preview': forecast_preview,
        }

        # Cache for 5 minutes
        cache.set(cache_key, result, settings.CACHE_TIMEOUTS.get('dashboard_stats', 300))

        return Response(result)


class DashboardTrendsView(views.APIView):
    """Get trend data for dashboard charts."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from forecast.models import Forecast, DailyActual

        days = int(request.query_params.get('days', 30))
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        # Get actuals
        actuals = DailyActual.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')

        actuals_data = [
            {
                'date': a.date.isoformat(),
                'value': a.total_arrivals,
                'type': 'actual',
            }
            for a in actuals
        ]

        # Get forecasts (future dates)
        forecasts = Forecast.objects.filter(
            forecast_date__gt=end_date,
            forecast_date__lte=end_date + timedelta(days=7)
        ).order_by('forecast_date')

        forecasts_data = [
            {
                'date': f.forecast_date.isoformat(),
                'value': f.total_arrivals_rounded,
                'type': 'forecast',
                'lower': f.confidence_lower,
                'upper': f.confidence_upper,
            }
            for f in forecasts
        ]

        # Day of week averages
        dow_avg = {}
        for a in actuals:
            dow = a.date.strftime('%A')
            if dow not in dow_avg:
                dow_avg[dow] = []
            dow_avg[dow].append(a.total_arrivals)

        dow_averages = [
            {
                'day': dow,
                'average': round(sum(vals) / len(vals), 1),
                'count': len(vals),
            }
            for dow, vals in dow_avg.items()
        ]

        # Category breakdown (from most recent actual)
        category_breakdown = []
        latest_actual = actuals.last()
        if latest_actual and latest_actual.category_breakdown:
            category_breakdown = [
                {'category': k, 'count': v}
                for k, v in latest_actual.category_breakdown.items()
            ]

        return Response({
            'historical': actuals_data,
            'forecasts': forecasts_data,
            'day_of_week_averages': dow_averages,
            'category_breakdown': category_breakdown,
        })
