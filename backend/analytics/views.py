"""
Views for analytics and EDA.
"""

import pandas as pd
import numpy as np
from django.core.cache import cache
from django.conf import settings
from rest_framework import status, generics, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import EDAReport, TimeSeriesDecomposition, FeatureImportanceAnalysis
from .serializers import (
    EDAReportSerializer,
    TimeSeriesDecompositionSerializer,
    FeatureImportanceAnalysisSerializer,
)


class EDAView(views.APIView):
    """Exploratory data analysis for a dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, dataset_id):
        from data.models import Dataset
        from data.services import DatasetService

        try:
            dataset = Dataset.objects.get(pk=dataset_id)
        except Dataset.DoesNotExist:
            return Response(
                {'error': 'Dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check cache
        cache_key = f'eda_{dataset_id}'
        cached_result = cache.get(cache_key)
        if cached_result:
            return Response(cached_result)

        try:
            service = DatasetService()
            df = service.read_dataset(dataset)

            # Basic statistics
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            summary_stats = {}
            for col in numeric_cols:
                summary_stats[col] = {
                    'mean': float(df[col].mean()) if not pd.isna(df[col].mean()) else None,
                    'median': float(df[col].median()) if not pd.isna(df[col].median()) else None,
                    'std': float(df[col].std()) if not pd.isna(df[col].std()) else None,
                    'min': float(df[col].min()) if not pd.isna(df[col].min()) else None,
                    'max': float(df[col].max()) if not pd.isna(df[col].max()) else None,
                    'q1': float(df[col].quantile(0.25)) if not pd.isna(df[col].quantile(0.25)) else None,
                    'q3': float(df[col].quantile(0.75)) if not pd.isna(df[col].quantile(0.75)) else None,
                }

            # Missing values
            missing_values = {}
            for col in df.columns:
                missing_count = int(df[col].isna().sum())
                missing_values[col] = {
                    'count': missing_count,
                    'percentage': round(missing_count / len(df) * 100, 2),
                }

            # Correlations (numeric columns only)
            correlations = {}
            if len(numeric_cols) > 1:
                corr_matrix = df[numeric_cols].corr()
                for col in numeric_cols:
                    correlations[col] = {
                        c: round(v, 4)
                        for c, v in corr_matrix[col].items()
                        if not pd.isna(v)
                    }

            # Distribution info
            distributions = {}
            for col in numeric_cols[:10]:  # Limit to first 10
                try:
                    from scipy import stats
                    data = df[col].dropna()
                    if len(data) > 0:
                        # Normality test
                        if len(data) >= 8:
                            stat, p_value = stats.normaltest(data)
                            distributions[col] = {
                                'skewness': float(data.skew()),
                                'kurtosis': float(data.kurtosis()),
                                'normality_pvalue': float(p_value),
                                'is_normal': p_value > 0.05,
                            }
                except Exception:
                    continue

            result = {
                'summary_statistics': summary_stats,
                'missing_values': missing_values,
                'correlations': correlations,
                'distributions': distributions,
                'row_count': len(df),
                'column_count': len(df.columns),
                'numeric_columns': list(numeric_cols),
            }

            # Cache for 30 minutes
            cache.set(cache_key, result, settings.CACHE_TIMEOUTS.get('eda_analysis', 1800))

            return Response(result)

        except Exception as e:
            return Response(
                {'error': f'EDA failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TimeSeriesDecompositionView(views.APIView):
    """Time series decomposition analysis."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from data.models import ProcessedDataset

        dataset_id = request.query_params.get('dataset_id')
        column = request.query_params.get('column', 'Total_Arrivals')
        period = int(request.query_params.get('period', 7))
        method = request.query_params.get('method', 'additive')

        if not dataset_id:
            return Response(
                {'error': 'dataset_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            dataset = ProcessedDataset.objects.get(pk=dataset_id)
        except ProcessedDataset.DoesNotExist:
            return Response(
                {'error': 'Dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            from statsmodels.tsa.seasonal import seasonal_decompose

            df = pd.read_parquet(dataset.parquet_file.path)

            if column not in df.columns:
                return Response(
                    {'error': f'Column {column} not found'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get date column
            date_col = 'Date' if 'Date' in df.columns else df.columns[0]
            df = df.sort_values(date_col)

            # Decompose
            series = df[column].dropna()
            result = seasonal_decompose(series, model=method, period=period)

            # Calculate strengths
            var_resid = np.var(result.resid.dropna())
            var_seasonal = np.var(result.seasonal.dropna())
            var_trend = np.var(result.trend.dropna())

            seasonal_strength = 1 - (var_resid / (var_resid + var_seasonal)) if (var_resid + var_seasonal) > 0 else 0
            trend_strength = 1 - (var_resid / (var_resid + var_trend)) if (var_resid + var_trend) > 0 else 0

            response_data = {
                'dates': df[date_col].astype(str).tolist(),
                'observed': series.tolist(),
                'trend': result.trend.fillna(0).tolist(),
                'seasonal': result.seasonal.fillna(0).tolist(),
                'residual': result.resid.fillna(0).tolist(),
                'seasonal_strength': round(seasonal_strength, 4),
                'trend_strength': round(trend_strength, 4),
                'period': period,
                'method': method,
            }

            return Response(response_data)

        except Exception as e:
            return Response(
                {'error': f'Decomposition failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CorrelationAnalysisView(views.APIView):
    """Feature correlation analysis."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from data.models import ProcessedDataset

        dataset_id = request.query_params.get('dataset_id')

        if not dataset_id:
            return Response(
                {'error': 'dataset_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            dataset = ProcessedDataset.objects.get(pk=dataset_id)
        except ProcessedDataset.DoesNotExist:
            return Response(
                {'error': 'Dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            df = pd.read_parquet(dataset.parquet_file.path)
            numeric_cols = df.select_dtypes(include=[np.number]).columns

            # Calculate correlation matrix
            corr_matrix = df[numeric_cols].corr()

            # Convert to list format for heatmap
            correlations = []
            for i, col1 in enumerate(numeric_cols):
                for j, col2 in enumerate(numeric_cols):
                    val = corr_matrix.loc[col1, col2]
                    if not pd.isna(val):
                        correlations.append({
                            'x': col1,
                            'y': col2,
                            'value': round(val, 4),
                        })

            # Get top correlations with target
            target_cols = [c for c in numeric_cols if 'Target' in c]
            top_correlations = []

            for target in target_cols[:1]:  # Just Target_1
                target_corr = corr_matrix[target].drop(target_cols, errors='ignore')
                target_corr = target_corr.abs().sort_values(ascending=False)
                top_correlations = [
                    {'feature': k, 'correlation': round(corr_matrix[target][k], 4)}
                    for k in target_corr.head(20).index
                ]

            return Response({
                'correlation_matrix': correlations,
                'columns': list(numeric_cols),
                'top_correlations': top_correlations,
            })

        except Exception as e:
            return Response(
                {'error': f'Correlation analysis failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FeatureImportanceAnalysisView(views.APIView):
    """Feature importance analysis."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from data.models import ProcessedDataset
        import xgboost as xgb

        dataset_id = request.data.get('dataset_id')
        target_column = request.data.get('target_column', 'Target_1')
        method = request.data.get('method', 'gradient_boosting')

        if not dataset_id:
            return Response(
                {'error': 'dataset_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            dataset = ProcessedDataset.objects.get(pk=dataset_id)
        except ProcessedDataset.DoesNotExist:
            return Response(
                {'error': 'Dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            df = pd.read_parquet(dataset.parquet_file.path)

            if target_column not in df.columns:
                return Response(
                    {'error': f'Target column {target_column} not found'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get feature columns
            feature_cols = [c for c in df.select_dtypes(include=[np.number]).columns
                          if not c.startswith('Target') and c != 'Date']

            X = df[feature_cols]
            y = df[target_column]

            # Remove NaN
            mask = ~(X.isna().any(axis=1) | y.isna())
            X = X[mask]
            y = y[mask]

            importance_scores = {}

            if method == 'gradient_boosting':
                model = xgb.XGBRegressor(n_estimators=100, max_depth=5, random_state=42)
                model.fit(X, y)
                importance_scores = dict(zip(feature_cols, model.feature_importances_.tolist()))

            elif method == 'correlation':
                corr = df[feature_cols + [target_column]].corr()[target_column]
                importance_scores = {k: abs(v) for k, v in corr.drop(target_column).items()}

            elif method == 'permutation':
                from sklearn.inspection import permutation_importance
                from sklearn.ensemble import RandomForestRegressor

                model = RandomForestRegressor(n_estimators=50, random_state=42)
                model.fit(X, y)
                result = permutation_importance(model, X, y, n_repeats=10, random_state=42)
                importance_scores = dict(zip(feature_cols, result.importances_mean.tolist()))

            # Sort by importance
            sorted_importance = sorted(
                importance_scores.items(),
                key=lambda x: x[1],
                reverse=True
            )

            # Save analysis
            FeatureImportanceAnalysis.objects.create(
                processed_dataset=dataset,
                created_by=request.user,
                target_column=target_column,
                method=method,
                importance_scores=importance_scores,
                selected_features=[k for k, v in sorted_importance[:20]],
            )

            return Response({
                'importance_scores': [
                    {'feature': k, 'importance': round(v, 6)}
                    for k, v in sorted_importance
                ],
                'method': method,
                'target_column': target_column,
            })

        except Exception as e:
            return Response(
                {'error': f'Feature importance analysis failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
