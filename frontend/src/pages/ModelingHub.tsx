import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import {
  CubeIcon,
  PlayIcon,
  StarIcon,
  TrashIcon,
  ChartBarIcon,
} from '@heroicons/react/24/outline';
import api from '../services/api';
import { ProcessedDataset, TrainedModel } from '../types';

const MODEL_TYPES = [
  { value: 'xgboost', label: 'XGBoost', description: 'Gradient boosting' },
  { value: 'arima', label: 'ARIMA', description: 'Auto-regressive' },
  { value: 'sarimax', label: 'SARIMAX', description: 'Seasonal ARIMA' },
  { value: 'lstm', label: 'LSTM', description: 'Deep learning' },
  { value: 'ann', label: 'ANN', description: 'Neural network' },
];

export default function ModelingHub() {
  const [processedDatasets, setProcessedDatasets] = useState<ProcessedDataset[]>([]);
  const [models, setModels] = useState<TrainedModel[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isTraining, setIsTraining] = useState(false);
  const [trainingTaskId, setTrainingTaskId] = useState<string | null>(null);

  const [config, setConfig] = useState({
    name: '',
    description: '',
    dataset_id: 0,
    model_type: 'xgboost',
    target_column: 'Target_1',
    horizons: [1, 2, 3, 4, 5, 6, 7],
    train_test_split: 0.8,
  });

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (trainingTaskId) {
      const interval = setInterval(async () => {
        try {
          const status = await api.getTrainingStatus(trainingTaskId);
          if (status.status === 'completed') {
            toast.success('Model training completed!');
            setIsTraining(false);
            setTrainingTaskId(null);
            loadData();
          } else if (status.status === 'failed') {
            toast.error('Training failed');
            setIsTraining(false);
            setTrainingTaskId(null);
          }
        } catch (error) {
          // Continue polling
        }
      }, 2000);

      return () => clearInterval(interval);
    }
  }, [trainingTaskId]);

  const loadData = async () => {
    try {
      const [datasetsData, modelsData] = await Promise.all([
        api.getProcessedDatasets(),
        api.getModels(),
      ]);
      setProcessedDatasets(datasetsData.results || datasetsData);
      setModels(modelsData.results || modelsData);
    } catch (error) {
      toast.error('Failed to load data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleTrain = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!config.dataset_id || !config.name) {
      toast.error('Name and dataset are required');
      return;
    }

    setIsTraining(true);

    try {
      const result = await api.trainModel(config);
      setTrainingTaskId(result.task_id);
      toast.info('Training started...');
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to start training');
      setIsTraining(false);
    }
  };

  const handleSetProduction = async (modelId: number) => {
    try {
      await api.setProductionModel(modelId);
      toast.success('Production model updated');
      loadData();
    } catch (error) {
      toast.error('Failed to set production model');
    }
  };

  const handleDelete = async (modelId: number) => {
    if (!window.confirm('Delete this model?')) return;

    try {
      await api.deleteModel(modelId);
      toast.success('Model deleted');
      loadData();
    } catch (error) {
      toast.error('Failed to delete model');
    }
  };

  const getStatusBadge = (status: string) => {
    const styles: Record<string, string> = {
      completed: 'badge-success',
      training: 'badge-warning',
      pending: 'badge-info',
      failed: 'badge-error',
    };
    return styles[status] || 'badge-info';
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="spinner w-12 h-12"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-white">Modeling Hub</h1>
        <p className="text-slate-400 mt-1">Train and manage ML models</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Training Form */}
        <div className="glass-card p-6">
          <div className="flex items-center mb-6">
            <CubeIcon className="w-6 h-6 text-blue-400 mr-2" />
            <h3 className="text-lg font-semibold text-white">Train New Model</h3>
          </div>

          <form onSubmit={handleTrain} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Model Name *
              </label>
              <input
                type="text"
                value={config.name}
                onChange={(e) => setConfig({ ...config, name: e.target.value })}
                className="input-field"
                placeholder="e.g., XGBoost v1"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Dataset *
              </label>
              <select
                value={config.dataset_id || ''}
                onChange={(e) =>
                  setConfig({ ...config, dataset_id: parseInt(e.target.value) || 0 })
                }
                className="input-field"
                required
              >
                <option value="">Select dataset...</option>
                {processedDatasets.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.row_count?.toLocaleString()} rows)
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Model Type
              </label>
              <div className="grid grid-cols-2 gap-2">
                {MODEL_TYPES.map((type) => (
                  <button
                    key={type.value}
                    type="button"
                    onClick={() => setConfig({ ...config, model_type: type.value })}
                    className={`p-3 rounded-lg border transition-all ${
                      config.model_type === type.value
                        ? 'border-blue-500 bg-blue-500/20 text-white'
                        : 'border-slate-600 bg-slate-700/30 text-slate-300 hover:border-slate-500'
                    }`}
                  >
                    <p className="font-medium">{type.label}</p>
                    <p className="text-xs text-slate-400">{type.description}</p>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Train/Test Split: {(config.train_test_split * 100).toFixed(0)}%
              </label>
              <input
                type="range"
                min="0.5"
                max="0.95"
                step="0.05"
                value={config.train_test_split}
                onChange={(e) =>
                  setConfig({ ...config, train_test_split: parseFloat(e.target.value) })
                }
                className="w-full"
              />
            </div>

            <button
              type="submit"
              disabled={isTraining}
              className="btn-primary w-full flex items-center justify-center"
            >
              {isTraining ? (
                <>
                  <div className="spinner w-5 h-5 mr-2"></div>
                  Training...
                </>
              ) : (
                <>
                  <PlayIcon className="w-5 h-5 mr-2" />
                  Start Training
                </>
              )}
            </button>
          </form>
        </div>

        {/* Models List */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-6">Trained Models</h3>

          {models.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              No trained models yet
            </div>
          ) : (
            <div className="space-y-4 max-h-[500px] overflow-y-auto">
              {models.map((model) => (
                <div
                  key={model.id}
                  className={`p-4 rounded-lg border ${
                    model.is_production
                      ? 'border-blue-500 bg-blue-500/10'
                      : 'border-slate-600/50 bg-slate-700/30'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center">
                        {model.is_production && (
                          <StarIcon className="w-5 h-5 text-blue-400 mr-2" />
                        )}
                        <h4 className="font-medium text-white">{model.name}</h4>
                        <span className={`badge ml-2 ${getStatusBadge(model.status)}`}>
                          {model.status}
                        </span>
                      </div>
                      <p className="text-sm text-slate-400 mt-1">
                        {model.model_type.toUpperCase()} | {model.dataset_name}
                      </p>
                    </div>

                    <div className="flex items-center space-x-2">
                      {model.status === 'completed' && !model.is_production && (
                        <button
                          onClick={() => handleSetProduction(model.id)}
                          className="p-2 text-slate-400 hover:text-blue-400 hover:bg-slate-700 rounded-lg"
                          title="Set as production"
                        >
                          <StarIcon className="w-4 h-4" />
                        </button>
                      )}
                      <button
                        onClick={() => handleDelete(model.id)}
                        className="p-2 text-slate-400 hover:text-red-400 hover:bg-slate-700 rounded-lg"
                        title="Delete"
                      >
                        <TrashIcon className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {model.metrics && (
                    <div className="grid grid-cols-4 gap-2 mt-3">
                      <div className="text-center p-2 bg-slate-700/50 rounded">
                        <p className="text-xs text-slate-400">MAE</p>
                        <p className="font-medium text-white">
                          {model.metrics.mae?.toFixed(2)}
                        </p>
                      </div>
                      <div className="text-center p-2 bg-slate-700/50 rounded">
                        <p className="text-xs text-slate-400">RMSE</p>
                        <p className="font-medium text-white">
                          {model.metrics.rmse?.toFixed(2)}
                        </p>
                      </div>
                      <div className="text-center p-2 bg-slate-700/50 rounded">
                        <p className="text-xs text-slate-400">MAPE</p>
                        <p className="font-medium text-white">
                          {model.metrics.mape?.toFixed(1)}%
                        </p>
                      </div>
                      <div className="text-center p-2 bg-slate-700/50 rounded">
                        <p className="text-xs text-slate-400">R²</p>
                        <p className="font-medium text-white">
                          {(model.metrics.r2 * 100).toFixed(1)}%
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
