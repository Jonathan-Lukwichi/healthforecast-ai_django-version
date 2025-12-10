"""
SARIMAX Pipeline for seasonal time series forecasting with exogenous variables.
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple, Any, List
from statsmodels.tsa.statespace.sarimax import SARIMAX
import warnings
import logging

from .base import BasePipeline

logger = logging.getLogger('ml_pipelines')
warnings.filterwarnings('ignore')


class SARIMAXPipeline(BasePipeline):
    """
    SARIMAX (Seasonal ARIMA with eXogenous variables) Pipeline.

    Features:
    - Supports seasonal patterns (weekly, monthly, etc.)
    - Incorporates exogenous variables (weather, calendar)
    - Auto parameter selection or manual override
    - Confidence intervals for forecasts
    """

    def __init__(
        self,
        name: str = None,
        order: Tuple[int, int, int] = (1, 1, 1),
        seasonal_order: Tuple[int, int, int, int] = (1, 1, 1, 7),
        auto: bool = False,
        random_state: int = 42
    ):
        super().__init__(name, random_state)
        self.order = order
        self.seasonal_order = seasonal_order
        self.auto = auto
        self.model_results = None
        self.exog_columns = None
        self.aic = None
        self.bic = None

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        order: Tuple[int, int, int] = None,
        seasonal_order: Tuple[int, int, int, int] = None,
        exog_columns: List[str] = None,
        **kwargs
    ) -> 'SARIMAXPipeline':
        """
        Fit the SARIMAX model.

        Args:
            X: Feature DataFrame (exogenous variables)
            y: Target time series
            order: (p, d, q) ARIMA parameters
            seasonal_order: (P, D, Q, s) seasonal parameters
            exog_columns: Columns to use as exogenous variables

        Returns:
            self
        """
        logger.info("Fitting SARIMAX model...")

        if order is not None:
            self.order = order
        if seasonal_order is not None:
            self.seasonal_order = seasonal_order

        # Prepare exogenous variables
        exog = None
        if X is not None and len(X.columns) > 0:
            if exog_columns:
                self.exog_columns = [c for c in exog_columns if c in X.columns]
            else:
                # Use all numeric columns as exog
                self.exog_columns = X.select_dtypes(include=[np.number]).columns.tolist()

            if self.exog_columns:
                exog = X[self.exog_columns].values
                self.feature_names = self.exog_columns
                logger.info(f"Using exogenous variables: {self.exog_columns}")

        # Auto-select parameters if requested
        if self.auto:
            self.order, self.seasonal_order = self._auto_sarimax(y, exog)

        # Fit the model
        try:
            model = SARIMAX(
                y,
                exog=exog,
                order=self.order,
                seasonal_order=self.seasonal_order,
                enforce_stationarity=False,
                enforce_invertibility=False
            )
            self.model_results = model.fit(disp=False)
            self.model = model
            self.is_fitted = True

            self.aic = self.model_results.aic
            self.bic = self.model_results.bic

            self.hyperparameters = {
                'order': self.order,
                'seasonal_order': self.seasonal_order,
                'exog_columns': self.exog_columns,
            }

            # Calculate in-sample metrics
            y_fitted = self.model_results.fittedvalues
            self.metrics = self.evaluate(y.values, y_fitted.values)
            self.metrics['aic'] = round(self.aic, 2)
            self.metrics['bic'] = round(self.bic, 2)

            logger.info(
                f"SARIMAX{self.order}x{self.seasonal_order} fitted. "
                f"AIC: {self.aic:.2f}, BIC: {self.bic:.2f}"
            )

        except Exception as e:
            logger.error(f"SARIMAX fitting failed: {e}")
            raise

        return self

    def predict(
        self,
        X: pd.DataFrame = None,
        steps: int = 7
    ) -> np.ndarray:
        """
        Generate forecasts.

        Args:
            X: Exogenous variables for forecast period
            steps: Number of steps ahead

        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        # Prepare exogenous variables for forecast
        exog_forecast = None
        if X is not None and self.exog_columns:
            available_cols = [c for c in self.exog_columns if c in X.columns]
            if available_cols:
                exog_forecast = X[available_cols].values[:steps]

        forecast = self.model_results.forecast(steps=steps, exog=exog_forecast)
        return forecast.values

    def get_forecast_with_ci(
        self,
        X: pd.DataFrame = None,
        steps: int = 7,
        alpha: float = 0.05
    ) -> pd.DataFrame:
        """
        Generate forecasts with confidence intervals.

        Args:
            X: Exogenous variables for forecast period
            steps: Number of steps ahead
            alpha: Significance level

        Returns:
            DataFrame with forecast, lower, and upper bounds
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        exog_forecast = None
        if X is not None and self.exog_columns:
            available_cols = [c for c in self.exog_columns if c in X.columns]
            if available_cols:
                exog_forecast = X[available_cols].values[:steps]

        forecast_result = self.model_results.get_forecast(
            steps=steps,
            exog=exog_forecast
        )

        conf_int = forecast_result.conf_int(alpha=alpha)
        forecast_df = pd.DataFrame({
            'forecast': forecast_result.predicted_mean,
            'lower': conf_int.iloc[:, 0],
            'upper': conf_int.iloc[:, 1],
        })
        return forecast_df

    def _auto_sarimax(
        self,
        y: pd.Series,
        exog: np.ndarray = None
    ) -> Tuple[Tuple[int, int, int], Tuple[int, int, int, int]]:
        """
        Auto-select SARIMAX parameters.

        Simple grid search with limited parameter space.
        """
        logger.info("Running auto-SARIMAX parameter selection...")

        best_aic = np.inf
        best_order = (1, 1, 1)
        best_seasonal = (1, 1, 1, 7)

        # Limited grid search
        orders = [(1, 0, 1), (1, 1, 1), (2, 1, 1), (1, 1, 2)]
        seasonal_orders = [
            (0, 0, 0, 7), (1, 0, 1, 7), (1, 1, 1, 7),
            (0, 0, 0, 14), (1, 1, 1, 14)
        ]

        for order in orders:
            for seasonal in seasonal_orders:
                try:
                    model = SARIMAX(
                        y,
                        exog=exog,
                        order=order,
                        seasonal_order=seasonal,
                        enforce_stationarity=False,
                        enforce_invertibility=False
                    )
                    results = model.fit(disp=False)
                    aic = results.aic

                    if aic < best_aic:
                        best_aic = aic
                        best_order = order
                        best_seasonal = seasonal

                except Exception:
                    continue

        logger.info(
            f"Auto-SARIMAX selected: {best_order}x{best_seasonal} "
            f"with AIC={best_aic:.2f}"
        )
        return best_order, best_seasonal

    def get_diagnostics(self) -> Dict[str, Any]:
        """Get model diagnostics."""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before diagnostics")

        residuals = self.model_results.resid

        return {
            'order': self.order,
            'seasonal_order': self.seasonal_order,
            'aic': self.aic,
            'bic': self.bic,
            'exog_columns': self.exog_columns,
            'residual_mean': float(residuals.mean()),
            'residual_std': float(residuals.std()),
            'num_params': len(self.model_results.params),
        }

    def get_summary(self) -> str:
        """Get model summary as string."""
        if not self.is_fitted:
            return "Model not fitted"
        return str(self.model_results.summary())
