"""
ANN (Artificial Neural Network) Pipeline for forecasting.
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, List, Any, Tuple
import logging

from .base import BasePipeline

logger = logging.getLogger('ml_pipelines')


class ANNPipeline(BasePipeline):
    """
    Simple Feedforward Neural Network Pipeline.

    Features:
    - Dense layers with dropout
    - Batch normalization option
    - Good baseline for comparison
    """

    DEFAULT_CONFIG = {
        'hidden_layers': [64, 32, 16],
        'dropout': 0.2,
        'learning_rate': 0.001,
        'batch_size': 32,
        'epochs': 100,
        'patience': 10,
        'activation': 'relu',
        'use_batch_norm': True,
    }

    def __init__(
        self,
        name: str = None,
        config: Dict = None,
        random_state: int = 42
    ):
        super().__init__(name, random_state)
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        self.training_history = None
        self.target_scaler = None
        self._tf_imported = False

    def _import_tensorflow(self):
        """Lazy import of TensorFlow."""
        if not self._tf_imported:
            global tf, keras
            import tensorflow as tf
            from tensorflow import keras
            tf.random.set_seed(self.random_state)
            self._tf_imported = True

    def build_model(self, input_dim: int, output_dim: int = 1) -> 'keras.Model':
        """
        Build ANN model architecture.

        Args:
            input_dim: Number of input features
            output_dim: Number of output units

        Returns:
            Compiled Keras model
        """
        self._import_tensorflow()

        model = keras.Sequential()

        # Input layer
        model.add(keras.layers.Input(shape=(input_dim,)))

        # Hidden layers
        for i, units in enumerate(self.config['hidden_layers']):
            model.add(keras.layers.Dense(
                units,
                activation=self.config['activation']
            ))

            if self.config['use_batch_norm']:
                model.add(keras.layers.BatchNormalization())

            model.add(keras.layers.Dropout(self.config['dropout']))

        # Output layer
        model.add(keras.layers.Dense(output_dim))

        # Compile
        optimizer = keras.optimizers.Adam(learning_rate=self.config['learning_rate'])
        model.compile(optimizer=optimizer, loss='mse', metrics=['mae'])

        return model

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        epochs: int = None,
        batch_size: int = None,
        validation_split: float = 0.2,
        **kwargs
    ) -> 'ANNPipeline':
        """
        Fit the ANN model.

        Args:
            X: Feature DataFrame
            y: Target Series
            epochs: Number of training epochs
            batch_size: Training batch size
            validation_split: Proportion for validation

        Returns:
            self
        """
        self._import_tensorflow()
        logger.info("Fitting ANN model...")

        epochs = epochs or self.config['epochs']
        batch_size = batch_size or self.config['batch_size']

        self.feature_names = X.columns.tolist()

        # Scale features
        X_scaled = self.scale_features(X, fit=True)

        # Scale target
        from sklearn.preprocessing import MinMaxScaler
        self.target_scaler = MinMaxScaler()
        y_scaled = self.target_scaler.fit_transform(
            y.values.reshape(-1, 1)
        ).flatten()

        # Remove NaN
        mask = ~np.isnan(y_scaled)
        X_scaled = X_scaled[mask]
        y_scaled = y_scaled[mask]

        # Build model
        self.model = self.build_model(input_dim=X_scaled.shape[1])

        # Callbacks
        callbacks = [
            keras.callbacks.EarlyStopping(
                monitor='val_loss',
                patience=self.config['patience'],
                restore_best_weights=True
            ),
            keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=5,
                min_lr=1e-6
            ),
        ]

        # Train
        history = self.model.fit(
            X_scaled, y_scaled,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            callbacks=callbacks,
            verbose=0
        )

        self.training_history = history.history
        self.is_fitted = True

        self.hyperparameters = {
            'config': self.config,
            'epochs_trained': len(history.history['loss']),
            'final_loss': history.history['loss'][-1],
            'final_val_loss': history.history.get('val_loss', [None])[-1],
        }

        # Calculate metrics
        y_pred_scaled = self.model.predict(X_scaled, verbose=0).flatten()
        y_pred = self.target_scaler.inverse_transform(
            y_pred_scaled.reshape(-1, 1)
        ).flatten()
        y_actual = self.target_scaler.inverse_transform(
            y_scaled.reshape(-1, 1)
        ).flatten()

        self.metrics = self.evaluate(y_actual, y_pred)

        logger.info(
            f"ANN trained for {len(history.history['loss'])} epochs. "
            f"Final loss: {history.history['loss'][-1]:.4f}"
        )

        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Generate predictions.

        Args:
            X: Feature DataFrame

        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        self._import_tensorflow()

        # Scale features
        X_scaled = self.scale_features(X, fit=False)

        # Predict
        y_pred_scaled = self.model.predict(X_scaled, verbose=0).flatten()

        # Inverse scale
        y_pred = self.target_scaler.inverse_transform(
            y_pred_scaled.reshape(-1, 1)
        ).flatten()

        return y_pred

    def save(self, path: str) -> str:
        """Save the ANN model."""
        self._import_tensorflow()

        # Save Keras model separately
        model_path = path.replace('.joblib', '_keras.h5')
        self.model.save(model_path)

        # Save other attributes
        save_dict = {
            'name': self.name,
            'config': self.config,
            'scaler': self.scaler,
            'target_scaler': self.target_scaler,
            'is_fitted': self.is_fitted,
            'feature_names': self.feature_names,
            'hyperparameters': self.hyperparameters,
            'metrics': self.metrics,
            'keras_model_path': model_path,
        }
        import joblib
        joblib.dump(save_dict, path)
        return path

    def load(self, path: str) -> 'ANNPipeline':
        """Load an ANN model."""
        self._import_tensorflow()
        import joblib

        save_dict = joblib.load(path)
        self.name = save_dict['name']
        self.config = save_dict['config']
        self.scaler = save_dict['scaler']
        self.target_scaler = save_dict['target_scaler']
        self.is_fitted = save_dict['is_fitted']
        self.feature_names = save_dict['feature_names']
        self.hyperparameters = save_dict['hyperparameters']
        self.metrics = save_dict['metrics']

        # Load Keras model
        keras_path = save_dict.get('keras_model_path', path.replace('.joblib', '_keras.h5'))
        self.model = keras.models.load_model(keras_path)

        return self

    def get_training_history(self) -> Dict[str, List[float]]:
        """Get training history."""
        return self.training_history or {}
