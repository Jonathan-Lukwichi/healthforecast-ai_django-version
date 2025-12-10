import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import api from '../services/api';
import { Dataset } from '../types';

export default function EDA() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDataset, setSelectedDataset] = useState<number | null>(null);
  const [edaData, setEdaData] = useState<any>(null);
  const [decomposition, setDecomposition] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadDatasets();
  }, []);

  const loadDatasets = async () => {
    try {
      const data = await api.getDatasets({ status: 'validated' });
      setDatasets(data.results || data);
    } catch (error) {
      toast.error('Failed to load datasets');
    } finally {
      setIsLoading(false);
    }
  };

  const loadEDA = async (datasetId: number) => {
    setSelectedDataset(datasetId);
    try {
      const data = await api.getEDA(datasetId);
      setEdaData(data);
    } catch (error) {
      toast.error('Failed to load EDA');
    }
  };

  const loadDecomposition = async (datasetId: number) => {
    try {
      const data = await api.getDecomposition({
        dataset_id: datasetId,
        period: 7,
      });
      setDecomposition(data);
    } catch (error) {
      console.error('Decomposition not available');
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
        <h1 className="text-3xl font-bold text-white">Exploratory Data Analysis</h1>
        <p className="text-slate-400 mt-1">Analyze and understand your data</p>
      </div>

      {/* Dataset Selection */}
      <div className="glass-card p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Select Dataset</h3>
        <select
          value={selectedDataset || ''}
          onChange={(e) => {
            const id = parseInt(e.target.value);
            if (id) {
              loadEDA(id);
              loadDecomposition(id);
            }
          }}
          className="input-field w-full max-w-md"
        >
          <option value="">Choose a dataset...</option>
          {datasets.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name} ({d.dataset_type})
            </option>
          ))}
        </select>
      </div>

      {edaData && (
        <>
          {/* Summary Statistics */}
          <div className="glass-card p-6">
            <h3 className="text-lg font-semibold text-white mb-4">Summary Statistics</h3>
            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Column</th>
                    <th>Mean</th>
                    <th>Median</th>
                    <th>Std</th>
                    <th>Min</th>
                    <th>Max</th>
                    <th>Q1</th>
                    <th>Q3</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(edaData.summary_statistics || {}).map(
                    ([col, stats]: [string, any]) => (
                      <tr key={col}>
                        <td className="font-medium text-white">{col}</td>
                        <td>{stats.mean?.toFixed(2) ?? '--'}</td>
                        <td>{stats.median?.toFixed(2) ?? '--'}</td>
                        <td>{stats.std?.toFixed(2) ?? '--'}</td>
                        <td>{stats.min?.toFixed(2) ?? '--'}</td>
                        <td>{stats.max?.toFixed(2) ?? '--'}</td>
                        <td>{stats.q1?.toFixed(2) ?? '--'}</td>
                        <td>{stats.q3?.toFixed(2) ?? '--'}</td>
                      </tr>
                    )
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Missing Values */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="glass-card p-6">
              <h3 className="text-lg font-semibold text-white mb-4">Missing Values</h3>
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {Object.entries(edaData.missing_values || {}).map(
                  ([col, info]: [string, any]) => (
                    <div key={col} className="flex items-center justify-between">
                      <span className="text-slate-300">{col}</span>
                      <div className="flex items-center">
                        <div className="w-24 bg-slate-700 rounded-full h-2 mr-3">
                          <div
                            className={`h-2 rounded-full ${
                              info.percentage > 10 ? 'bg-red-500' : 'bg-green-500'
                            }`}
                            style={{ width: `${Math.min(info.percentage, 100)}%` }}
                          ></div>
                        </div>
                        <span className="text-sm text-slate-400">
                          {info.percentage.toFixed(1)}%
                        </span>
                      </div>
                    </div>
                  )
                )}
              </div>
            </div>

            {/* Distributions */}
            <div className="glass-card p-6">
              <h3 className="text-lg font-semibold text-white mb-4">Distribution Analysis</h3>
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {Object.entries(edaData.distributions || {}).map(
                  ([col, info]: [string, any]) => (
                    <div key={col} className="p-3 bg-slate-700/30 rounded-lg">
                      <p className="font-medium text-white">{col}</p>
                      <div className="grid grid-cols-2 gap-2 mt-2 text-sm">
                        <p className="text-slate-400">
                          Skewness: <span className="text-white">{info.skewness?.toFixed(2)}</span>
                        </p>
                        <p className="text-slate-400">
                          Kurtosis: <span className="text-white">{info.kurtosis?.toFixed(2)}</span>
                        </p>
                        <p className="text-slate-400">
                          Normal:{' '}
                          <span className={info.is_normal ? 'text-green-400' : 'text-amber-400'}>
                            {info.is_normal ? 'Yes' : 'No'}
                          </span>
                        </p>
                      </div>
                    </div>
                  )
                )}
              </div>
            </div>
          </div>

          {/* Time Series Decomposition */}
          {decomposition && (
            <div className="glass-card p-6">
              <h3 className="text-lg font-semibold text-white mb-4">
                Time Series Decomposition
              </h3>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div>
                  <p className="text-sm text-slate-400 mb-2">Trend Component</p>
                  <div className="h-40">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={decomposition.dates?.map((d: string, i: number) => ({
                          date: d,
                          value: decomposition.trend?.[i],
                        }))}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                        <XAxis dataKey="date" tick={false} />
                        <YAxis stroke="#9ca3af" fontSize={10} />
                        <Line
                          type="monotone"
                          dataKey="value"
                          stroke="#3b82f6"
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div>
                  <p className="text-sm text-slate-400 mb-2">Seasonal Component</p>
                  <div className="h-40">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={decomposition.dates?.map((d: string, i: number) => ({
                          date: d,
                          value: decomposition.seasonal?.[i],
                        }))}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                        <XAxis dataKey="date" tick={false} />
                        <YAxis stroke="#9ca3af" fontSize={10} />
                        <Line
                          type="monotone"
                          dataKey="value"
                          stroke="#22d3ee"
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4 mt-6">
                <div className="p-4 bg-slate-700/30 rounded-lg text-center">
                  <p className="text-sm text-slate-400">Seasonal Strength</p>
                  <p className="text-2xl font-bold text-cyan-400">
                    {(decomposition.seasonal_strength * 100).toFixed(1)}%
                  </p>
                </div>
                <div className="p-4 bg-slate-700/30 rounded-lg text-center">
                  <p className="text-sm text-slate-400">Trend Strength</p>
                  <p className="text-2xl font-bold text-blue-400">
                    {(decomposition.trend_strength * 100).toFixed(1)}%
                  </p>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {!edaData && !isLoading && (
        <div className="glass-card p-12 text-center">
          <p className="text-slate-400">Select a dataset to view analysis</p>
        </div>
      )}
    </div>
  );
}
