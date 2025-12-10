"""
Multi-Target Pipeline for forecasting multiple clinical categories.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from sklearn.multioutput import MultiOutputRegressor
import logging

from .base import BasePipeline
from .xgboost import XGBoostPipeline

logger = logging.getLogger('ml_pipelines')


# Clinical categories mapping
CLINICAL_CATEGORIES = {
    "RESPIRATORY": ["asthma", "pneumonia", "shortness_of_breath"],
    "CARDIAC": ["chest_pain", "arrhythmia", "hypertensive_emergency"],
    "TRAUMA": ["fracture", "laceration", "burn", "fall_injury"],
    "GASTROINTESTINAL": ["abdominal_pain", "vomiting", "diarrhea"],
    "INFECTIOUS": ["flu_symptoms", "fever", "viral_infection"],
    "NEUROLOGICAL": ["headache", "dizziness"],
    "OTHER": ["allergic_reaction", "mental_health"],
}


class MultiTargetPipeline(BasePipeline):
    """
    Multi-Target Pipeline for forecasting all clinical categories.

    Approaches:
    1. Separate models per category
    2. Multi-output regression (shared features)
    3. Probability-based distribution
    """

    def __init__(
        self,
        name: str = None,
        base_pipeline_class: type = None,
        approach: str = 'separate',
        categories: List[str] = None,
        random_state: int = 42
    ):
        """
        Initialize Multi-Target Pipeline.

        Args:
            name: Pipeline name
            base_pipeline_class: Class of base model to use
            approach: 'separate', 'multi_output', or 'distribution'
            categories: List of categories to forecast
            random_state: Random seed
        """
        super().__init__(name, random_state)
        self.base_pipeline_class = base_pipeline_class or XGBoostPipeline
        self.approach = approach
        self.categories = categories or list(CLINICAL_CATEGORIES.keys())
        self.category_models = {}
        self.multi_output_model = None
        self.distribution_ratios = {}

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.DataFrame,  # DataFrame with category columns
        total_column: str = 'Total_Arrivals',
        **kwargs
    ) -> 'MultiTargetPipeline':
        """
        Fit the multi-target model.

        Args:
            X: Feature DataFrame
            y: Target DataFrame with category columns
            total_column: Column name for total arrivals

        Returns:
            self
        """
        logger.info(f"Fitting Multi-Target model with approach: {self.approach}")

        self.feature_names = X.columns.tolist()

        if self.approach == 'separate':
            self._fit_separate_models(X, y, **kwargs)
        elif self.approach == 'multi_output':
            self._fit_multi_output(X, y, **kwargs)
        elif self.approach == 'distribution':
            self._fit_distribution(X, y, total_column, **kwargs)
        else:
            raise ValueError(f"Unknown approach: {self.approach}")

        self.is_fitted = True

        self.hyperparameters = {
            'approach': self.approach,
            'categories': self.categories,
            'base_model': self.base_pipeline_class.__name__,
        }

        logger.info(f"Multi-Target model fitted for {len(self.categories)} categories")
        return self

    def _fit_separate_models(
        self,
        X: pd.DataFrame,
        y: pd.DataFrame,
        **kwargs
    ):
        """Train separate model for each category."""
        for category in self.categories:
            if category in y.columns:
                logger.debug(f"Training model for {category}")

                model = self.base_pipeline_class(
                    name=f"{self.name}_{category}",
                    random_state=self.random_state
                )
                model.fit(X, y[category], **kwargs)
                self.category_models[category] = model

    def _fit_multi_output(
        self,
        X: pd.DataFrame,
        y: pd.DataFrame,
        **kwargs
    ):
        """Train multi-output regression model."""
        import xgboost as xgb

        # Get target columns
        target_cols = [c for c in self.categories if c in y.columns]
        y_multi = y[target_cols].values

        # Remove rows with NaN
        mask = ~np.any(np.isnan(y_multi), axis=1)
        X_clean = X[mask]
        y_clean = y_multi[mask]

        # Create multi-output model
        base_model = xgb.XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            random_state=self.random_state
        )
        self.multi_output_model = MultiOutputRegressor(base_model)
        self.multi_output_model.fit(X_clean, y_clean)

        self.target_columns = target_cols

    def _fit_distribution(
        self,
        X: pd.DataFrame,
        y: pd.DataFrame,
        total_column: str,
        **kwargs
    ):
        """
        Train model for total and learn distribution ratios.

        Forecasts total arrivals, then distributes by historical percentages.
        """
        # Calculate historical ratios
        for category in self.categories:
            if category in y.columns and total_column in y.columns:
                ratio = y[category].sum() / y[total_column].sum()
                self.distribution_ratios[category] = ratio

        # Train model for total
        if total_column in y.columns:
            self.total_model = self.base_pipeline_class(
                name=f"{self.name}_total",
                random_state=self.random_state
            )
            self.total_model.fit(X, y[total_column], **kwargs)

    def predict(
        self,
        X: pd.DataFrame,
        return_total: bool = True
    ) -> Dict[str, np.ndarray]:
        """
        Generate predictions for all categories.

        Args:
            X: Feature DataFrame
            return_total: Whether to include total prediction

        Returns:
            Dictionary with predictions per category
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        predictions = {}

        if self.approach == 'separate':
            for category, model in self.category_models.items():
                predictions[category] = model.predict(X)

            if return_total:
                predictions['total'] = sum(predictions.values())

        elif self.approach == 'multi_output':
            y_pred = self.multi_output_model.predict(X)
            for i, category in enumerate(self.target_columns):
                predictions[category] = y_pred[:, i]

            if return_total:
                predictions['total'] = y_pred.sum(axis=1)

        elif self.approach == 'distribution':
            total_pred = self.total_model.predict(X)
            predictions['total'] = total_pred

            for category, ratio in self.distribution_ratios.items():
                predictions[category] = total_pred * ratio

        return predictions

    def predict_horizon(
        self,
        X: pd.DataFrame,
        horizon: int = 1
    ) -> Dict[str, np.ndarray]:
        """
        Predict for a specific horizon.

        Args:
            X: Feature DataFrame
            horizon: Forecast horizon

        Returns:
            Dictionary with predictions per category
        """
        return self.predict(X)

    def get_category_metrics(
        self,
        y_true: pd.DataFrame,
        y_pred: Dict[str, np.ndarray]
    ) -> Dict[str, Dict[str, float]]:
        """
        Calculate metrics for each category.

        Args:
            y_true: Actual values DataFrame
            y_pred: Predicted values dictionary

        Returns:
            Dictionary with metrics per category
        """
        category_metrics = {}

        for category in self.categories:
            if category in y_true.columns and category in y_pred:
                metrics = self.evaluate(
                    y_true[category].values,
                    y_pred[category]
                )
                category_metrics[category] = metrics

        return category_metrics

    def get_aggregated_metrics(
        self,
        y_true: pd.DataFrame,
        y_pred: Dict[str, np.ndarray]
    ) -> Dict[str, float]:
        """
        Calculate aggregated metrics across all categories.
        """
        all_true = []
        all_pred = []

        for category in self.categories:
            if category in y_true.columns and category in y_pred:
                all_true.extend(y_true[category].values)
                all_pred.extend(y_pred[category])

        return self.evaluate(np.array(all_true), np.array(all_pred))

    def get_feature_importance_by_category(self) -> Dict[str, pd.DataFrame]:
        """
        Get feature importance for each category model.
        """
        importance_by_category = {}

        if self.approach == 'separate':
            for category, model in self.category_models.items():
                if hasattr(model, 'get_feature_importance'):
                    importance_by_category[category] = model.get_feature_importance()

        return importance_by_category

    def get_aggregated_feature_importance(self) -> pd.DataFrame:
        """
        Get aggregated feature importance across all categories.
        """
        importance_dfs = []

        for category, df in self.get_feature_importance_by_category().items():
            df = df.copy()
            df['category'] = category
            importance_dfs.append(df)

        if not importance_dfs:
            return pd.DataFrame()

        all_importance = pd.concat(importance_dfs)

        # Aggregate by feature
        aggregated = all_importance.groupby('feature')['importance'].mean()
        return aggregated.sort_values(ascending=False).reset_index()
