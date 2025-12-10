"""
Views for ML model management.
"""

from rest_framework import status, generics, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

try:
    from celery.result import AsyncResult
    CELERY_AVAILABLE = True
except ImportError:
    AsyncResult = None
    CELERY_AVAILABLE = False

from accounts.permissions import IsAdminRole, IsAdminOrReadOnly
from .models import TrainedModel, ModelComparison, CrossValidationResult
from .serializers import (
    TrainedModelListSerializer,
    TrainedModelDetailSerializer,
    TrainModelSerializer,
    TrainingStatusSerializer,
    FeatureImportanceSerializer,
    ModelComparisonSerializer,
    CrossValidationResultSerializer,
    BacktestSerializer,
)
try:
    from tasks.training import train_model_task, backtest_model_task
except ImportError:
    train_model_task = None
    backtest_model_task = None


class TrainedModelListView(generics.ListAPIView):
    """List all trained models."""

    queryset = TrainedModel.objects.all()
    serializer_class = TrainedModelListSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['model_type', 'status', 'is_active', 'created_by', 'dataset']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name', 'training_time_seconds']


class TrainedModelDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a trained model."""

    queryset = TrainedModel.objects.all()
    serializer_class = TrainedModelDetailSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


class TrainModelView(views.APIView):
    """Start model training."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        serializer = TrainModelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        # Create model record
        from data.models import ProcessedDataset
        dataset = ProcessedDataset.objects.get(pk=data['dataset_id'])

        trained_model = TrainedModel.objects.create(
            name=data['name'],
            description=data.get('description', ''),
            model_type=data['model_type'],
            dataset=dataset,
            created_by=request.user,
            target_column=data['target_column'],
            feature_columns=data.get('feature_columns', dataset.feature_columns),
            horizons=data['horizons'],
            train_test_split=data['train_test_split'],
            hyperparameters=data.get('hyperparameters', {}),
            status='pending',
        )

        # Start async training task
        config = {
            'trained_model_id': trained_model.id,
            'dataset_id': data['dataset_id'],
            'model_type': data['model_type'],
            'target_column': data['target_column'],
            'feature_columns': data.get('feature_columns', dataset.feature_columns),
            'horizons': data['horizons'],
            'hyperparameters': data.get('hyperparameters', {}),
            'train_test_split': data['train_test_split'],
        }

        task = train_model_task.delay(config)

        trained_model.celery_task_id = task.id
        trained_model.save()

        return Response({
            'message': 'Training started',
            'model_id': trained_model.id,
            'task_id': task.id,
        }, status=status.HTTP_202_ACCEPTED)


class TrainingStatusView(views.APIView):
    """Get training job status."""

    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        # Try Celery task first
        task_result = AsyncResult(task_id)

        if task_result.state == 'PENDING':
            # Check if model exists
            try:
                model = TrainedModel.objects.get(celery_task_id=task_id)
                return Response({
                    'task_id': task_id,
                    'status': model.status,
                    'progress': model.training_progress,
                    'message': model.training_log.split('\n')[-2] if model.training_log else '',
                })
            except TrainedModel.DoesNotExist:
                return Response({
                    'task_id': task_id,
                    'status': 'pending',
                    'progress': 0,
                })

        elif task_result.state == 'PROGRESS':
            return Response({
                'task_id': task_id,
                'status': 'training',
                'progress': task_result.info.get('progress', 0),
                'message': task_result.info.get('message', ''),
            })

        elif task_result.state == 'SUCCESS':
            return Response({
                'task_id': task_id,
                'status': 'completed',
                'progress': 100,
                'result': task_result.result,
            })

        elif task_result.state == 'FAILURE':
            return Response({
                'task_id': task_id,
                'status': 'failed',
                'progress': 0,
                'message': str(task_result.result),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({
            'task_id': task_id,
            'status': task_result.state.lower(),
            'progress': 0,
        })


class FeatureImportanceView(views.APIView):
    """Get feature importance for a trained model."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            model = TrainedModel.objects.get(pk=pk)
        except TrainedModel.DoesNotExist:
            return Response(
                {'error': 'Model not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        if not model.feature_importance:
            return Response(
                {'error': 'Feature importance not available'},
                status=status.HTTP_404_NOT_FOUND
            )

        features = [
            {'feature': k, 'importance': v}
            for k, v in sorted(
                model.feature_importance.items(),
                key=lambda x: x[1],
                reverse=True
            )
        ]

        return Response({
            'features': features,
            'model_type': model.model_type,
        })


class ModelComparisonListView(generics.ListCreateAPIView):
    """List or create model comparisons."""

    queryset = ModelComparison.objects.all()
    serializer_class = ModelComparisonSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class ModelComparisonDetailView(generics.RetrieveDestroyAPIView):
    """Retrieve or delete a model comparison."""

    queryset = ModelComparison.objects.all()
    serializer_class = ModelComparisonSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


class BacktestView(views.APIView):
    """Run backtesting for a model."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        serializer = BacktestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        task = backtest_model_task.delay(
            model_id=data['model_id'],
            cv_folds=data['cv_folds'],
            cv_type=data['cv_type'],
        )

        return Response({
            'message': 'Backtesting started',
            'task_id': task.id,
        }, status=status.HTTP_202_ACCEPTED)


class CrossValidationResultListView(generics.ListAPIView):
    """List cross-validation results."""

    serializer_class = CrossValidationResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        model_id = self.request.query_params.get('model_id')
        queryset = CrossValidationResult.objects.all()
        if model_id:
            queryset = queryset.filter(model_id=model_id)
        return queryset


class SetProductionModelView(views.APIView):
    """Set a model as the production model."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        try:
            model = TrainedModel.objects.get(pk=pk)
        except TrainedModel.DoesNotExist:
            return Response(
                {'error': 'Model not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        if model.status != 'completed':
            return Response(
                {'error': 'Only completed models can be set as production'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Unset other production models of same type
        TrainedModel.objects.filter(
            model_type=model.model_type,
            is_production=True
        ).update(is_production=False)

        model.is_production = True
        model.save()

        return Response({
            'message': f'{model.name} is now the production model',
            'model_id': model.id,
        })
