"""
Views for data management.
"""

import pandas as pd
from django.core.cache import cache
from rest_framework import status, generics, views
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdminRole, IsAdminOrReadOnly
from .models import Dataset, ProcessedDataset
from .serializers import (
    DatasetListSerializer,
    DatasetDetailSerializer,
    DatasetUploadSerializer,
    DatasetPreviewSerializer,
    ProcessedDatasetSerializer,
    FeatureEngineeringSerializer,
    ColumnGroupsSerializer,
)
from .services import DatasetService, FeatureEngineeringService


class DatasetListView(generics.ListAPIView):
    """List all datasets."""

    queryset = Dataset.objects.all()
    serializer_class = DatasetListSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['dataset_type', 'status', 'uploaded_by']
    search_fields = ['name', 'description', 'original_filename']
    ordering_fields = ['uploaded_at', 'name', 'row_count']


class DatasetUploadView(generics.CreateAPIView):
    """Upload a new dataset."""

    serializer_class = DatasetUploadSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dataset = serializer.save()

        # Process and validate the dataset
        service = DatasetService()
        try:
            service.validate_dataset(dataset)
            return Response(
                DatasetDetailSerializer(dataset).data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            dataset.status = 'error'
            dataset.validation_errors = [str(e)]
            dataset.save()
            return Response(
                {
                    'error': str(e),
                    'dataset': DatasetDetailSerializer(dataset).data
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class DatasetDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a dataset."""

    queryset = Dataset.objects.all()
    serializer_class = DatasetDetailSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


class DatasetPreviewView(views.APIView):
    """Preview first N rows of a dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk)
        except Dataset.DoesNotExist:
            return Response(
                {'error': 'Dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        n_rows = int(request.query_params.get('rows', 100))
        n_rows = min(n_rows, 1000)  # Cap at 1000 rows

        # Try cache first
        cache_key = f'dataset_preview_{pk}_{n_rows}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        try:
            service = DatasetService()
            df = service.read_dataset(dataset, nrows=n_rows)

            preview_data = {
                'columns': df.columns.tolist(),
                'data': df.to_dict('records'),
                'total_rows': dataset.row_count or len(df),
                'preview_rows': len(df),
            }

            # Cache for 5 minutes
            cache.set(cache_key, preview_data, 300)

            serializer = DatasetPreviewSerializer(preview_data)
            return Response(serializer.data)

        except Exception as e:
            return Response(
                {'error': f'Failed to read dataset: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DatasetSchemaView(views.APIView):
    """Get column types and statistics for a dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            dataset = Dataset.objects.get(pk=pk)
        except Dataset.DoesNotExist:
            return Response(
                {'error': 'Dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Try cache first
        cache_key = f'dataset_schema_{pk}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        try:
            service = DatasetService()
            schema = service.get_dataset_schema(dataset)

            # Cache for 30 minutes
            cache.set(cache_key, schema, 1800)

            return Response(schema)

        except Exception as e:
            return Response(
                {'error': f'Failed to get schema: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProcessedDatasetListView(generics.ListAPIView):
    """List all processed datasets."""

    queryset = ProcessedDataset.objects.all()
    serializer_class = ProcessedDatasetSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['created_by', 'use_aggregated_categories']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name', 'row_count']


class ProcessedDatasetDetailView(generics.RetrieveDestroyAPIView):
    """Retrieve or delete a processed dataset."""

    queryset = ProcessedDataset.objects.all()
    serializer_class = ProcessedDatasetSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


class ProcessedDatasetDownloadView(views.APIView):
    """Download a processed dataset as CSV or Parquet."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            dataset = ProcessedDataset.objects.get(pk=pk)
        except ProcessedDataset.DoesNotExist:
            return Response(
                {'error': 'Processed dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        format_type = request.data.get('format', 'csv')

        try:
            service = DatasetService()
            file_url = service.export_processed_dataset(
                dataset, format_type=format_type
            )
            return Response({'download_url': file_url})

        except Exception as e:
            return Response(
                {'error': f'Failed to export dataset: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FeatureEngineeringView(views.APIView):
    """Fuse datasets and engineer features."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        serializer = FeatureEngineeringSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            service = FeatureEngineeringService()
            processed_dataset = service.engineer_features(
                user=request.user,
                **serializer.validated_data
            )

            return Response(
                ProcessedDatasetSerializer(processed_dataset).data,
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            return Response(
                {'error': f'Feature engineering failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ColumnGroupsView(views.APIView):
    """Get categorized columns for a processed dataset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            dataset = ProcessedDataset.objects.get(pk=pk)
        except ProcessedDataset.DoesNotExist:
            return Response(
                {'error': 'Processed dataset not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        column_groups = dataset.column_groups
        if not column_groups:
            # Generate column groups if not stored
            service = FeatureEngineeringService()
            column_groups = service.categorize_columns(dataset)

        serializer = ColumnGroupsSerializer(column_groups)
        return Response(serializer.data)
