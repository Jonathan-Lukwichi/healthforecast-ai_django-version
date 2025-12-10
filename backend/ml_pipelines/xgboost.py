"""
XGBoost Pipeline for gradient boosting forecasting.
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, List, Any
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit
import logging

from .base import BasePipeline

logger = logging.getLogger('ml_pipelines')


class XGBoostPipeline(BasePipeline):
    """
    XGBoost Gradient Boosting Pipeline.

    Features:
    - Multi-horizon forecasting (separate model per horizon or multi-output)
    - Hyperparameter tuning with Optuna
    - Feature importance extraction
    - Early stopping support
    """

    DEFAULT_PARAMS = {
        'n_estimators': 500,
        'max_depth': 6,
        'learning_rate': 0.05,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'min_child_weight': 1,
        'gamma': 0,
        'reg_alpha': 0,
        'reg_lambda': 1,
        'objective': 'reg:squarederror',
        'n_jobs': -1,
        'random_state': 42,
    }

    def __init__(
        self,
        name: str = None,
        params: Dict = None,
        multi_output: bool = False,
        random_state: int = 42
    ):
        super().__init__(name, random_state)
        self.params = {**self.DEFAULT_PARAMS, **(params or {})}
        self.params['random_state'] = random_state
        self.multi_output = multi_output
        self.models = {}  # Dictionary of horizon -> model
        self.early_stopping_rounds = 50

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        horizons: List[int] = None,
        early_stopping: bool = True,
        validation_split: float = 0.2,
        **kwargs
    ) -> 'XGBoostPipeline':
        """
        Fit XGBoost model(s).

        Args:
            X: Feature DataFrame
            y: Target Series (or DataFrame for multi-horizon)
            horizons: List of forecast horizons
            early_stopping: Whether to use early stopping
            validation_split: Proportion for validation

        Returns:
            self
        """
        logger.info("Fitting XGBoost model...")

        self.feature_names = X.columns.tolist()
        horizons = horizons or [1]

        # Prepare validation set
        split_idx = int(len(X) * (1 - validation_split))
        X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]

        # Handle single or multiple targets
        if isinstance(y, pd.DataFrame):
            # Multi-target case
            for horizon in horizons:
                target_col = f'Target_{horizon}'
                if target_col in y.columns:
                    y_h = y[target_col]
                    y_train, y_val = y_h.iloc[:split_idx], y_h.iloc[split_idx:]
                    self._fit_single_horizon(
                        X_train, y_train, X_val, y_val,
                        horizon, early_stopping
                    )
        else:
            # Single target
            y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
            self._fit_single_horizon(
                X_train, y_train, X_val, y_val,
                horizons[0], early_stopping
            )

        self.is_fitted = True
        self.hyperparameters = {
            'params': self.params,
            'horizons': horizons,
            'multi_output': self.multi_output,
        }

        # Calculate overall metrics using first model
        if self.models:
            first_horizon = list(self.models.keys())[0]
            y_pred = self.models[first_horizon].predict(X.values)
            if isinstance(y, pd.DataFrame):
                y_actual = y[f'Target_{first_horizon}'].values
            else:
                y_actual = y.values
            self.metrics = self.evaluate(y_actual, y_pred)

        logger.info(f"XGBoost fitted for horizons: {list(self.models.keys())}")
        return self

    def _fit_single_horizon(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
        horizon: int,
        early_stopping: bool
    ):
        """Fit a single XGBoost model for one horizon."""
        # Remove NaN values
        train_mask = ~(y_train.isna())
        val_mask = ~(y_val.isna())

        X_train_clean = X_train[train_mask]
        y_train_clean = y_train[train_mask]
        X_val_clean = X_val[val_mask]
        y_val_clean = y_val[val_mask]

        if len(X_train_clean) == 0:
            logger.warning(f"No valid training data for horizon {horizon}")
            return

        model = xgb.XGBRegressor(**self.params)

        eval_set = [(X_val_clean, y_val_clean)] if len(X_val_clean) > 0 else None

        fit_params = {}
        if early_stopping and eval_set:
            fit_params['eval_set'] = eval_set
            fit_params['verbose'] = False

        model.fit(X_train_clean, y_train_clean, **fit_params)
        self.models[horizon] = model

        logger.debug(f"Horizon {horizon}: trained on {len(X_train_clean)} samples")

    def predict(
        self,
        X: pd.DataFrame,
        horizon: int = None
    ) -> np.ndarray:
        """
        Generate predictions.

        Args:
            X: Feature DataFrame
            horizon: Specific horizon to predict (None = all)

        Returns:
            Array of predictions (or dict if multiple horizons)
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        if horizon is not None:
            if horizon in self.models:
                return self.models[horizon].predict(X.values)
            else:
                raise ValueError(f"No model trained for horizon {horizon}")

        # Return predictions for all horizons
        predictions = {}
        for h, model in self.models.items():
            predictions[h] = model.predict(X.values)

        if len(predictions) == 1:
            return list(predictions.values())[0]
        return predictions

    def predict_all_horizons(self, X: pd.DataFrame) -> Dict[int, np.ndarray]:
        """Get predictions for all trained horizons."""
        return {h: m.predict(X.values) for h, m in self.models.items()}

    def get_feature_importance(
        self,
        importance_type: str = 'gain',
        horizon: int = None
    ) -> pd.DataFrame:
        """
        Get feature importance scores.

        Args:
            importance_type: 'gain', 'weight', or 'cover'
            horizon: Specific horizon (None = aggregate)

        Returns:
            DataFrame with feature names and importance scores
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted first")

        if horizon is not None and horizon in self.models:
            model = self.models[horizon]
            importance = model.feature_importances_
        else:
            # Average across all horizons
            all_importance = []
            for model in self.models.values():
                all_importance.append(model.feature_importances_)
            importance = np.mean(all_importance, axis=0)

        importance_df = pd.DataFrame({
            'feature': self.feature_names,
            'importance': importance
        }).sort_values('importance', ascending=False)

        return importance_df

    def tune_hyperparameters(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        n_trials: int = 50,
        cv_folds: int = 5
    ) -> Dict[str, Any]:
        """
        Tune hyperparameters using Optuna.

        Args:
            X: Feature DataFrame
            y: Target Series
            n_trials: Number of optimization trials
            cv_folds: Number of cross-validation folds

        Returns:
            Best parameters and score
        """
        try:
            import optuna
            from optuna.samplers import TPESampler
        except ImportError:
            logger.warning("Optuna not installed. Using default parameters.")
            return self.params

        def objective(trial):
            params = {
                'n_estimators': trial.suggest_int('n_estimators', 100, 1000),
                'max_depth': trial.suggest_int('max_depth', 3, 10),
                'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.3, log=True),
                'subsample': trial.suggest_float('subsample', 0.6, 1.0),
                'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
                'min_child_weight': trial.suggest_int('min_child_weight', 1, 10),
                'gamma': trial.suggest_float('gamma', 0, 1),
                'reg_alpha': trial.suggest_float('reg_alpha', 0, 1),
                'reg_lambda': trial.suggest_float('reg_lambda', 0, 1),
            }

            tscv = TimeSeriesSplit(n_splits=cv_folds)
            scores = []

            for train_idx, val_idx in tscv.split(X):
                X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
                y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

                model = xgb.XGBRegressor(**{**self.params, **params})
                model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
                y_pred = model.predict(X_val)

                mae = np.mean(np.abs(y_val - y_pred))
                scores.append(mae)

            return np.mean(scores)

        sampler = TPESampler(seed=self.random_state)
        study = optuna.create_study(direction='minimize', sampler=sampler)
        study.optimize(objective, n_trials=n_trials, show_progress_bar=True)

        best_params = {**self.params, **study.best_params}
        self.params = best_params
        self.hyperparameters['tuned_params'] = study.best_params
        self.hyperparameters['best_score'] = study.best_value

        logger.info(f"Best parameters found: {study.best_params}")
        logger.info(f"Best CV score (MAE): {study.best_value:.4f}")

        return {
            'best_params': best_params,
            'best_score': study.best_value,
            'n_trials': n_trials,
        }

    def get_horizon_metrics(self) -> Dict[int, Dict[str, float]]:
        """Get metrics for each horizon."""
        return {h: {} for h in self.models.keys()}
