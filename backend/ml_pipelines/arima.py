"""
ARIMA Pipeline for time series forecasting.
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple, Any
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller, acf, pacf
from statsmodels.stats.diagnostic import acorr_ljungbox
import warnings
import logging

from .base import BasePipeline

logger = logging.getLogger('ml_pipelines')
warnings.filterwarnings('ignore')


class ARIMAPipeline(BasePipeline):
    """
    ARIMA (AutoRegressive Integrated Moving Average) Pipeline.

    Features:
    - Auto-ARIMA with grid search for (p, d, q) parameters
    - Manual parameter override support
    - AIC/BIC for model selection
    - Multi-horizon forecasts
    - Diagnostic tests (residuals, Ljung-Box)
    """

    def __init__(
        self,
        name: str = None,
        order: Tuple[int, int, int] = None,
        auto: bool = True,
        max_p: int = 5,
        max_d: int = 2,
        max_q: int = 5,
        random_state: int = 42
    ):
        super().__init__(name, random_state)
        self.order = order
        self.auto = auto
        self.max_p = max_p
        self.max_d = max_d
        self.max_q = max_q
        self.model_results = None
        self.best_order = None
        self.aic = None
        self.bic = None
        self.residuals = None

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        order: Tuple[int, int, int] = None,
        auto: bool = None,
        **kwargs
    ) -> 'ARIMAPipeline':
        """
        Fit the ARIMA model.

        Args:
            X: Feature DataFrame (not used in pure ARIMA)
            y: Target time series
            order: (p, d, q) parameters
            auto: Whether to use auto-ARIMA

        Returns:
            self
        """
        logger.info(f"Fitting ARIMA model...")

        if order is not None:
            self.order = order
            self.auto = False
        if auto is not None:
            self.auto = auto

        # Ensure y is a Series
        if isinstance(y, pd.DataFrame):
            y = y.iloc[:, 0]

        # Auto-ARIMA: find best parameters
        if self.auto and self.order is None:
            self.best_order = self._auto_arima(y)
        else:
            self.best_order = self.order or (1, 1, 1)

        # Fit the model
        try:
            model = ARIMA(y, order=self.best_order)
            self.model_results = model.fit()
            self.model = model
            self.is_fitted = True

            # Store metrics
            self.aic = self.model_results.aic
            self.bic = self.model_results.bic
            self.residuals = self.model_results.resid

            self.hyperparameters = {
                'order': self.best_order,
                'auto': self.auto,
            }

            # Calculate in-sample metrics
            y_fitted = self.model_results.fittedvalues
            self.metrics = self.evaluate(y.values, y_fitted.values)
            self.metrics['aic'] = round(self.aic, 2)
            self.metrics['bic'] = round(self.bic, 2)

            logger.info(f"ARIMA{self.best_order} fitted. AIC: {self.aic:.2f}, BIC: {self.bic:.2f}")

        except Exception as e:
            logger.error(f"ARIMA fitting failed: {e}")
            raise

        return self

    def predict(self, X: pd.DataFrame = None, steps: int = 7) -> np.ndarray:
        """
        Generate forecasts.

        Args:
            X: Not used for ARIMA
            steps: Number of steps ahead to forecast

        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        forecast = self.model_results.forecast(steps=steps)
        return forecast.values

    def get_forecast_with_ci(
        self,
        steps: int = 7,
        alpha: float = 0.05
    ) -> pd.DataFrame:
        """
        Generate forecasts with confidence intervals.

        Args:
            steps: Number of steps ahead
            alpha: Significance level (0.05 for 95% CI)

        Returns:
            DataFrame with forecast, lower, and upper bounds
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        forecast_result = self.model_results.get_forecast(steps=steps)
        forecast_df = pd.DataFrame({
            'forecast': forecast_result.predicted_mean,
            'lower': forecast_result.conf_int(alpha=alpha).iloc[:, 0],
            'upper': forecast_result.conf_int(alpha=alpha).iloc[:, 1],
        })
        return forecast_df

    def _auto_arima(self, y: pd.Series) -> Tuple[int, int, int]:
        """
        Automatically find the best ARIMA parameters.

        Uses grid search with AIC criterion.
        """
        logger.info("Running auto-ARIMA...")

        # Determine d using ADF test
        d = self._determine_d(y)

        best_aic = np.inf
        best_order = (1, d, 1)

        # Grid search over p and q
        for p in range(0, self.max_p + 1):
            for q in range(0, self.max_q + 1):
                if p == 0 and q == 0:
                    continue

                try:
                    model = ARIMA(y, order=(p, d, q))
                    results = model.fit()
                    aic = results.aic

                    if aic < best_aic:
                        best_aic = aic
                        best_order = (p, d, q)
                        logger.debug(f"New best: ARIMA{best_order}, AIC={aic:.2f}")

                except Exception:
                    continue

        logger.info(f"Auto-ARIMA selected: {best_order} with AIC={best_aic:.2f}")
        return best_order

    def _determine_d(self, y: pd.Series) -> int:
        """
        Determine the differencing order using ADF test.
        """
        for d in range(self.max_d + 1):
            if d == 0:
                series = y
            else:
                series = y.diff(d).dropna()

            try:
                result = adfuller(series, autolag='AIC')
                p_value = result[1]

                if p_value < 0.05:  # Stationary
                    logger.debug(f"d={d}: p-value={p_value:.4f} (stationary)")
                    return d
            except Exception:
                continue

        return 1  # Default

    def get_diagnostics(self) -> Dict[str, Any]:
        """
        Get model diagnostics.

        Returns:
            Dictionary with diagnostic information
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before diagnostics")

        diagnostics = {
            'order': self.best_order,
            'aic': self.aic,
            'bic': self.bic,
            'residual_mean': float(self.residuals.mean()),
            'residual_std': float(self.residuals.std()),
        }

        # Ljung-Box test for residual autocorrelation
        try:
            lb_result = acorr_ljungbox(self.residuals, lags=[10], return_df=True)
            diagnostics['ljung_box_statistic'] = float(lb_result['lb_stat'].iloc[0])
            diagnostics['ljung_box_pvalue'] = float(lb_result['lb_pvalue'].iloc[0])
            diagnostics['residuals_autocorrelated'] = lb_result['lb_pvalue'].iloc[0] < 0.05
        except Exception as e:
            logger.warning(f"Ljung-Box test failed: {e}")

        # ACF/PACF of residuals
        try:
            diagnostics['residual_acf'] = acf(self.residuals, nlags=20).tolist()
            diagnostics['residual_pacf'] = pacf(self.residuals, nlags=20).tolist()
        except Exception as e:
            logger.warning(f"ACF/PACF calculation failed: {e}")

        return diagnostics

    def get_summary(self) -> str:
        """Get model summary as string."""
        if not self.is_fitted:
            return "Model not fitted"
        return str(self.model_results.summary())
