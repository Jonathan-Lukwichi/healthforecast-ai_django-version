import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import {
  ServerIcon,
  PlusIcon,
  TrashIcon,
  CheckCircleIcon,
  XCircleIcon,
  ArrowPathIcon,
  TableCellsIcon,
  EyeIcon,
  ArrowDownTrayIcon,
  XMarkIcon,
  ChevronRightIcon,
  CloudIcon,
} from '@heroicons/react/24/outline';
import api from '../services/api';

interface SupabaseConnection {
  id: number;
  name: string;
  description: string;
  supabase_url: string;
  is_active: boolean;
  created_at: string;
  last_tested: string | null;
  last_test_success: boolean | null;
  cached_tables: string[];
}

interface TableSchema {
  column_name: string;
  data_type: string;
  is_nullable: string;
}

interface TableData {
  columns: string[];
  data: any[];
  total_rows: number;
}

const SupabaseConnect: React.FC = () => {
  const [connections, setConnections] = useState<SupabaseConnection[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [showTableModal, setShowTableModal] = useState(false);
  const [selectedConnection, setSelectedConnection] = useState<SupabaseConnection | null>(null);
  const [tables, setTables] = useState<string[]>([]);
  const [selectedTable, setSelectedTable] = useState<string | null>(null);
  const [tableSchema, setTableSchema] = useState<TableSchema[]>([]);
  const [tableData, setTableData] = useState<TableData | null>(null);
  const [loadingTables, setLoadingTables] = useState(false);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [testingConnection, setTestingConnection] = useState<number | null>(null);

  // Form state for new connection
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    supabase_url: '',
    supabase_key: '',
  });

  // Import form state
  const [importForm, setImportForm] = useState({
    dataset_name: '',
    dataset_type: 'patient',
  });

  useEffect(() => {
    fetchConnections();
  }, []);

  const fetchConnections = async () => {
    try {
      setLoading(true);
      const data = await api.getSupabaseConnections();
      setConnections(data);
    } catch (error) {
      toast.error('Failed to fetch connections');
    } finally {
      setLoading(false);
    }
  };

  const handleAddConnection = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createSupabaseConnection(formData);
      toast.success('Connection added successfully');
      setShowAddModal(false);
      setFormData({ name: '', description: '', supabase_url: '', supabase_key: '' });
      fetchConnections();
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to add connection');
    }
  };

  const handleTestConnection = async (id: number) => {
    try {
      setTestingConnection(id);
      const result = await api.testSupabaseConnection(id);
      if (result.success) {
        toast.success(`Connection successful! Found ${result.tables?.length || 0} tables`);
      } else {
        toast.error(result.error || 'Connection test failed');
      }
      fetchConnections();
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to test connection');
    } finally {
      setTestingConnection(null);
    }
  };

  const handleDeleteConnection = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this connection?')) return;
    try {
      await api.deleteSupabaseConnection(id);
      toast.success('Connection deleted');
      fetchConnections();
    } catch (error) {
      toast.error('Failed to delete connection');
    }
  };

  const handleBrowseTables = async (connection: SupabaseConnection) => {
    try {
      setSelectedConnection(connection);
      setLoadingTables(true);
      setShowTableModal(true);
      const data = await api.getSupabaseTables(connection.id);
      setTables(data.tables || []);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to fetch tables');
    } finally {
      setLoadingTables(false);
    }
  };

  const handleSelectTable = async (tableName: string) => {
    if (!selectedConnection) return;
    try {
      setSelectedTable(tableName);
      setLoadingPreview(true);

      // Fetch schema and preview in parallel
      const [schemaData, previewData] = await Promise.all([
        api.getSupabaseTableSchema(selectedConnection.id, tableName),
        api.previewSupabaseData(selectedConnection.id, {
          table_name: tableName,
          limit: 50,
        }),
      ]);

      setTableSchema(schemaData.schema || []);
      setTableData(previewData);
      setImportForm({ ...importForm, dataset_name: tableName });
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to load table data');
    } finally {
      setLoadingPreview(false);
    }
  };

  const handleImportData = async () => {
    if (!selectedConnection || !selectedTable) return;
    try {
      setLoadingPreview(true);
      await api.importSupabaseData(selectedConnection.id, {
        table_name: selectedTable,
        dataset_name: importForm.dataset_name,
        dataset_type: importForm.dataset_type,
      });
      toast.success('Data imported successfully! Check your datasets.');
      setShowTableModal(false);
      setSelectedTable(null);
      setTableData(null);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to import data');
    } finally {
      setLoadingPreview(false);
    }
  };

  const closeTableModal = () => {
    setShowTableModal(false);
    setSelectedConnection(null);
    setSelectedTable(null);
    setTables([]);
    setTableSchema([]);
    setTableData(null);
  };

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <CloudIcon className="h-8 w-8 text-emerald-600" />
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Supabase Connections</h1>
            <p className="text-gray-500">Connect to your Supabase databases and import data</p>
          </div>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 transition"
        >
          <PlusIcon className="h-5 w-5" />
          Add Connection
        </button>
      </div>

      {/* Connections Grid */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <ArrowPathIcon className="h-8 w-8 text-gray-400 animate-spin" />
        </div>
      ) : connections.length === 0 ? (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-12 text-center">
          <ServerIcon className="h-16 w-16 text-gray-300 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No connections yet</h3>
          <p className="text-gray-500 mb-6">Add your first Supabase connection to start importing data</p>
          <button
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 transition"
          >
            <PlusIcon className="h-5 w-5" />
            Add Connection
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {connections.map((connection) => (
            <div
              key={connection.id}
              className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 hover:shadow-md transition"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-emerald-100 rounded-lg">
                    <ServerIcon className="h-6 w-6 text-emerald-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">{connection.name}</h3>
                    <p className="text-sm text-gray-500 truncate max-w-[180px]">
                      {connection.supabase_url}
                    </p>
                  </div>
                </div>
                {connection.last_test_success !== null && (
                  connection.last_test_success ? (
                    <CheckCircleIcon className="h-5 w-5 text-green-500" />
                  ) : (
                    <XCircleIcon className="h-5 w-5 text-red-500" />
                  )
                )}
              </div>

              {connection.description && (
                <p className="text-sm text-gray-600 mb-4">{connection.description}</p>
              )}

              {connection.cached_tables.length > 0 && (
                <p className="text-xs text-gray-500 mb-4">
                  {connection.cached_tables.length} tables available
                </p>
              )}

              <div className="flex items-center gap-2 pt-4 border-t border-gray-100">
                <button
                  onClick={() => handleTestConnection(connection.id)}
                  disabled={testingConnection === connection.id}
                  className="flex-1 flex items-center justify-center gap-1 px-3 py-2 text-sm bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition disabled:opacity-50"
                >
                  <ArrowPathIcon className={`h-4 w-4 ${testingConnection === connection.id ? 'animate-spin' : ''}`} />
                  Test
                </button>
                <button
                  onClick={() => handleBrowseTables(connection)}
                  className="flex-1 flex items-center justify-center gap-1 px-3 py-2 text-sm bg-emerald-100 text-emerald-700 rounded-lg hover:bg-emerald-200 transition"
                >
                  <TableCellsIcon className="h-4 w-4" />
                  Browse
                </button>
                <button
                  onClick={() => handleDeleteConnection(connection.id)}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition"
                >
                  <TrashIcon className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Connection Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-bold text-gray-900">Add Supabase Connection</h2>
              <button
                onClick={() => setShowAddModal(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                <XMarkIcon className="h-6 w-6" />
              </button>
            </div>

            <form onSubmit={handleAddConnection}>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Connection Name
                  </label>
                  <input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
                    placeholder="My Supabase Project"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Description (optional)
                  </label>
                  <input
                    type="text"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
                    placeholder="Production database for patient data"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Supabase URL
                  </label>
                  <input
                    type="url"
                    value={formData.supabase_url}
                    onChange={(e) => setFormData({ ...formData, supabase_url: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
                    placeholder="https://xxxx.supabase.co"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    API Key (anon or service_role)
                  </label>
                  <input
                    type="password"
                    value={formData.supabase_key}
                    onChange={(e) => setFormData({ ...formData, supabase_key: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
                    placeholder="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
                    required
                  />
                  <p className="mt-1 text-xs text-gray-500">
                    Find this in your Supabase project settings → API
                  </p>
                </div>
              </div>

              <div className="flex gap-3 mt-6">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 transition"
                >
                  Add Connection
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Table Browser Modal */}
      {showTableModal && selectedConnection && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl max-w-6xl w-full mx-4 max-h-[90vh] overflow-hidden flex flex-col">
            <div className="flex items-center justify-between p-6 border-b border-gray-100">
              <div>
                <h2 className="text-xl font-bold text-gray-900">
                  Browse Tables: {selectedConnection.name}
                </h2>
                <p className="text-sm text-gray-500">{selectedConnection.supabase_url}</p>
              </div>
              <button
                onClick={closeTableModal}
                className="text-gray-400 hover:text-gray-600"
              >
                <XMarkIcon className="h-6 w-6" />
              </button>
            </div>

            <div className="flex-1 flex overflow-hidden">
              {/* Tables List */}
              <div className="w-64 border-r border-gray-100 overflow-y-auto">
                <div className="p-4">
                  <h3 className="text-sm font-medium text-gray-500 mb-2">Tables</h3>
                  {loadingTables ? (
                    <div className="flex items-center justify-center py-8">
                      <ArrowPathIcon className="h-6 w-6 text-gray-400 animate-spin" />
                    </div>
                  ) : tables.length === 0 ? (
                    <p className="text-sm text-gray-400 py-4">No tables found</p>
                  ) : (
                    <div className="space-y-1">
                      {tables.map((table) => (
                        <button
                          key={table}
                          onClick={() => handleSelectTable(table)}
                          className={`w-full flex items-center gap-2 px-3 py-2 text-sm rounded-lg transition ${
                            selectedTable === table
                              ? 'bg-emerald-100 text-emerald-700'
                              : 'text-gray-700 hover:bg-gray-100'
                          }`}
                        >
                          <TableCellsIcon className="h-4 w-4" />
                          <span className="truncate">{table}</span>
                          <ChevronRightIcon className="h-4 w-4 ml-auto" />
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Table Preview */}
              <div className="flex-1 overflow-hidden flex flex-col">
                {selectedTable ? (
                  <>
                    <div className="p-4 border-b border-gray-100 bg-gray-50">
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="font-semibold text-gray-900">{selectedTable}</h3>
                          {tableData && (
                            <p className="text-sm text-gray-500">
                              {tableData.total_rows.toLocaleString()} rows total
                            </p>
                          )}
                        </div>
                        <div className="flex items-center gap-4">
                          <div className="flex items-center gap-2">
                            <input
                              type="text"
                              value={importForm.dataset_name}
                              onChange={(e) => setImportForm({ ...importForm, dataset_name: e.target.value })}
                              className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg w-40"
                              placeholder="Dataset name"
                            />
                            <select
                              value={importForm.dataset_type}
                              onChange={(e) => setImportForm({ ...importForm, dataset_type: e.target.value })}
                              className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg"
                            >
                              <option value="patient">Patient</option>
                              <option value="weather">Weather</option>
                              <option value="calendar">Calendar</option>
                              <option value="reason">Reason</option>
                            </select>
                          </div>
                          <button
                            onClick={handleImportData}
                            disabled={loadingPreview}
                            className="flex items-center gap-2 px-4 py-1.5 bg-emerald-600 text-white text-sm rounded-lg hover:bg-emerald-700 transition disabled:opacity-50"
                          >
                            <ArrowDownTrayIcon className="h-4 w-4" />
                            Import Data
                          </button>
                        </div>
                      </div>
                    </div>

                    {loadingPreview ? (
                      <div className="flex-1 flex items-center justify-center">
                        <ArrowPathIcon className="h-8 w-8 text-gray-400 animate-spin" />
                      </div>
                    ) : tableData ? (
                      <div className="flex-1 overflow-auto p-4">
                        {/* Schema */}
                        {tableSchema.length > 0 && (
                          <div className="mb-4">
                            <h4 className="text-sm font-medium text-gray-700 mb-2">Schema</h4>
                            <div className="flex flex-wrap gap-2">
                              {tableSchema.map((col) => (
                                <span
                                  key={col.column_name}
                                  className="px-2 py-1 bg-gray-100 text-xs rounded text-gray-600"
                                >
                                  {col.column_name}: <span className="text-gray-400">{col.data_type}</span>
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Data Table */}
                        <div className="border border-gray-200 rounded-lg overflow-hidden">
                          <table className="min-w-full divide-y divide-gray-200">
                            <thead className="bg-gray-50">
                              <tr>
                                {tableData.columns.map((col) => (
                                  <th
                                    key={col}
                                    className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                                  >
                                    {col}
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody className="bg-white divide-y divide-gray-200">
                              {tableData.data.map((row, i) => (
                                <tr key={i} className="hover:bg-gray-50">
                                  {tableData.columns.map((col) => (
                                    <td
                                      key={col}
                                      className="px-4 py-2 text-sm text-gray-900 whitespace-nowrap max-w-xs truncate"
                                    >
                                      {row[col] !== null ? String(row[col]) : <span className="text-gray-400">null</span>}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                        <p className="text-xs text-gray-500 mt-2">
                          Showing {tableData.data.length} of {tableData.total_rows.toLocaleString()} rows
                        </p>
                      </div>
                    ) : null}
                  </>
                ) : (
                  <div className="flex-1 flex items-center justify-center">
                    <div className="text-center">
                      <EyeIcon className="h-12 w-12 text-gray-300 mx-auto mb-3" />
                      <p className="text-gray-500">Select a table to preview data</p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SupabaseConnect;
