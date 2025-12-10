"""
Celery tasks for ML model training.
Falls back to synchronous execution when Celery is not available.
"""

import os
import time
import traceback
import pandas as pd
import numpy as np
from datetime import datetime
from django.conf import settings
from django.core.files.base import ContentFile

import logging

logger = logging.getLogger('ml_pipelines')

# Try to import Celery, fall back to no-op decorator if unavailable
try:
    from celery import shared_task
    CELERY_AVAILABLE = True
except ImportError:
    CELERY_AVAILABLE = False

    def shared_task(func=None, bind=False, **kwargs):
        """Fallback decorator when Celery is not available."""
        def decorator(f):
            class FakeRequest:
                id = 'sync-task'

            class SyncTask:
                request = FakeRequest()

                def __init__(self, func):
                    self.func = func

                def __call__(self, *args, **kw):
                    return self.func(self, *args, **kw)

                def update_state(self, state, meta):
                    pass  # No-op in sync mode

                def delay(self, *args, **kw):
                    return self(*args, **kw)

            if bind:
                return SyncTask(f)
            return f

        if func is not None:
            return decorator(func)
        return decorator


@shared_task(bind=True)
def train_model_task(self, config: dict):
    """
    Async model training task.

    Args:
        config: Training configuration including:
            - trained_model_id: ID of TrainedModel record
            - dataset_id: ID of ProcessedDataset
            - model_type: Type of model to train
            - target_column: Target column name
            - feature_columns: List of feature column names
            - horizons: List of forecast horizons
            - hyperparameters: Model hyperparameters
            - train_test_split: Train/test split ratio

    Updates progress via:
        self.update_state(state='PROGRESS', meta={'progress': 50})
    """
    from models.models import TrainedModel
    from data.models import ProcessedDataset
    from tasks.models import TaskLog

    trained_model_id = config['trained_model_id']
    start_time = time.time()

    try:
        # Get model record
        trained_model = TrainedModel.objects.get(pk=trained_model_id)
        trained_model.status = 'training'
        trained_model.celery_task_id = self.request.id
        trained_model.save()

        # Update task log
        task_log, _ = TaskLog.objects.update_or_create(
            task_id=self.request.id,
            defaults={
                'task_type': 'model_training',
                'name': f"Training {trained_model.name}",
                'status': 'started',
                'input_params': config,
                'related_model_id': trained_model_id,
                'related_model_type': 'TrainedModel',
                'started_at': datetime.now(),
            }
        )

        # Load dataset
        self.update_state(state='PROGRESS', meta={'progress': 10, 'message': 'Loading dataset...'})
        trained_model.training_progress = 10
        trained_model.training_log = 'Loading dataset...\n'
        trained_model.save()

        dataset = ProcessedDataset.objects.get(pk=config['dataset_id'])
        df = pd.read_parquet(dataset.parquet_file.path)

        # Prepare features and target
        self.update_state(state='PROGRESS', meta={'progress': 20, 'message': 'Preparing data...'})
        trained_model.training_progress = 20
        trained_model.training_log += 'Preparing data...\n'
        trained_model.save()

        feature_columns = config.get('feature_columns', dataset.feature_columns)
        target_column = config.get('target_column', 'Target_1')
        horizons = config.get('horizons', [1])

        X = df[feature_columns]
        y = df[target_column] if target_column in df.columns else df['Target_1']

        # Train/test split
        split_ratio = config.get('train_test_split', 0.8)
        split_idx = int(len(X) * split_ratio)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        trained_model.training_samples = len(X_train)
        trained_model.test_samples = len(X_test)

        # Create and train model
        self.update_state(state='PROGRESS', meta={'progress': 30, 'message': 'Training model...'})
        trained_model.training_progress = 30
        trained_model.training_log += f'Training {config["model_type"]} model...\n'
        trained_model.save()

        pipeline = _create_pipeline(config['model_type'], config.get('hyperparameters', {}))

        # Train with progress updates
        if config['model_type'] in ['xgboost']:
            # Train for multiple horizons if specified
            if len(horizons) > 1:
                y_multi = df[[f'Target_{h}' for h in horizons if f'Target_{h}' in df.columns]]
                pipeline.fit(X_train, y_multi, horizons=horizons)
            else:
                pipeline.fit(X_train, y_train, horizons=horizons)
        else:
            pipeline.fit(X_train, y_train)

        self.update_state(state='PROGRESS', meta={'progress': 70, 'message': 'Evaluating model...'})
        trained_model.training_progress = 70
        trained_model.training_log += 'Evaluating model...\n'
        trained_model.save()

        # Evaluate
        y_pred = pipeline.predict(X_test)
        if isinstance(y_pred, dict):
            y_pred = list(y_pred.values())[0]

        metrics = pipeline.evaluate(y_test.values, y_pred)

        # Calculate per-horizon metrics
        horizon_results = {}
        if config['model_type'] == 'xgboost' and hasattr(pipeline, 'models'):
            for h in horizons:
                target_col = f'Target_{h}'
                if target_col in df.columns and h in pipeline.models:
                    y_h_test = df[target_col].iloc[split_idx:]
                    y_h_pred = pipeline.predict(X_test, horizon=h)
                    horizon_results[h] = pipeline.evaluate(y_h_test.values, y_h_pred)

        # Get feature importance
        self.update_state(state='PROGRESS', meta={'progress': 80, 'message': 'Calculating feature importance...'})
        trained_model.training_progress = 80
        trained_model.training_log += 'Calculating feature importance...\n'
        trained_model.save()

        feature_importance = {}
        if hasattr(pipeline, 'get_feature_importance'):
            importance_df = pipeline.get_feature_importance()
            feature_importance = dict(zip(
                importance_df['feature'].tolist(),
                importance_df['importance'].tolist()
            ))

        # Save model file
        self.update_state(state='PROGRESS', meta={'progress': 90, 'message': 'Saving model...'})
        trained_model.training_progress = 90
        trained_model.training_log += 'Saving model...\n'
        trained_model.save()

        model_filename = f"{trained_model.name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.joblib"
        model_dir = os.path.join(settings.MEDIA_ROOT, 'trained_models', config['model_type'])
        os.makedirs(model_dir, exist_ok=True)
        model_path = os.path.join(model_dir, model_filename)

        pipeline.save(model_path)

        with open(model_path, 'rb') as f:
            trained_model.model_file.save(model_filename, ContentFile(f.read()))

        trained_model.file_size = os.path.getsize(model_path)

        # Update model record
        training_time = time.time() - start_time
        trained_model.status = 'completed'
        trained_model.training_progress = 100
        trained_model.metrics = metrics
        trained_model.horizon_results = horizon_results
        trained_model.feature_importance = feature_importance
        trained_model.hyperparameters = config.get('hyperparameters', {})
        trained_model.training_time_seconds = training_time
        trained_model.training_log += f'Training completed in {training_time:.2f}s\n'
        trained_model.feature_columns = feature_columns
        trained_model.save()

        # Update task log
        task_log.status = 'success'
        task_log.progress = 100
        task_log.completed_at = datetime.now()
        task_log.duration_seconds = training_time
        task_log.result = {
            'metrics': metrics,
            'horizon_results': horizon_results,
        }
        task_log.save()

        # Clean up temp file
        if os.path.exists(model_path):
            os.remove(model_path)

        logger.info(f"Model training completed: {trained_model.name}")

        return {
            'status': 'completed',
            'trained_model_id': trained_model_id,
            'metrics': metrics,
            'training_time': training_time,
        }

    except Exception as e:
        logger.error(f"Model training failed: {e}")
        logger.error(traceback.format_exc())

        # Update model record
        try:
            trained_model = TrainedModel.objects.get(pk=trained_model_id)
            trained_model.status = 'failed'
            trained_model.error_message = str(e)
            trained_model.training_log += f'ERROR: {str(e)}\n'
            trained_model.save()
        except Exception:
            pass

        # Update task log
        try:
            TaskLog.objects.filter(task_id=self.request.id).update(
                status='failure',
                error_traceback=traceback.format_exc(),
                completed_at=datetime.now(),
            )
        except Exception:
            pass

        raise


