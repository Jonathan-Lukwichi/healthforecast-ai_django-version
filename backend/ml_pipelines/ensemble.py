"""
Ensemble and Stacking Pipelines for combining multiple models.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from sklearn.linear_model import Ridge
import logging

from .base import BasePipeline

logger = logging.getLogger('ml_pipelines')


class EnsemblePipeline(BasePipeline):
    """
    Ensemble Pipeline combining multiple models with weighted averaging.

    Features:
    - Combines predictions from multiple base models
    - Supports equal weighting or learned weights
    - Weight optimization via grid search or scipy.optimize
    """

    def __init__(
        self,
        name: str = None,
        base_pipelines: List[BasePipeline] = None,
        weights: List[float] = None,
        optimize_weights: bool = True,
        random_state: int = 42
    ):
        super().__init__(name, random_state)
        self.base_pipelines = base_pipelines or []
        self.weights = weights
        self.optimize_weights = optimize_weights

    def add_pipeline(self, pipeline: BasePipeline) -> 'EnsemblePipeline':
        """Add a base pipeline to the ensemble."""
        self.base_pipelines.append(pipeline)
        return self

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        fit_base_models: bool = True,
        **kwargs
    ) -> 'EnsemblePipeline':
        """
        Fit the ensemble.

        Args:
            X: Feature DataFrame
            y: Target Series
            fit_base_models: Whether to train base models

        Returns:
            self
        """
        logger.info("Fitting Ensemble model...")

        if len(self.base_pipelines) == 0:
            raise ValueError("No base pipelines added to ensemble")

        self.feature_names = X.columns.tolist()

        # Train base models if requested
        if fit_base_models:
            for i, pipeline in enumerate(self.base_pipelines):
                logger.info(f"Training base model {i+1}/{len(self.base_pipelines)}: {pipeline.name}")
                pipeline.fit(X, y, **kwargs)

        # Get base model predictions
        base_predictions = self._get_base_predictions(X)

        # Optimize weights if requested
        if self.optimize_weights:
            self.weights = self._optimize_weights(base_predictions, y.values)
        elif self.weights is None:
            # Equal weighting
            self.weights = [1.0 / len(self.base_pipelines)] * len(self.base_pipelines)

        self.is_fitted = True

        self.hyperparameters = {
            'n_models': len(self.base_pipelines),
            'model_names': [p.name for p in self.base_pipelines],
            'weights': self.weights,
            'optimize_weights': self.optimize_weights,
        }

        # Calculate ensemble metrics
        y_pred = self.predict(X)
        self.metrics = self.evaluate(y.values, y_pred)

        logger.info(f"Ensemble fitted with weights: {self.weights}")
        return self

    def _get_base_predictions(self, X: pd.DataFrame) -> np.ndarray:
        """Get predictions from all base models."""
        predictions = []
        for pipeline in self.base_pipelines:
            try:
                pred = pipeline.predict(X)
                # Handle different prediction formats
                if isinstance(pred, dict):
                    pred = list(pred.values())[0]
                predictions.append(pred)
            except Exception as e:
                logger.warning(f"Base model {pipeline.name} prediction failed: {e}")
                predictions.append(np.zeros(len(X)))

        return np.array(predictions).T  # Shape: (n_samples, n_models)

    def _optimize_weights(
        self,
        predictions: np.ndarray,
        y_true: np.ndarray
    ) -> List[float]:
        """
        Optimize ensemble weights to minimize MAE.

        Uses scipy.optimize with constraints:
        - weights sum to 1
        - weights are non-negative
        """
        from scipy.optimize import minimize

        n_models = predictions.shape[1]

        def objective(weights):
            weighted_pred = np.average(predictions, axis=1, weights=weights)
            return np.mean(np.abs(y_true - weighted_pred))

        # Constraints: sum to 1
        constraints = {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}
        # Bounds: 0 to 1
        bounds = [(0, 1)] * n_models
        # Initial guess: equal weights
        x0 = [1.0 / n_models] * n_models

        result = minimize(
            objective,
            x0,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints
        )

        return result.x.tolist()

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Generate weighted ensemble predictions.

        Args:
            X: Feature DataFrame

        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Ensemble must be fitted before prediction")

        predictions = self._get_base_predictions(X)
        weighted_pred = np.average(predictions, axis=1, weights=self.weights)

        return weighted_pred

    def get_model_contributions(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Get each base model's contribution to the ensemble prediction.
        """
        predictions = self._get_base_predictions(X)
        contributions = {}

        for i, pipeline in enumerate(self.base_pipelines):
            contributions[pipeline.name] = predictions[:, i] * self.weights[i]

        return pd.DataFrame(contributions)


