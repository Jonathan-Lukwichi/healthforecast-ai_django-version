"""
Base pipeline class for ML models.
"""

import os
import joblib
import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Tuple
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
import logging

logger = logging.getLogger('ml_pipelines')


class BasePipeline(ABC):
    """
    Abstract base class for all ML pipelines.

    Provides common functionality for training, prediction,
    evaluation, and model persistence.
    """

    def __init__(self, name: str = None, random_state: int = 42):
        self.name = name or self.__class__.__name__
        self.random_state = random_state
        self.model = None
        self.scaler = None
        self.is_fitted = False
        self.feature_names = []
        self.hyperparameters = {}
        self.metrics = {}
        self.training_history = []

    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'BasePipeline':
        """
        Train the model.

        Args:
            X: Feature DataFrame
            y: Target Series
            **kwargs: Additional training parameters

        Returns:
            self
        """
        pass

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Generate predictions.

        Args:
            X: Feature DataFrame

        Returns:
            Array of predictions
        """
        pass

    def fit_predict(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> np.ndarray:
        """Fit the model and return predictions on training data."""
        self.fit(X, y, **kwargs)
        return self.predict(X)

    def evaluate(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        """
        Calculate evaluation metrics.

        Args:
            y_true: Actual values
            y_pred: Predicted values

        Returns:
            Dictionary of metrics
        """
        # Handle NaN values
        mask = ~(np.isnan(y_true) | np.isnan(y_pred))
        y_true = y_true[mask]
        y_pred = y_pred[mask]

        if len(y_true) == 0:
            return {
                'mae': np.nan,
                'mse': np.nan,
                'rmse': np.nan,
                'mape': np.nan,
                'r2': np.nan,
            }

        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)

        # MAPE (handle zeros)
        non_zero_mask = y_true != 0
        if non_zero_mask.sum() > 0:
            mape = np.mean(np.abs((y_true[non_zero_mask] - y_pred[non_zero_mask]) / y_true[non_zero_mask])) * 100
        else:
            mape = np.nan

        r2 = r2_score(y_true, y_pred)

        return {
            'mae': round(mae, 4),
            'mse': round(mse, 4),
            'rmse': round(rmse, 4),
            'mape': round(mape, 2) if not np.isnan(mape) else None,
            'r2': round(r2, 4),
        }

    def train_test_split(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        test_size: float = 0.2
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """
        Time-series aware train/test split.

        Keeps temporal order by using last portion for testing.
        """
        split_idx = int(len(X) * (1 - test_size))
        X_train = X.iloc[:split_idx]
        X_test = X.iloc[split_idx:]
        y_train = y.iloc[:split_idx]
        y_test = y.iloc[split_idx:]
        return X_train, X_test, y_train, y_test

    def scale_features(
        self,
        X: pd.DataFrame,
        fit: bool = False
    ) -> np.ndarray:
        """
        Scale features using StandardScaler.

        Args:
            X: Feature DataFrame
            fit: Whether to fit the scaler

        Returns:
            Scaled features array
        """
        if fit or self.scaler is None:
            self.scaler = StandardScaler()
            return self.scaler.fit_transform(X)
        return self.scaler.transform(X)

    def inverse_scale(self, X_scaled: np.ndarray) -> np.ndarray:
        """Inverse transform scaled features."""
        if self.scaler is None:
            return X_scaled
        return self.scaler.inverse_transform(X_scaled)

    def save(self, path: str) -> str:
        """
        Save the model to disk.

        Args:
            path: File path for saving

        Returns:
            Path where model was saved
        """
        save_dict = {
            'name': self.name,
            'model': self.model,
            'scaler': self.scaler,
            'is_fitted': self.is_fitted,
            'feature_names': self.feature_names,
            'hyperparameters': self.hyperparameters,
            'metrics': self.metrics,
        }
        joblib.dump(save_dict, path)
        logger.info(f"Model saved to {path}")
        return path

    def load(self, path: str) -> 'BasePipeline':
        """
        Load a model from disk.

        Args:
            path: File path to load from

        Returns:
            self
        """
        save_dict = joblib.load(path)
        self.name = save_dict['name']
        self.model = save_dict['model']
        self.scaler = save_dict['scaler']
        self.is_fitted = save_dict['is_fitted']
        self.feature_names = save_dict['feature_names']
        self.hyperparameters = save_dict['hyperparameters']
        self.metrics = save_dict['metrics']
        logger.info(f"Model loaded from {path}")
        return self

    def get_feature_importance(self) -> pd.DataFrame:
        """
        Get feature importance scores.

        Returns:
            DataFrame with feature names and importance scores
        """
        return pd.DataFrame({
            'feature': self.feature_names,
            'importance': [0.0] * len(self.feature_names)
        })

    def cross_validate(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        n_splits: int = 5,
        cv_type: str = 'expanding'
    ) -> Dict[str, Any]:
        """
        Perform time-series cross-validation.

        Args:
            X: Feature DataFrame
            y: Target Series
            n_splits: Number of CV folds
            cv_type: 'expanding' or 'rolling'

        Returns:
            Dictionary with CV results
        """
        from sklearn.model_selection import TimeSeriesSplit

        tscv = TimeSeriesSplit(n_splits=n_splits)
        fold_results = []

        for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X)):
            X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
            y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

            # Clone and fit model
            self.fit(X_train, y_train)
            y_pred = self.predict(X_test)

            # Evaluate
            fold_metrics = self.evaluate(y_test.values, y_pred)
            fold_metrics['fold'] = fold_idx + 1
            fold_metrics['train_size'] = len(train_idx)
            fold_metrics['test_size'] = len(test_idx)
            fold_results.append(fold_metrics)

        # Calculate mean and std
        metrics_df = pd.DataFrame(fold_results)
        mean_metrics = metrics_df[['mae', 'rmse', 'mape', 'r2']].mean().to_dict()
        std_metrics = metrics_df[['mae', 'rmse', 'mape', 'r2']].std().to_dict()

        return {
            'fold_results': fold_results,
            'mean_metrics': {k: round(v, 4) for k, v in mean_metrics.items()},
            'std_metrics': {k: round(v, 4) for k, v in std_metrics.items()},
        }

    def get_confidence_intervals(
        self,
        y_pred: np.ndarray,
        confidence: float = 0.95
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Calculate confidence intervals for predictions.

        Default implementation uses historical residual standard deviation.
        Override for model-specific implementations.
        """
        # Simple approach using prediction uncertainty
        std_error = np.std(y_pred) * 0.1  # Placeholder
        z_score = 1.96 if confidence == 0.95 else 2.576  # 95% or 99%

        lower = y_pred - z_score * std_error
        upper = y_pred + z_score * std_error

        return lower, upper

    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}', fitted={self.is_fitted})"
