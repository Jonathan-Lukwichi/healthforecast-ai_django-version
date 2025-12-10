"""
LSTM Pipeline for sequence forecasting.
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional, List, Any, Tuple
import logging

from .base import BasePipeline

logger = logging.getLogger('ml_pipelines')


class LSTMPipeline(BasePipeline):
    """
    LSTM (Long Short-Term Memory) Neural Network Pipeline.

    Features:
    - Configurable architecture (layers, units, dropout)
    - Sequence length as hyperparameter
    - Multi-step output support
    - Batch normalization option
    """

    DEFAULT_CONFIG = {
        'sequence_length': 14,
        'lstm_units': [64, 32],
        'dense_units': [16],
        'dropout': 0.2,
        'recurrent_dropout': 0.2,
        'learning_rate': 0.001,
        'batch_size': 32,
        'epochs': 100,
        'patience': 10,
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
        self.sequence_length = self.config['sequence_length']
        self.training_history = None
        self._tf_imported = False

    def _import_tensorflow(self):
        """Lazy import of TensorFlow."""
        if not self._tf_imported:
            global tf, keras
            import tensorflow as tf
            from tensorflow import keras
            tf.random.set_seed(self.random_state)
            self._tf_imported = True

    def build_model(
        self,
        input_shape: Tuple[int, int],
        output_steps: int = 1
    ) -> 'keras.Model':
        """
        Build LSTM model architecture.

        Args:
            input_shape: (sequence_length, n_features)
            output_steps: Number of output steps

        Returns:
            Compiled Keras model
        """
        self._import_tensorflow()

        model = keras.Sequential()

        # LSTM layers
        for i, units in enumerate(self.config['lstm_units']):
            return_sequences = i < len(self.config['lstm_units']) - 1

            model.add(keras.layers.LSTM(
                units,
                return_sequences=return_sequences,
                dropout=self.config['dropout'],
                recurrent_dropout=self.config['recurrent_dropout'],
                input_shape=input_shape if i == 0 else None
            ))

            if self.config['use_batch_norm']:
                model.add(keras.layers.BatchNormalization())

        # Dense layers
        for units in self.config['dense_units']:
            model.add(keras.layers.Dense(units, activation='relu'))
            model.add(keras.layers.Dropout(self.config['dropout']))

        # Output layer
        model.add(keras.layers.Dense(output_steps))

        # Compile
        optimizer = keras.optimizers.Adam(learning_rate=self.config['learning_rate'])
        model.compile(optimizer=optimizer, loss='mse', metrics=['mae'])

        return model

    def _create_sequences(
        self,
        X: np.ndarray,
        y: np.ndarray = None
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Create sequences for LSTM input.

        Args:
            X: Feature array
            y: Target array (optional)

        Returns:
            Tuple of (X_seq, y_seq) or (X_seq, None)
        """
        X_seq = []
        y_seq = [] if y is not None else None

        for i in range(len(X) - self.sequence_length):
            X_seq.append(X[i:i + self.sequence_length])
            if y is not None:
                y_seq.append(y[i + self.sequence_length])

        X_seq = np.array(X_seq)
        if y_seq is not None:
            y_seq = np.array(y_seq)

        return X_seq, y_seq

    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        epochs: int = None,
        batch_size: int = None,
        validation_split: float = 0.2,
        **kwargs
    ) -> 'LSTMPipeline':
        """
        Fit the LSTM model.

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
        logger.info("Fitting LSTM model...")

        epochs = epochs or self.config['epochs']
        batch_size = batch_size or self.config['batch_size']

        self.feature_names = X.columns.tolist()

        # Scale features
        X_scaled = self.scale_features(X, fit=True)

        # Scale target
        from sklearn.preprocessing import MinMaxScaler
        self.target_scaler = MinMaxScaler()
        y_scaled = self.target_scaler.fit_transform(y.values.reshape(-1, 1)).flatten()

        # Create sequences
        X_seq, y_seq = self._create_sequences(X_scaled, y_scaled)

        if len(X_seq) == 0:
            raise ValueError("Not enough data to create sequences")

        # Build model
        input_shape = (self.sequence_length, X_scaled.shape[1])
        self.model = self.build_model(input_shape, output_steps=1)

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
            X_seq, y_seq,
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

        # Calculate metrics on training data
        y_pred_scaled = self.model.predict(X_seq, verbose=0).flatten()
        y_pred = self.target_scaler.inverse_transform(
            y_pred_scaled.reshape(-1, 1)
        ).flatten()
        y_actual = self.target_scaler.inverse_transform(
            y_seq.reshape(-1, 1)
        ).flatten()

        self.metrics = self.evaluate(y_actual, y_pred)

        logger.info(
            f"LSTM trained for {len(history.history['loss'])} epochs. "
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

        # Create sequences
        X_seq, _ = self._create_sequences(X_scaled)

        if len(X_seq) == 0:
            raise ValueError("Not enough data to create sequences for prediction")

        # Predict
        y_pred_scaled = self.model.predict(X_seq, verbose=0).flatten()

        # Inverse scale
        y_pred = self.target_scaler.inverse_transform(
            y_pred_scaled.reshape(-1, 1)
        ).flatten()

        return y_pred

    def predict_multi_step(
        self,
        X: pd.DataFrame,
        steps: int = 7
    ) -> np.ndarray:
        """
        Generate multi-step forecasts iteratively.

        Args:
            X: Feature DataFrame
            steps: Number of steps to forecast

        Returns:
            Array of predictions for each step
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")

        self._import_tensorflow()

        # Get last sequence
        X_scaled = self.scale_features(X, fit=False)
        current_seq = X_scaled[-self.sequence_length:].reshape(
            1, self.sequence_length, -1
        )

        predictions = []
        for _ in range(steps):
            # Predict next step
            pred = self.model.predict(current_seq, verbose=0)[0, 0]
            predictions.append(pred)

            # Update sequence (simple approach - shift and add prediction)
            # In practice, you'd need to update all features
            current_seq = np.roll(current_seq, -1, axis=1)
            current_seq[0, -1, 0] = pred

        # Inverse scale predictions
        predictions = self.target_scaler.inverse_transform(
            np.array(predictions).reshape(-1, 1)
        ).flatten()

        return predictions

    def save(self, path: str) -> str:
        """Save the LSTM model."""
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

    def load(self, path: str) -> 'LSTMPipeline':
        """Load an LSTM model."""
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
        self.sequence_length = self.config['sequence_length']

        # Load Keras model
        keras_path = save_dict.get('keras_model_path', path.replace('.joblib', '_keras.h5'))
        self.model = keras.models.load_model(keras_path)

        return self

    def get_training_history(self) -> Dict[str, List[float]]:
        """Get training history."""
        return self.training_history or {}
