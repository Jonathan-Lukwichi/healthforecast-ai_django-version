// User types
export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: 'admin' | 'user';
  organization: string;
  department?: string;
  phone?: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: User;
}

// Dataset types
export interface Dataset {
  id: number;
  name: string;
  description: string;
  dataset_type: 'patient' | 'weather' | 'calendar' | 'reason';
  status: 'pending' | 'validated' | 'error';
  uploaded_by: number;
  uploaded_by_name: string;
  uploaded_at: string;
  original_filename: string;
  file_extension: string;
  file_size: number;
  row_count: number | null;
  column_count: number | null;
  date_range_start: string | null;
  date_range_end: string | null;
  columns_json: string[];
}

export interface ProcessedDataset {
  id: number;
  name: string;
  description: string;
  created_at: string;
  created_by: number;
  created_by_name: string;
  source_datasets: number[];
  source_dataset_names: string[];
  n_lags: number;
  use_aggregated_categories: boolean;
  row_count: number;
  date_range_start: string | null;
  date_range_end: string | null;
  feature_columns: string[];
  target_columns: string[];
  column_groups: ColumnGroups;
}

export interface ColumnGroups {
  date_columns: string[];
  calendar_features: string[];
  weather_features: string[];
  past_arrivals: string[];
  future_targets: string[];
  clinical_categories: { [key: string]: string[] };
}

// Model types
export interface TrainedModel {
  id: number;
  name: string;
  description: string;
  model_type: 'arima' | 'sarimax' | 'xgboost' | 'lstm' | 'ann' | 'ensemble';
  status: 'pending' | 'training' | 'completed' | 'failed';
  created_at: string;
  created_by: number;
  created_by_name: string;
  dataset: number;
  dataset_name: string;
  target_column: string;
  feature_columns: string[];
  horizons: number[];
  train_test_split: number;
  hyperparameters: Record<string, any>;
  metrics: ModelMetrics | null;
  horizon_results: Record<number, ModelMetrics>;
  feature_importance: Record<string, number>;
  training_samples: number | null;
  test_samples: number | null;
  training_time_seconds: number | null;
  training_progress: number;
  is_active: boolean;
  is_production: boolean;
}

export interface ModelMetrics {
  mae: number;
  mse: number;
  rmse: number;
  mape: number | null;
  r2: number;
}

export interface TrainingConfig {
  name: string;
  description?: string;
  dataset_id: number;
  model_type: string;
  target_column: string;
  feature_columns?: string[];
  horizons: number[];
  hyperparameters?: Record<string, any>;
  train_test_split: number;
}

// Forecast types
export interface Forecast {
  id: number;
  model: number;
  model_name: string;
  model_type: string;
  created_at: string;
  forecast_date: string;
  horizon: number;
  total_arrivals: number;
  total_arrivals_rounded: number;
  category_breakdown: Record<string, number>;
  confidence_lower: number | null;
  confidence_upper: number | null;
}

export interface ForecastCard {
  date: string;
  day_name: string;
  predicted_arrivals: number;
  confidence: {
    lower: number | null;
    upper: number | null;
  };
  category_breakdown?: Record<string, number>;
  trend: 'up' | 'down' | 'stable';
  horizon: number;
}

export interface DailyActual {
  id: number;
  date: string;
  total_arrivals: number;
  category_breakdown: Record<string, number>;
}

// Dashboard types
export interface DashboardSummary {
  today_forecast: number | null;
  tomorrow_forecast: number | null;
  weekly_trend: 'up' | 'down' | 'stable';
  model_accuracy: {
    r2: number | null;
    mape: number | null;
  } | null;
  counts: {
    datasets: number;
    processed_datasets: number;
    trained_models: number;
  };
  production_model: {
    id: number;
    name: string;
    type: string;
  } | null;
  forecast_preview: Array<{
    date: string;
    day: string;
    arrivals: number;
  }>;
}

export interface TrendData {
  historical: Array<{
    date: string;
    value: number;
    type: 'actual';
  }>;
  forecasts: Array<{
    date: string;
    value: number;
    type: 'forecast';
    lower: number | null;
    upper: number | null;
  }>;
  day_of_week_averages: Array<{
    day: string;
    average: number;
    count: number;
  }>;
  category_breakdown: Array<{
    category: string;
    count: number;
  }>;
}

// Feature Engineering types
export interface FeatureEngineeringRequest {
  name: string;
  description?: string;
  patient_dataset_id: number;
  weather_dataset_id?: number | null;
  calendar_dataset_id?: number | null;
  reason_dataset_id?: number | null;
  n_lags: number;
  use_aggregated_categories: boolean;
  drop_na_edges: boolean;
}

// API Response types
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
