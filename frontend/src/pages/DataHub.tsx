import React, { useState, useEffect, useRef } from 'react';
import { toast } from 'react-toastify';
import {
  CloudArrowUpIcon,
  TrashIcon,
  EyeIcon,
  DocumentTextIcon,
  CheckCircleIcon,
  ExclamationCircleIcon,
  ClockIcon,
  CircleStackIcon,
} from '@heroicons/react/24/outline';
import api from '../services/api';
import { Dataset } from '../types';

const DATASET_TYPES = [
  { value: 'patient', label: 'Patient Arrivals', color: 'blue' },
  { value: 'weather', label: 'Weather Data', color: 'cyan' },
  { value: 'calendar', label: 'Calendar/Holidays', color: 'green' },
  { value: 'reason', label: 'Reason for Visit', color: 'purple' },
];

export default function DataHub() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [selectedType, setSelectedType] = useState<string>('');
  const [previewDataset, setPreviewDataset] = useState<Dataset | null>(null);
  const [previewData, setPreviewData] = useState<any>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    loadDatasets();
  }, []);

  const loadDatasets = async () => {
    try {
      const data = await api.getDatasets();
      setDatasets(data.results || data);
    } catch (error) {
      toast.error('Failed to load datasets');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedType) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('name', file.name.replace(/\.[^/.]+$/, ''));
    formData.append('dataset_type', selectedType);

    try {
      await api.uploadDataset(formData);
      toast.success('Dataset uploaded successfully');
      loadDatasets();
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Upload failed');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this dataset?')) return;

    try {
      await api.deleteDataset(id);
      toast.success('Dataset deleted');
      loadDatasets();
    } catch (error) {
      toast.error('Failed to delete dataset');
    }
  };

  const handlePreview = async (dataset: Dataset) => {
    setPreviewDataset(dataset);
    try {
      const data = await api.getDatasetPreview(dataset.id, 50);
      setPreviewData(data);
    } catch (error) {
      toast.error('Failed to load preview');
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'validated':
        return <CheckCircleIcon className="w-5 h-5 text-green-400" />;
      case 'error':
        return <ExclamationCircleIcon className="w-5 h-5 text-red-400" />;
      default:
        return <ClockIcon className="w-5 h-5 text-amber-400" />;
    }
  };

  const getTypeColor = (type: string) => {
    const typeConfig = DATASET_TYPES.find((t) => t.value === type);
    return typeConfig?.color || 'slate';
  };

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white">Data Hub</h1>
          <p className="text-slate-400 mt-1">Upload and manage datasets</p>
        </div>
      </div>

      {/* Upload Section */}
      <div className="glass-card p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Upload Dataset</h3>
        <div className="flex flex-wrap gap-4">
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="input-field w-48"
          >
            <option value="">Select type...</option>
            {DATASET_TYPES.map((type) => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>

          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.parquet"
            onChange={handleFileUpload}
            disabled={!selectedType || isUploading}
            className="hidden"
            id="file-upload"
          />
          <label
            htmlFor="file-upload"
            className={`btn-primary flex items-center cursor-pointer ${
              !selectedType || isUploading ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            {isUploading ? (
              <div className="spinner w-5 h-5 mr-2"></div>
            ) : (
              <CloudArrowUpIcon className="w-5 h-5 mr-2" />
            )}
            {isUploading ? 'Uploading...' : 'Choose File'}
          </label>
        </div>
        <p className="text-sm text-slate-400 mt-3">
          Supported formats: CSV, Excel (.xlsx), Parquet. Max size: 50MB
        </p>
      </div>

      {/* Datasets by Type */}
      {DATASET_TYPES.map((type) => {
        const typeDatasets = datasets.filter((d) => d.dataset_type === type.value);
        if (typeDatasets.length === 0) return null;

        return (
          <div key={type.value} className="glass-card p-6">
            <div className="flex items-center mb-4">
              <div className={`w-3 h-3 rounded-full bg-${type.color}-500 mr-3`}></div>
              <h3 className="text-lg font-semibold text-white">{type.label}</h3>
              <span className="ml-2 text-sm text-slate-400">
                ({typeDatasets.length} datasets)
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Status</th>
                    <th>Rows</th>
                    <th>Columns</th>
                    <th>Date Range</th>
                    <th>Uploaded</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {typeDatasets.map((dataset) => (
                    <tr key={dataset.id}>
                      <td>
                        <div className="flex items-center">
                          <DocumentTextIcon className="w-5 h-5 text-slate-400 mr-2" />
                          <div>
                            <p className="font-medium text-white">{dataset.name}</p>
                            <p className="text-xs text-slate-400">
                              {dataset.original_filename}
                            </p>
                          </div>
                        </div>
                      </td>
                      <td>
                        <div className="flex items-center">
                          {getStatusIcon(dataset.status)}
                          <span className="ml-2 capitalize">{dataset.status}</span>
                        </div>
                      </td>
                      <td>{dataset.row_count?.toLocaleString() || '--'}</td>
                      <td>{dataset.column_count || '--'}</td>
                      <td>
                        {dataset.date_range_start && dataset.date_range_end
                          ? `${dataset.date_range_start} to ${dataset.date_range_end}`
                          : '--'}
                      </td>
                      <td>
                        {new Date(dataset.uploaded_at).toLocaleDateString()}
                      </td>
                      <td>
                        <div className="flex items-center space-x-2">
                          <button
                            onClick={() => handlePreview(dataset)}
                            className="p-2 text-slate-400 hover:text-white hover:bg-slate-700 rounded-lg transition-colors"
                            title="Preview"
                          >
                            <EyeIcon className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(dataset.id)}
                            className="p-2 text-slate-400 hover:text-red-400 hover:bg-slate-700 rounded-lg transition-colors"
                            title="Delete"
                          >
                            <TrashIcon className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        );
      })}

      {datasets.length === 0 && !isLoading && (
        <div className="glass-card p-12 text-center">
          <CircleStackIcon className="w-16 h-16 text-slate-600 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-white mb-2">No datasets yet</h3>
          <p className="text-slate-400">
            Upload your first dataset to get started
          </p>
        </div>
      )}

      {/* Preview Modal */}
      {previewDataset && previewData && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="glass-card w-full max-w-6xl max-h-[80vh] overflow-hidden">
            <div className="p-4 border-b border-slate-700 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-white">
                Preview: {previewDataset.name}
              </h3>
              <button
                onClick={() => {
                  setPreviewDataset(null);
                  setPreviewData(null);
                }}
                className="text-slate-400 hover:text-white"
              >
                &times;
              </button>
            </div>
            <div className="p-4 overflow-auto max-h-[calc(80vh-60px)]">
              <table className="data-table text-xs">
                <thead>
                  <tr>
                    {previewData.columns.map((col: string) => (
                      <th key={col}>{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {previewData.data.slice(0, 50).map((row: any, idx: number) => (
                    <tr key={idx}>
                      {previewData.columns.map((col: string) => (
                        <td key={col}>{String(row[col] ?? '')}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="text-sm text-slate-400 mt-4">
                Showing {Math.min(50, previewData.data.length)} of{' '}
                {previewData.total_rows} rows
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
