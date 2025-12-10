import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.client.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor for token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config;

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            const refreshToken = localStorage.getItem('refresh_token');
            if (refreshToken) {
              const response = await axios.post(`${API_BASE_URL}/auth/token/refresh/`, {
                refresh: refreshToken,
              });
              const { access } = response.data;
              localStorage.setItem('access_token', access);
              originalRequest.headers.Authorization = `Bearer ${access}`;
              return this.client(originalRequest);
            }
          } catch (refreshError) {
            localStorage.removeItem('access_token');
            localStorage.removeItem('refresh_token');
            window.location.href = '/login';
          }
        }

        return Promise.reject(error);
      }
    );
  }

  // Auth
  async login(username: string, password: string) {
    const response = await this.client.post('/auth/login/', { username, password });
    return response.data;
  }

  async register(data: {
    username: string;
    email: string;
    password: string;
    password_confirm: string;
    first_name?: string;
    last_name?: string;
    organization?: string;
  }) {
    const response = await this.client.post('/auth/register/', data);
    return response.data;
  }

  async logout(refreshToken: string) {
    const response = await this.client.post('/auth/logout/', { refresh: refreshToken });
    return response.data;
  }

  async getCurrentUser() {
    const response = await this.client.get('/auth/me/');
    return response.data;
  }

  // Datasets
  async getDatasets(params?: { dataset_type?: string; status?: string }) {
    const response = await this.client.get('/data/datasets/', { params });
    return response.data;
  }

  async uploadDataset(formData: FormData) {
    const response = await this.client.post('/data/datasets/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  }

  async getDatasetPreview(id: number, rows: number = 100) {
    const response = await this.client.get(`/data/datasets/${id}/preview/`, {
      params: { rows },
    });
    return response.data;
  }

  async getDatasetSchema(id: number) {
    const response = await this.client.get(`/data/datasets/${id}/schema/`);
    return response.data;
  }

  async deleteDataset(id: number) {
    const response = await this.client.delete(`/data/datasets/${id}/`);
    return response.data;
  }

  // Processed Datasets
  async getProcessedDatasets() {
    const response = await this.client.get('/data/processed/');
    return response.data;
  }

  async getProcessedDataset(id: number) {
    const response = await this.client.get(`/data/processed/${id}/`);
    return response.data;
  }

  async engineerFeatures(data: {
    name: string;
    description?: string;
    patient_dataset_id: number;
    weather_dataset_id?: number | null;
    calendar_dataset_id?: number | null;
    reason_dataset_id?: number | null;
    n_lags: number;
    use_aggregated_categories: boolean;
    drop_na_edges: boolean;
  }) {
    const response = await this.client.post('/data/features/engineer/', data);
    return response.data;
  }

  async getColumnGroups(processedDatasetId: number) {
    const response = await this.client.get(`/data/features/column-groups/${processedDatasetId}/`);
    return response.data;
  }

  // Models
  async getModels(params?: { model_type?: string; status?: string }) {
    const response = await this.client.get('/models/', { params });
    return response.data;
  }

  async getModel(id: number) {
    const response = await this.client.get(`/models/${id}/`);
    return response.data;
  }

  async trainModel(config: {
    name: string;
    description?: string;
    dataset_id: number;
    model_type: string;
    target_column: string;
    feature_columns?: string[];
    horizons: number[];
    hyperparameters?: Record<string, any>;
    train_test_split: number;
  }) {
    const response = await this.client.post('/models/train/', config);
    return response.data;
  }

  async getTrainingStatus(taskId: string) {
    const response = await this.client.get(`/models/train/${taskId}/status/`);
    return response.data;
  }

  async getFeatureImportance(modelId: number) {
    const response = await this.client.get(`/models/${modelId}/feature-importance/`);
    return response.data;
  }

  async setProductionModel(modelId: number) {
    const response = await this.client.post(`/models/${modelId}/set-production/`);
    return response.data;
  }

  async deleteModel(id: number) {
    const response = await this.client.delete(`/models/${id}/`);
    return response.data;
  }

  // Forecasts
  async generateForecast(data: {
    model_id: number;
    horizons: number[];
    include_categories: boolean;
  }) {
    const response = await this.client.post('/forecast/generate/', data);
    return response.data;
  }

  async getLatestForecasts() {
    const response = await this.client.get('/forecast/latest/');
    return response.data;
  }

  async getForecastCards() {
    const response = await this.client.get('/forecast/cards/');
    return response.data;
  }

  async getForecastHistory(params?: { start_date?: string; end_date?: string }) {
    const response = await this.client.get('/forecast/history/', { params });
    return response.data;
  }

  async getForecastAccuracy() {
    const response = await this.client.get('/forecast/accuracy/');
    return response.data;
  }

  // Dashboard
  async getDashboardSummary() {
    const response = await this.client.get('/dashboard/summary/');
    return response.data;
  }

  async getDashboardTrends(days: number = 30) {
    const response = await this.client.get('/dashboard/trends/', { params: { days } });
    return response.data;
  }

  // Analytics
  async getEDA(datasetId: number) {
    const response = await this.client.get(`/analytics/eda/${datasetId}/`);
    return response.data;
  }

  async getDecomposition(params: {
    dataset_id: number;
    column?: string;
    period?: number;
    method?: string;
  }) {
    const response = await this.client.get('/analytics/decomposition/', { params });
    return response.data;
  }

  async getCorrelations(datasetId: number) {
    const response = await this.client.get('/analytics/correlations/', {
      params: { dataset_id: datasetId },
    });
    return response.data;
  }

  async analyzeFeatureImportance(data: {
    dataset_id: number;
    target_column?: string;
    method?: string;
  }) {
    const response = await this.client.post('/analytics/feature-importance/', data);
    return response.data;
  }

  // Supabase Integration
  async getSupabaseConnections() {
    const response = await this.client.get('/data/supabase/connections/');
    return response.data;
  }

  async createSupabaseConnection(data: {
    name: string;
    description?: string;
    supabase_url: string;
    supabase_key: string;
  }) {
    const response = await this.client.post('/data/supabase/connections/', data);
    return response.data;
  }

  async getSupabaseConnection(id: number) {
    const response = await this.client.get(`/data/supabase/connections/${id}/`);
    return response.data;
  }

  async updateSupabaseConnection(id: number, data: {
    name?: string;
    description?: string;
    supabase_url?: string;
    supabase_key?: string;
    is_active?: boolean;
  }) {
    const response = await this.client.put(`/data/supabase/connections/${id}/`, data);
    return response.data;
  }

  async deleteSupabaseConnection(id: number) {
    const response = await this.client.delete(`/data/supabase/connections/${id}/`);
    return response.data;
  }

  async testSupabaseConnection(id: number) {
    const response = await this.client.post(`/data/supabase/connections/${id}/test/`);
    return response.data;
  }

  async getSupabaseTables(connectionId: number) {
    const response = await this.client.get(`/data/supabase/connections/${connectionId}/tables/`);
    return response.data;
  }

  async getSupabaseTableSchema(connectionId: number, tableName: string) {
    const response = await this.client.get(`/data/supabase/connections/${connectionId}/tables/${tableName}/schema/`);
    return response.data;
  }

  async previewSupabaseData(connectionId: number, data: {
    table_name: string;
    columns?: string[];
    filters?: Record<string, any>;
    limit?: number;
    order_by?: string;
    ascending?: boolean;
  }) {
    const response = await this.client.post(`/data/supabase/connections/${connectionId}/preview/`, data);
    return response.data;
  }

  async importSupabaseData(connectionId: number, data: {
    table_name: string;
    dataset_name?: string;
    dataset_type: string;
    columns?: string[];
    filters?: Record<string, any>;
    order_by?: string;
    ascending?: boolean;
  }) {
    const response = await this.client.post(`/data/supabase/connections/${connectionId}/import/`, data);
    return response.data;
  }
}

export const api = new ApiService();
export default api;
