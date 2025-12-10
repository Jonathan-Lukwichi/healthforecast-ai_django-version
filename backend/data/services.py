"""
Service classes for data processing and feature engineering.
"""

import os
import re
import time
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple
from django.conf import settings
from django.core.files.base import ContentFile

from .models import Dataset, ProcessedDataset, DataFusionLog


# Clinical categories mapping
CLINICAL_CATEGORIES = settings.CLINICAL_CATEGORIES


class DatasetService:
    """Service for dataset operations."""

    DATE_COLUMN_PATTERNS = [
        'datetime', 'date', 'timestamp', 'ds', 'time', 'day'
    ]

    def read_dataset(
        self,
        dataset: Dataset,
        nrows: Optional[int] = None
    ) -> pd.DataFrame:
        """Read a dataset file into a DataFrame."""
        file_path = dataset.file.path
        ext = os.path.splitext(file_path)[1].lower()

        read_kwargs = {}
        if nrows:
            read_kwargs['nrows'] = nrows

        if ext == '.csv':
            df = pd.read_csv(file_path, **read_kwargs)
        elif ext == '.xlsx':
            df = pd.read_excel(file_path, **read_kwargs)
        elif ext == '.parquet':
            df = pd.read_parquet(file_path)
            if nrows:
                df = df.head(nrows)
        else:
            raise ValueError(f"Unsupported file format: {ext}")

        return df

    def detect_date_column(self, df: pd.DataFrame) -> Optional[str]:
        """Detect the date column in a DataFrame."""
        # Check column names first
        for col in df.columns:
            col_lower = col.lower()
            for pattern in self.DATE_COLUMN_PATTERNS:
                if pattern in col_lower:
                    return col

        # Try to parse columns as dates
        for col in df.columns:
            try:
                pd.to_datetime(df[col].head(100))
                return col
            except (ValueError, TypeError):
                continue

        return None

    def validate_dataset(self, dataset: Dataset) -> bool:
        """Validate a dataset and update its metadata."""
        try:
            df = self.read_dataset(dataset)

            # Basic statistics
            dataset.row_count = len(df)
            dataset.column_count = len(df.columns)
            dataset.columns_json = df.columns.tolist()

            # Detect column types
            column_types = {}
            for col in df.columns:
                dtype = str(df[col].dtype)
                if 'int' in dtype:
                    column_types[col] = 'integer'
                elif 'float' in dtype:
                    column_types[col] = 'float'
                elif 'datetime' in dtype:
                    column_types[col] = 'datetime'
                elif 'bool' in dtype:
                    column_types[col] = 'boolean'
                else:
                    column_types[col] = 'string'
            dataset.column_types = column_types

            # Detect date column and range
            date_col = self.detect_date_column(df)
            if date_col:
                dataset.date_column = date_col
                dates = pd.to_datetime(df[date_col])
                dataset.date_range_start = dates.min().date()
                dataset.date_range_end = dates.max().date()

            dataset.status = 'validated'
            dataset.validation_errors = []
            dataset.save()
            return True

        except Exception as e:
            dataset.status = 'error'
            dataset.validation_errors = [str(e)]
            dataset.save()
            raise

    def get_dataset_schema(self, dataset: Dataset) -> Dict[str, Any]:
        """Get detailed schema information for a dataset."""
        df = self.read_dataset(dataset)

        schema = {
            'columns': [],
            'row_count': len(df),
            'memory_usage': df.memory_usage(deep=True).sum(),
        }

        for col in df.columns:
            col_info = {
                'name': col,
                'dtype': str(df[col].dtype),
                'non_null_count': df[col].notna().sum(),
                'null_count': df[col].isna().sum(),
                'null_percentage': (df[col].isna().sum() / len(df)) * 100,
                'unique_count': df[col].nunique(),
            }

            # Add statistics for numeric columns
            if pd.api.types.is_numeric_dtype(df[col]):
                col_info.update({
                    'min': float(df[col].min()) if not pd.isna(df[col].min()) else None,
                    'max': float(df[col].max()) if not pd.isna(df[col].max()) else None,
                    'mean': float(df[col].mean()) if not pd.isna(df[col].mean()) else None,
                    'std': float(df[col].std()) if not pd.isna(df[col].std()) else None,
                    'median': float(df[col].median()) if not pd.isna(df[col].median()) else None,
                })

            # Add sample values
            col_info['sample_values'] = df[col].dropna().head(5).tolist()

            schema['columns'].append(col_info)

        return schema

    def export_processed_dataset(
        self,
        dataset: ProcessedDataset,
        format_type: str = 'csv'
    ) -> str:
        """Export a processed dataset to a file."""
        df = pd.read_parquet(dataset.parquet_file.path)

        export_dir = os.path.join(settings.MEDIA_ROOT, 'exports')
        os.makedirs(export_dir, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{dataset.name.replace(' ', '_')}_{timestamp}"

        if format_type == 'csv':
            file_path = os.path.join(export_dir, f"{filename}.csv")
            df.to_csv(file_path, index=False)
        elif format_type == 'parquet':
            file_path = os.path.join(export_dir, f"{filename}.parquet")
            df.to_parquet(file_path, index=False)
        else:
            raise ValueError(f"Unsupported export format: {format_type}")

        return file_path.replace(str(settings.MEDIA_ROOT), settings.MEDIA_URL)


class FeatureEngineeringService:
    """Service for feature engineering operations."""

    def engineer_features(
        self,
        user,
        name: str,
        patient_dataset_id: int,
        weather_dataset_id: Optional[int] = None,
        calendar_dataset_id: Optional[int] = None,
        reason_dataset_id: Optional[int] = None,
        n_lags: int = 7,
        use_aggregated_categories: bool = True,
        drop_na_edges: bool = True,
        description: str = '',
    ) -> ProcessedDataset:
        """
        Fuse datasets and create lag features.

        Steps:
        1. Load all datasets
        2. Detect and normalize date columns
        3. Merge datasets on date
        4. Create lag features (ED_1, ED_2, ..., ED_n)
        5. Create target features (Target_1, Target_2, ..., Target_n)
        6. Aggregate clinical categories if requested
        7. Drop NA rows if requested
        8. Save as parquet
        """
        start_time = time.time()
        dataset_service = DatasetService()

        # Load datasets
        patient_ds = Dataset.objects.get(pk=patient_dataset_id)
        patient_df = dataset_service.read_dataset(patient_ds)

        # Initialize fusion log
        fusion_log_data = {
            'patient_dataset': patient_ds,
            'initial_row_count': len(patient_df),
            'merge_warnings': [],
        }

        # Normalize date column
        date_col = patient_ds.date_column or dataset_service.detect_date_column(patient_df)
        if not date_col:
            raise ValueError("Could not detect date column in patient dataset")

        patient_df[date_col] = pd.to_datetime(patient_df[date_col])
        patient_df = patient_df.sort_values(date_col)

        # Rename to standard Date column
        if date_col != 'Date':
            patient_df = patient_df.rename(columns={date_col: 'Date'})

        merged_df = patient_df.copy()

        # Merge weather data if provided
        if weather_dataset_id:
            weather_ds = Dataset.objects.get(pk=weather_dataset_id)
            weather_df = dataset_service.read_dataset(weather_ds)
            weather_date_col = weather_ds.date_column or dataset_service.detect_date_column(weather_df)

            if weather_date_col:
                weather_df[weather_date_col] = pd.to_datetime(weather_df[weather_date_col])
                if weather_date_col != 'Date':
                    weather_df = weather_df.rename(columns={weather_date_col: 'Date'})

                # Remove duplicate Date column if exists
                weather_cols = [c for c in weather_df.columns if c != 'Date' or c not in merged_df.columns]
                merged_df = merged_df.merge(weather_df[weather_cols + ['Date']], on='Date', how='left')
                fusion_log_data['weather_dataset'] = weather_ds

        # Merge calendar data if provided
        if calendar_dataset_id:
            calendar_ds = Dataset.objects.get(pk=calendar_dataset_id)
            calendar_df = dataset_service.read_dataset(calendar_ds)
            calendar_date_col = calendar_ds.date_column or dataset_service.detect_date_column(calendar_df)

            if calendar_date_col:
                calendar_df[calendar_date_col] = pd.to_datetime(calendar_df[calendar_date_col])
                if calendar_date_col != 'Date':
                    calendar_df = calendar_df.rename(columns={calendar_date_col: 'Date'})

                calendar_cols = [c for c in calendar_df.columns if c != 'Date' or c not in merged_df.columns]
                merged_df = merged_df.merge(calendar_df[calendar_cols + ['Date']], on='Date', how='left')
                fusion_log_data['calendar_dataset'] = calendar_ds

        # Merge reason data if provided
        reason_columns = []
        if reason_dataset_id:
            reason_ds = Dataset.objects.get(pk=reason_dataset_id)
            reason_df = dataset_service.read_dataset(reason_ds)
            reason_date_col = reason_ds.date_column or dataset_service.detect_date_column(reason_df)

            if reason_date_col:
                reason_df[reason_date_col] = pd.to_datetime(reason_df[reason_date_col])
                if reason_date_col != 'Date':
                    reason_df = reason_df.rename(columns={reason_date_col: 'Date'})

                reason_columns = [c for c in reason_df.columns if c != 'Date']
                merged_df = merged_df.merge(reason_df, on='Date', how='left')
                fusion_log_data['reason_dataset'] = reason_ds

        # Detect the arrivals column
        arrivals_col = self._detect_arrivals_column(merged_df)
        if not arrivals_col:
            raise ValueError("Could not detect arrivals column. Expected 'Total_Arrivals' or similar.")

        # Create lag features for total arrivals
        for lag in range(1, n_lags + 1):
            merged_df[f'ED_{lag}'] = merged_df[arrivals_col].shift(lag)

        # Create target features (future values)
        for horizon in range(1, n_lags + 1):
            merged_df[f'Target_{horizon}'] = merged_df[arrivals_col].shift(-horizon)

        # Aggregate clinical categories if requested
        category_columns = {}
        if use_aggregated_categories and reason_columns:
            for category, conditions in CLINICAL_CATEGORIES.items():
                # Find matching columns
                matching_cols = [c for c in reason_columns if c.lower() in [cond.lower() for cond in conditions]]
                if matching_cols:
                    merged_df[category] = merged_df[matching_cols].sum(axis=1)

                    # Create lag features for each category
                    for lag in range(1, n_lags + 1):
                        col_name = f'{category}_{lag}'
                        merged_df[col_name] = merged_df[category].shift(lag)
                        if category not in category_columns:
                            category_columns[category] = []
                        category_columns[category].append(col_name)

        # Drop NA rows at edges if requested
        if drop_na_edges:
            rows_before = len(merged_df)
            merged_df = merged_df.dropna()
            fusion_log_data['dropped_rows'] = rows_before - len(merged_df)

        fusion_log_data['final_row_count'] = len(merged_df)

        # Identify column groups
        column_groups = self._categorize_columns_from_df(merged_df, n_lags, category_columns)

        # Save as parquet
        parquet_filename = f"processed_{name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.parquet"
        parquet_path = os.path.join(settings.MEDIA_ROOT, 'processed', parquet_filename)
        os.makedirs(os.path.dirname(parquet_path), exist_ok=True)
        merged_df.to_parquet(parquet_path, index=False)

        # Create ProcessedDataset
        processed_dataset = ProcessedDataset.objects.create(
            name=name,
            description=description,
            created_by=user,
            n_lags=n_lags,
            use_aggregated_categories=use_aggregated_categories,
            drop_na_edges=drop_na_edges,
            feature_config={
                'arrivals_column': arrivals_col,
                'reason_columns': reason_columns,
            },
            row_count=len(merged_df),
            date_range_start=merged_df['Date'].min().date() if 'Date' in merged_df.columns else None,
            date_range_end=merged_df['Date'].max().date() if 'Date' in merged_df.columns else None,
            feature_columns=column_groups.get('all_features', []),
            target_columns=column_groups.get('future_targets', []),
            all_columns=merged_df.columns.tolist(),
            column_groups=column_groups,
        )

        # Save parquet file
        with open(parquet_path, 'rb') as f:
            processed_dataset.parquet_file.save(parquet_filename, ContentFile(f.read()))
        processed_dataset.file_size = os.path.getsize(parquet_path)
        processed_dataset.save()

        # Add source datasets
        processed_dataset.source_datasets.add(patient_ds)
        if weather_dataset_id:
            processed_dataset.source_datasets.add(Dataset.objects.get(pk=weather_dataset_id))
        if calendar_dataset_id:
            processed_dataset.source_datasets.add(Dataset.objects.get(pk=calendar_dataset_id))
        if reason_dataset_id:
            processed_dataset.source_datasets.add(Dataset.objects.get(pk=reason_dataset_id))

        # Create fusion log
        fusion_log_data['processed_dataset'] = processed_dataset
        fusion_log_data['processing_time_seconds'] = time.time() - start_time
        DataFusionLog.objects.create(**fusion_log_data)

        # Clean up temporary file
        if os.path.exists(parquet_path):
            os.remove(parquet_path)

        return processed_dataset

    def _detect_arrivals_column(self, df: pd.DataFrame) -> Optional[str]:
        """Detect the total arrivals column."""
        patterns = ['total_arrivals', 'arrivals', 'total', 'count', 'ed_arrivals']
        for col in df.columns:
            col_lower = col.lower().replace(' ', '_')
            for pattern in patterns:
                if pattern in col_lower:
                    return col
        return None

    def _categorize_columns_from_df(
        self,
        df: pd.DataFrame,
        n_lags: int,
        category_columns: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        """Categorize columns from DataFrame."""
        columns = df.columns.tolist()

        date_columns = [c for c in columns if 'date' in c.lower() or 'time' in c.lower()]

        calendar_features = [c for c in columns if any(
            pattern in c.lower() for pattern in
            ['day_of_week', 'is_weekend', 'holiday', 'moon', 'month', 'year', 'week']
        )]

        weather_features = [c for c in columns if any(
            pattern in c.lower() for pattern in
            ['temp', 'wind', 'precip', 'mslp', 'humidity', 'pressure']
        )]

        past_arrivals = [f'ED_{i}' for i in range(1, n_lags + 1) if f'ED_{i}' in columns]
        future_targets = [f'Target_{i}' for i in range(1, n_lags + 1) if f'Target_{i}' in columns]

        # All feature columns (excluding date and targets)
        all_features = [c for c in columns if c not in date_columns + future_targets]

        return {
            'date_columns': date_columns,
            'calendar_features': calendar_features,
            'weather_features': weather_features,
            'past_arrivals': past_arrivals,
            'future_targets': future_targets,
            'clinical_categories': category_columns,
            'all_features': all_features,
        }

    def categorize_columns(self, dataset: ProcessedDataset) -> Dict[str, Any]:
        """Get categorized columns for an existing processed dataset."""
        if dataset.column_groups:
            return dataset.column_groups

        df = pd.read_parquet(dataset.parquet_file.path)
        return self._categorize_columns_from_df(
            df,
            dataset.n_lags,
            {}  # Category columns would need to be reconstructed
        )