def _create_pipeline(model_type: str, hyperparameters: dict):
    """Create ML pipeline based on model type."""
    from ml_pipelines import (
        ARIMAPipeline,
        SARIMAXPipeline,
        XGBoostPipeline,
        LSTMPipeline,
        ANNPipeline,
        EnsemblePipeline,
    )

    pipelines = {
        'arima': ARIMAPipeline,
        'sarimax': SARIMAXPipeline,
        'xgboost': XGBoostPipeline,
        'lstm': LSTMPipeline,
        'ann': ANNPipeline,
        'ensemble': EnsemblePipeline,
    }

    if model_type not in pipelines:
        raise ValueError(f"Unknown model type: {model_type}")

    pipeline_class = pipelines[model_type]

    # Handle different parameter formats
    if model_type == 'xgboost':
        return pipeline_class(params=hyperparameters)
    elif model_type in ['lstm', 'ann']:
        return pipeline_class(config=hyperparameters)
    elif model_type in ['arima', 'sarimax']:
        order = hyperparameters.get('order')
        return pipeline_class(order=order)
    else:
        return pipeline_class()


@shared_task(bind=True)
def generate_forecast_task(self, model_id: int, horizons: list, include_categories: bool = True):
    """
    Generate forecasts for specified horizons.

    Args:
        model_id: ID of TrainedModel to use
        horizons: List of forecast horizons [1, 2, 3, 4, 5, 6, 7]
        include_categories: Whether to include category breakdown
    """
    from models.models import TrainedModel
    from forecast.models import Forecast, ForecastBatch
    from data.models import ProcessedDataset

    try:
        trained_model = TrainedModel.objects.get(pk=model_id)

        if trained_model.status != 'completed':
            raise ValueError("Model is not trained")

        # Load dataset for feature generation
        dataset = trained_model.dataset
        df = pd.read_parquet(dataset.parquet_file.path)

        # Get latest features (last row)
        feature_columns = trained_model.feature_columns
        X_latest = df[feature_columns].tail(1)

        # Load model
        pipeline = _create_pipeline(trained_model.model_type, trained_model.hyperparameters)
        pipeline.load(trained_model.model_file.path)

        # Generate forecasts
        forecasts = []
        base_date = df['Date'].max() if 'Date' in df.columns else datetime.now().date()

        for horizon in horizons:
            # Predict
            if hasattr(pipeline, 'predict_all_horizons'):
                predictions = pipeline.predict_all_horizons(X_latest)
                if horizon in predictions:
                    total_pred = float(predictions[horizon][0])
                else:
                    total_pred = float(pipeline.predict(X_latest)[0])
            else:
                total_pred = float(pipeline.predict(X_latest)[0])

            # Calculate forecast date
            forecast_date = pd.Timestamp(base_date) + pd.Timedelta(days=horizon)

            # Get confidence intervals
            lower, upper = None, None
            if hasattr(pipeline, 'get_forecast_with_ci'):
                ci_df = pipeline.get_forecast_with_ci(steps=horizon)
                if len(ci_df) >= horizon:
                    lower = float(ci_df['lower'].iloc[horizon - 1])
                    upper = float(ci_df['upper'].iloc[horizon - 1])

            # Create forecast record
            forecast = Forecast.objects.create(
                model=trained_model,
                forecast_date=forecast_date.date(),
                horizon=horizon,
                total_arrivals=total_pred,
                confidence_lower=lower,
                confidence_upper=upper,
                category_breakdown={},  # Could be populated from multi-target model
            )
            forecasts.append(forecast)

        # Create batch
        batch = ForecastBatch.objects.create(
            model=trained_model,
            horizons=horizons,
            status='completed',
        )
        batch.forecasts.set(forecasts)

        logger.info(f"Generated {len(forecasts)} forecasts for model {trained_model.name}")

        return {
            'status': 'completed',
            'batch_id': batch.id,
            'forecast_count': len(forecasts),
        }

    except Exception as e:
        logger.error(f"Forecast generation failed: {e}")
        raise


