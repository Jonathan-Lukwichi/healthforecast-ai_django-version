import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from 'recharts';
import api from '../services/api';
import { TrainedModel } from '../types';

export default function Benchmarks() {
  const [models, setModels] = useState<TrainedModel[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadModels();
  }, []);

  const loadModels = async () => {
    try {
      const data = await api.getModels({ status: 'completed' });
      setModels(data.results || data);
    } catch (error) {
      toast.error('Failed to load models');
    } finally {
      setIsLoading(false);
    }
  };

  const completedModels = models.filter((m) => m.status === 'completed' && m.metrics);

  const comparisonData = completedModels.map((model) => ({
    name: model.name.length > 15 ? model.name.substring(0, 15) + '...' : model.name,
    fullName: model.name,
    MAE: model.metrics?.mae || 0,
    RMSE: model.metrics?.rmse || 0,
    MAPE: model.metrics?.mape || 0,
    R2: (model.metrics?.r2 || 0) * 100,
    type: model.model_type,
  }));

  const radarData = [
    { metric: 'MAE', ...Object.fromEntries(completedModels.map((m) => [m.name, m.metrics?.mae || 0])) },
    { metric: 'RMSE', ...Object.fromEntries(completedModels.map((m) => [m.name, m.metrics?.rmse || 0])) },
    { metric: 'MAPE', ...Object.fromEntries(completedModels.map((m) => [m.name, m.metrics?.mape || 0])) },
  ];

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
        <h1 className="text-3xl font-bold text-white">Benchmarks</h1>
        <p className="text-slate-400 mt-1">Compare model performance</p>
      </div>

      {completedModels.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <p className="text-slate-400">No completed models to compare</p>
        </div>
      ) : (
        <>
          {/* Metrics Comparison Table */}
          <div className="glass-card p-6">
            <h3 className="text-lg font-semibold text-white mb-4">
              Model Comparison
            </h3>
            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Type</th>
                    <th>MAE</th>
                    <th>RMSE</th>
                    <th>MAPE (%)</th>
                    <th>R² (%)</th>
                    <th>Training Time</th>
                    <th>Production</th>
                  </tr>
                </thead>
                <tbody>
                  {completedModels.map((model) => (
                    <tr key={model.id}>
                      <td className="font-medium text-white">{model.name}</td>
                      <td>
                        <span className="badge badge-info">
                          {model.model_type.toUpperCase()}
                        </span>
                      </td>
                      <td>{model.metrics?.mae?.toFixed(2)}</td>
                      <td>{model.metrics?.rmse?.toFixed(2)}</td>
                      <td>{model.metrics?.mape?.toFixed(1)}</td>
                      <td>{((model.metrics?.r2 || 0) * 100).toFixed(1)}</td>
                      <td>
                        {model.training_time_seconds
                          ? `${model.training_time_seconds.toFixed(1)}s`
                          : '--'}
                      </td>
                      <td>
                        {model.is_production && (
                          <span className="badge badge-success">Active</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* MAE Comparison */}
            <div className="glass-card p-6">
              <h3 className="text-lg font-semibold text-white mb-4">
                Mean Absolute Error (Lower is Better)
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonData} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis type="number" stroke="#9ca3af" />
                    <YAxis dataKey="name" type="category" stroke="#9ca3af" width={100} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#1e293b',
                        border: '1px solid #475569',
                        borderRadius: '8px',
                      }}
                    />
                    <Bar dataKey="MAE" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* R² Comparison */}
            <div className="glass-card p-6">
              <h3 className="text-lg font-semibold text-white mb-4">
                R² Score (Higher is Better)
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonData} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis type="number" domain={[0, 100]} stroke="#9ca3af" />
                    <YAxis dataKey="name" type="category" stroke="#9ca3af" width={100} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#1e293b',
                        border: '1px solid #475569',
                        borderRadius: '8px',
                      }}
                      formatter={(value: number) => [`${value.toFixed(1)}%`, 'R²']}
                    />
                    <Bar dataKey="R2" fill="#22c55e" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Best Models Summary */}
          <div className="glass-card p-6">
            <h3 className="text-lg font-semibold text-white mb-4">Best Models by Metric</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {['mae', 'rmse', 'mape', 'r2'].map((metric) => {
                const isHigherBetter = metric === 'r2';
                const sorted = [...completedModels].sort((a, b) => {
                  const aVal = a.metrics?.[metric as keyof typeof a.metrics] || 0;
                  const bVal = b.metrics?.[metric as keyof typeof b.metrics] || 0;
                  return isHigherBetter ? bVal - aVal : aVal - bVal;
                });
                const best = sorted[0];

                return (
                  <div key={metric} className="p-4 bg-slate-700/30 rounded-lg">
                    <p className="text-sm text-slate-400 uppercase">{metric}</p>
                    <p className="text-xl font-bold text-white mt-1">
                      {best?.name || '--'}
                    </p>
                    <p className="text-sm text-blue-400">
                      {metric === 'r2'
                        ? `${((best?.metrics?.r2 || 0) * 100).toFixed(1)}%`
                        : metric === 'mape'
                        ? `${best?.metrics?.mape?.toFixed(1)}%`
                        : best?.metrics?.[metric as keyof typeof best.metrics]?.toFixed(2)}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
