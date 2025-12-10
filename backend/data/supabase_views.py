"""
API views for Supabase integration.
"""

import os
import pandas as pd
from datetime import datetime
from django.core.files.base import ContentFile
from rest_framework import status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdminRole
from .models import SupabaseConnection, Dataset
from .supabase_service import SupabaseService


class SupabaseConnectionListView(views.APIView):
    """List and create Supabase connections."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        """List all Supabase connections."""
        connections = SupabaseConnection.objects.filter(
            created_by=request.user
        ).values(
            'id', 'name', 'description', 'supabase_url', 'is_active',
            'last_tested', 'last_test_success', 'cached_tables',
            'created_at', 'updated_at'
        )
        return Response(list(connections))

    def post(self, request):
        """Create a new Supabase connection."""
        data = request.data

        # Validate required fields
        required = ['name', 'supabase_url', 'supabase_key']
        for field in required:
            if field not in data:
                return Response(
                    {'error': f'{field} is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Create connection
        connection = SupabaseConnection.objects.create(
            name=data['name'],
            description=data.get('description', ''),
            supabase_url=data['supabase_url'],
            supabase_key=data['supabase_key'],
            created_by=request.user
        )

        return Response({
            'id': connection.id,
            'name': connection.name,
            'supabase_url': connection.supabase_url,
            'message': 'Connection created successfully'
        }, status=status.HTTP_201_CREATED)


class SupabaseConnectionDetailView(views.APIView):
    """Get, update, or delete a Supabase connection."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request, pk):
        """Get connection details."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )
            return Response({
                'id': connection.id,
                'name': connection.name,
                'description': connection.description,
                'supabase_url': connection.supabase_url,
                'supabase_key_masked': connection.get_masked_key(),
                'is_active': connection.is_active,
                'last_tested': connection.last_tested,
                'last_test_success': connection.last_test_success,
                'last_test_message': connection.last_test_message,
                'cached_tables': connection.cached_tables,
                'created_at': connection.created_at,
                'updated_at': connection.updated_at
            })
        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    def put(self, request, pk):
        """Update connection."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )
            data = request.data

            if 'name' in data:
                connection.name = data['name']
            if 'description' in data:
                connection.description = data['description']
            if 'supabase_url' in data:
                connection.supabase_url = data['supabase_url']
            if 'supabase_key' in data:
                connection.supabase_key = data['supabase_key']
            if 'is_active' in data:
                connection.is_active = data['is_active']

            connection.save()

            return Response({'message': 'Connection updated successfully'})

        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    def delete(self, request, pk):
        """Delete connection."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )
            connection.delete()
            return Response({'message': 'Connection deleted successfully'})
        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class SupabaseTestConnectionView(views.APIView):
    """Test a Supabase connection."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        """Test the connection and update status."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )

            # Test the connection
            service = SupabaseService(
                connection.supabase_url,
                connection.supabase_key
            )
            result = service.test_connection()

            # Update connection status
            connection.last_tested = datetime.now()
            connection.last_test_success = result['success']
            connection.last_test_message = result['message']
            connection.save()

            return Response(result)

        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'message': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SupabaseTablesView(views.APIView):
    """List tables from a Supabase connection."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request, pk):
        """Get available tables."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )

            service = SupabaseService(
                connection.supabase_url,
                connection.supabase_key
            )

            # Try to get table list (may fail without proper permissions)
            tables = service.list_tables()

            # Update cached tables if successful
            if tables:
                connection.cached_tables = tables
                connection.save()

            return Response({
                'tables': tables,
                'message': 'Tables retrieved from cache or schema' if tables else 'Could not retrieve table list. Try specifying table name directly.'
            })

        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SupabaseTableSchemaView(views.APIView):
    """Get schema for a specific table."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request, pk, table_name):
        """Get table schema."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )

            service = SupabaseService(
                connection.supabase_url,
                connection.supabase_key
            )

            schema = service.get_table_schema(table_name)
            row_count = service.get_row_count(table_name)

            return Response({
                'table_name': table_name,
                'columns': schema,
                'row_count': row_count
            })

        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SupabasePreviewDataView(views.APIView):
    """Preview data from a Supabase table."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        """Preview table data."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )
            data = request.data

            table_name = data.get('table_name')
            if not table_name:
                return Response(
                    {'error': 'table_name is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            service = SupabaseService(
                connection.supabase_url,
                connection.supabase_key
            )

            # Fetch preview data
            df = service.fetch_table_data(
                table_name=table_name,
                columns=data.get('columns'),
                filters=data.get('filters'),
                limit=data.get('limit', 100),
                order_by=data.get('order_by'),
                ascending=data.get('ascending', True)
            )

            return Response({
                'table_name': table_name,
                'columns': list(df.columns),
                'row_count': len(df),
                'preview': df.head(100).to_dict(orient='records')
            })

        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SupabaseImportDataView(views.APIView):
    """Import data from Supabase as a Dataset."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        """Import data and create a Dataset."""
        try:
            connection = SupabaseConnection.objects.get(
                pk=pk, created_by=request.user
            )
            data = request.data

            table_name = data.get('table_name')
            dataset_name = data.get('dataset_name', f"Supabase: {table_name}")
            dataset_type = data.get('dataset_type', 'patient')

            if not table_name:
                return Response(
                    {'error': 'table_name is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            service = SupabaseService(
                connection.supabase_url,
                connection.supabase_key
            )

            # Fetch all data from table
            df = service.fetch_table_data(
                table_name=table_name,
                columns=data.get('columns'),
                filters=data.get('filters'),
                order_by=data.get('order_by'),
                ascending=data.get('ascending', True)
            )

            if df.empty:
                return Response(
                    {'error': 'No data found in the table'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Convert DataFrame to CSV
            csv_content = df.to_csv(index=False)

            # Create Dataset
            from django.conf import settings

            filename = f"supabase_{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

            dataset = Dataset.objects.create(
                name=dataset_name,
                description=f"Imported from Supabase table: {table_name}\nConnection: {connection.name}",
                dataset_type=dataset_type,
                uploaded_by=request.user,
                original_filename=filename,
                file_size=len(csv_content.encode('utf-8')),
                row_count=len(df),
                column_count=len(df.columns),
                columns_json=list(df.columns),
                column_types={col: str(df[col].dtype) for col in df.columns},
                status='validated'
            )

            # Save the CSV file
            dataset.file.save(filename, ContentFile(csv_content.encode('utf-8')))

            # Try to detect date column and range
            date_cols = [c for c in df.columns if 'date' in c.lower() or 'time' in c.lower()]
            if date_cols:
                try:
                    date_col = date_cols[0]
                    df[date_col] = pd.to_datetime(df[date_col])
                    dataset.date_column = date_col
                    dataset.date_range_start = df[date_col].min().date()
                    dataset.date_range_end = df[date_col].max().date()
                    dataset.save()
                except Exception:
                    pass

            return Response({
                'message': 'Data imported successfully',
                'dataset_id': dataset.id,
                'dataset_name': dataset.name,
                'row_count': len(df),
                'column_count': len(df.columns)
            }, status=status.HTTP_201_CREATED)

        except SupabaseConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