@shared_task(bind=True)
def backtest_model_task(self, model_id: int, cv_folds: int = 5, cv_type: str = 'expanding'):
    """
    Run time-series cross-validation for backtesting.

    Args:
        model_id: ID of TrainedModel
        cv_folds: Number of CV folds
        cv_type: 'expanding' or 'rolling'
    """
    from models.models import TrainedModel, CrossValidationResult

    try:
        trained_model = TrainedModel.objects.get(pk=model_id)
        dataset = trained_model.dataset
        df = pd.read_parquet(dataset.parquet_file.path)

        feature_columns = trained_model.feature_columns
        target_column = trained_model.target_column

        X = df[feature_columns]
        y = df[target_column]

        # Create pipeline
        pipeline = _create_pipeline(trained_model.model_type, trained_model.hyperparameters)

        # Run cross-validation
        cv_results = pipeline.cross_validate(X, y, n_splits=cv_folds, cv_type=cv_type)

        # Save results
        cv_result = CrossValidationResult.objects.create(
            model=trained_model,
            cv_type=cv_type,
            n_folds=cv_folds,
            fold_results=cv_results['fold_results'],
            mean_metrics=cv_results['mean_metrics'],
            std_metrics=cv_results['std_metrics'],
        )

        logger.info(f"Backtesting completed for model {trained_model.name}")

        return {
            'status': 'completed',
            'cv_result_id': cv_result.id,
            'mean_metrics': cv_results['mean_metrics'],
        }

    except Exception as e:
        logger.error(f"Backtesting failed: {e}")
        raise