class StackingPipeline(BasePipeline):
    """
    Stacking Pipeline with meta-learner.

    Features:
    - Base models: any combination of pipelines
    - Meta-learner: learns to combine base predictions
    - Cross-validation for base predictions (prevents leakage)
    """

    def __init__(
        self,
        name: str = None,
        base_pipelines: List[BasePipeline] = None,
        meta_learner: Any = None,
        use_cv_predictions: bool = True,
        cv_folds: int = 5,
        random_state: int = 42
    ):
        super().__init__(name, random_state)
        self.base_pipelines = base_pipelines or []
        self.meta_learner = meta_learner or Ridge(alpha=1.0)
        self.use_cv_predictions = use_cv_predictions
        self.cv_folds = cv_folds

    def add_pipeline(self, pipeline: BasePipeline) -> 'StackingPipeline':
        """Add a base pipeline to the stack."""
        self.base_pipelines.append(pipeline)
        return self

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        **kwargs
    ) -> 'StackingPipeline':
        """
        Fit the stacking ensemble.

        Args:
            X: Feature DataFrame
            y: Target Series

        Returns:
            self
        """
        logger.info("Fitting Stacking model...")

        if len(self.base_pipelines) == 0:
            raise ValueError("No base pipelines added")

        self.feature_names = X.columns.tolist()

        # Get base model predictions
        if self.use_cv_predictions:
            base_predictions = self._get_cv_predictions(X, y, **kwargs)
        else:
            # Train base models and get predictions
            base_predictions = []
            for pipeline in self.base_pipelines:
                pipeline.fit(X, y, **kwargs)
                pred = pipeline.predict(X)
                if isinstance(pred, dict):
                    pred = list(pred.values())[0]
                base_predictions.append(pred)
            base_predictions = np.array(base_predictions).T

        # Train meta-learner
        self.meta_learner.fit(base_predictions, y.values)

        # Retrain base models on full data (if using CV)
        if self.use_cv_predictions:
            for pipeline in self.base_pipelines:
                pipeline.fit(X, y, **kwargs)

        self.is_fitted = True

        self.hyperparameters = {
            'n_base_models': len(self.base_pipelines),
            'model_names': [p.name for p in self.base_pipelines],
            'meta_learner': type(self.meta_learner).__name__,
            'use_cv_predictions': self.use_cv_predictions,
            'cv_folds': self.cv_folds,
        }

        # Calculate metrics
        y_pred = self.predict(X)
        self.metrics = self.evaluate(y.values, y_pred)

        logger.info("Stacking model fitted")
        return self

    def _get_cv_predictions(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        **kwargs
    ) -> np.ndarray:
        """
        Get out-of-fold predictions from base models.

        This prevents data leakage in the meta-learner.
        """
        from sklearn.model_selection import TimeSeriesSplit

        n_samples = len(X)
        n_models = len(self.base_pipelines)
        cv_predictions = np.zeros((n_samples, n_models))

        tscv = TimeSeriesSplit(n_splits=self.cv_folds)

        for fold_idx, (train_idx, val_idx) in enumerate(tscv.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train = y.iloc[train_idx]

            for model_idx, pipeline in enumerate(self.base_pipelines):
                # Clone and fit on train fold
                pipeline.fit(X_train, y_train, **kwargs)

                # Predict on validation fold
                pred = pipeline.predict(X_val)
                if isinstance(pred, dict):
                    pred = list(pred.values())[0]

                cv_predictions[val_idx, model_idx] = pred

        return cv_predictions

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Generate stacked predictions.

        Args:
            X: Feature DataFrame

        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Stacking model must be fitted before prediction")

        # Get base model predictions
        base_predictions = []
        for pipeline in self.base_pipelines:
            pred = pipeline.predict(X)
            if isinstance(pred, dict):
                pred = list(pred.values())[0]
            base_predictions.append(pred)

        base_predictions = np.array(base_predictions).T

        # Meta-learner prediction
        return self.meta_learner.predict(base_predictions)

    def get_meta_learner_coefficients(self) -> Dict[str, float]:
        """Get meta-learner coefficients for each base model."""
        if hasattr(self.meta_learner, 'coef_'):
            return {
                pipeline.name: coef
                for pipeline, coef in zip(
                    self.base_pipelines,
                    self.meta_learner.coef_
                )
            }
        return {}
