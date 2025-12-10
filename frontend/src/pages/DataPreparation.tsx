import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import { BeakerIcon, PlayIcon, CheckCircleIcon } from '@heroicons/react/24/outline';
import api from '../services/api';
import { Dataset, ProcessedDataset } from '../types';

export default function DataPreparation() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [processedDatasets, setProcessedDatasets] = useState<ProcessedDataset[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isProcessing, setIsProcessing] = useState(false);

  const [config, setConfig] = useState({
    name: '',
    description: '',
    patient_dataset_id: 0,
    weather_dataset_id: null as number | null,
    calendar_dataset_id: null as number | null,
    reason_dataset_id: null as number | null,
    n_lags: 7,
    use_aggregated_categories: true,
    drop_na_edges: true,
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [datasetsData, processedData] = await Promise.all([
        api.getDatasets(),
        api.getProcessedDatasets(),
      ]);
      setDatasets(datasetsData.results || datasetsData);
      setProcessedDatasets(processedData.results || processedData);
    } catch (error) {
      toast.error('Failed to load data');
    } finally {
      setIsLoading(false);
    }
  };

  const getDatasetsByType = (type: string) =>
    datasets.filter((d) => d.dataset_type === type && d.status === 'validated');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!config.patient_dataset_id) {
      toast.error('Patient dataset is required');
      return;
    }

    if (!config.name) {
      toast.error('Name is required');
      return;
    }

    setIsProcessing(true);

    try {
      await api.engineerFeatures(config);
      toast.success('Feature engineering completed!');
      loadData();
      setConfig({
        ...config,
        name: '',
        description: '',
        patient_dataset_id: 0,
      });
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Feature engineering failed');
    } finally {
      setIsProcessing(false);
    }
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
        <h1 className="text-3xl font-bold text-white">Data Preparation</h1>
        <p className="text-slate-400 mt-1">Fuse datasets and engineer features</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Feature Engineering Form */}
        <div className="glass-card p-6">
          <div className="flex items-center mb-6">
            <BeakerIcon className="w-6 h-6 text-blue-400 mr-2" />
            <h3 className="text-lg font-semibold text-white">Feature Engineering</h3>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Name *
              </label>
              <input
                type="text"
                value={config.name}
                onChange={(e) => setConfig({ ...config, name: e.target.value })}
                className="input-field"
                placeholder="Processed Dataset Name"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Description
              </label>
              <textarea
                value={config.description}
                onChange={(e) => setConfig({ ...config, description: e.target.value })}
                className="input-field h-20"
                placeholder="Optional description..."
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Patient Arrivals Dataset *
              </label>
              <select
                value={config.patient_dataset_id || ''}
                onChange={(e) =>
                  setConfig({ ...config, patient_dataset_id: parseInt(e.target.value) || 0 })
                }
                className="input-field"
                required
              >
                <option value="">Select dataset...</option>
                {getDatasetsByType('patient').map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.row_count?.toLocaleString()} rows)
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Weather Dataset (Optional)
              </label>
              <select
                value={config.weather_dataset_id || ''}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    weather_dataset_id: e.target.value ? parseInt(e.target.value) : null,
                  })
                }
                className="input-field"
              >
                <option value="">None</option>
                {getDatasetsByType('weather').map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Calendar Dataset (Optional)
              </label>
              <select
                value={config.calendar_dataset_id || ''}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    calendar_dataset_id: e.target.value ? parseInt(e.target.value) : null,
                  })
                }
                className="input-field"
              >
                <option value="">None</option>
                {getDatasetsByType('calendar').map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Reason for Visit Dataset (Optional)
              </label>
              <select
                value={config.reason_dataset_id || ''}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    reason_dataset_id: e.target.value ? parseInt(e.target.value) : null,
                  })
                }
                className="input-field"
              >
                <option value="">None</option>
                {getDatasetsByType('reason').map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Number of Lag Features: {config.n_lags}
              </label>
              <input
                type="range"
                min="1"
                max="30"
                value={config.n_lags}
                onChange={(e) => setConfig({ ...config, n_lags: parseInt(e.target.value) })}
                className="w-full"
              />
            </div>

            <div className="space-y-3">
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.use_aggregated_categories}
                  onChange={(e) =>
                    setConfig({ ...config, use_aggregated_categories: e.target.checked })
                  }
                  className="mr-3"
                />
                <span className="text-slate-300">Aggregate clinical categories</span>
              </label>

              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={config.drop_na_edges}
                  onChange={(e) => setConfig({ ...config, drop_na_edges: e.target.checked })}
                  className="mr-3"
                />
                <span className="text-slate-300">Drop NA rows at edges</span>
              </label>
            </div>

            <button
              type="submit"
              disabled={isProcessing}
              className="btn-primary w-full flex items-center justify-center"
            >
              {isProcessing ? (
                <div className="spinner w-5 h-5 mr-2"></div>
              ) : (
                <PlayIcon className="w-5 h-5 mr-2" />
              )}
              {isProcessing ? 'Processing...' : 'Engineer Features'}
            </button>
          </form>
        </div>

        {/* Processed Datasets List */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-6">Processed Datasets</h3>

          {processedDatasets.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              No processed datasets yet
            </div>
          ) : (
            <div className="space-y-4">
              {processedDatasets.map((pd) => (
                <div
                  key={pd.id}
                  className="p-4 bg-slate-700/30 rounded-lg border border-slate-600/50"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center">
                        <CheckCircleIcon className="w-5 h-5 text-green-400 mr-2" />
                        <h4 className="font-medium text-white">{pd.name}</h4>
                      </div>
                      <p className="text-sm text-slate-400 mt-1">
                        {pd.row_count?.toLocaleString()} rows |{' '}
                        {pd.feature_columns?.length} features |{' '}
                        {pd.n_lags} lags
                      </p>
                      <p className="text-xs text-slate-500 mt-1">
                        Created {new Date(pd.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>

                  {pd.source_dataset_names && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {pd.source_dataset_names.map((name) => (
                        <span
                          key={name}
                          className="px-2 py-1 bg-slate-600/50 rounded text-xs text-slate-300"
                        >
                          {name}
                        </span>
                      ))}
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
