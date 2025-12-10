"""
Supabase integration service for fetching external data.
"""

import pandas as pd
from typing import Optional, List, Dict, Any
from supabase import create_client, Client
import logging

logger = logging.getLogger(__name__)


class SupabaseService:
    """Service for connecting to Supabase and fetching data."""

    def __init__(self, url: str, key: str):
        """
        Initialize Supabase client.

        Args:
            url: Supabase project URL
            key: Supabase anon/service key
        """
        self.url = url
        self.key = key
        self._client: Optional[Client] = None

    @property
    def client(self) -> Client:
        """Get or create Supabase client."""
        if self._client is None:
            self._client = create_client(self.url, self.key)
        return self._client

    def test_connection(self) -> Dict[str, Any]:
        """Test the Supabase connection."""
        try:
            # Try to fetch from a system table or just verify connection
            self.client
            return {"success": True, "message": "Connection successful"}
        except Exception as e:
            logger.error(f"Supabase connection failed: {e}")
            return {"success": False, "message": str(e)}

    def list_tables(self) -> List[str]:
        """
        List available tables in Supabase.
        Note: This requires appropriate permissions.
        """
        try:
            # Query information schema for table names
            response = self.client.rpc(
                'get_tables',
                {}
            ).execute()
            return [row['table_name'] for row in response.data] if response.data else []
        except Exception as e:
            logger.warning(f"Could not list tables: {e}")
            # Return empty list if we can't query schema
            return []

    def fetch_table_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        order_by: Optional[str] = None,
        ascending: bool = True
    ) -> pd.DataFrame:
        """
        Fetch data from a Supabase table.

        Args:
            table_name: Name of the table to fetch from
            columns: List of columns to select (None for all)
            filters: Dictionary of column:value filters
            limit: Maximum number of rows to fetch
            order_by: Column to order by
            ascending: Sort order

        Returns:
            DataFrame with the fetched data
        """
        try:
            # Build query
            query = self.client.table(table_name)

            # Select columns
            if columns:
                query = query.select(','.join(columns))
            else:
                query = query.select('*')

            # Apply filters
            if filters:
                for col, val in filters.items():
                    if isinstance(val, list):
                        query = query.in_(col, val)
                    elif isinstance(val, dict):
                        # Handle operators like {'gte': 10, 'lte': 100}
                        for op, v in val.items():
                            if op == 'eq':
                                query = query.eq(col, v)
                            elif op == 'neq':
                                query = query.neq(col, v)
                            elif op == 'gt':
                                query = query.gt(col, v)
                            elif op == 'gte':
                                query = query.gte(col, v)
                            elif op == 'lt':
                                query = query.lt(col, v)
                            elif op == 'lte':
                                query = query.lte(col, v)
                            elif op == 'like':
                                query = query.like(col, v)
                            elif op == 'ilike':
                                query = query.ilike(col, v)
                    else:
                        query = query.eq(col, val)

            # Order
            if order_by:
                query = query.order(order_by, desc=not ascending)

            # Limit
            if limit:
                query = query.limit(limit)

            # Execute query
            response = query.execute()

            if response.data:
                return pd.DataFrame(response.data)
            return pd.DataFrame()

        except Exception as e:
            logger.error(f"Error fetching data from {table_name}: {e}")
            raise

    def fetch_with_query(self, table_name: str, query_params: str) -> pd.DataFrame:
        """
        Fetch data using raw query parameters.

        Args:
            table_name: Name of the table
            query_params: PostgREST query string

        Returns:
            DataFrame with results
        """
        try:
            response = self.client.table(table_name).select(query_params).execute()
            if response.data:
                return pd.DataFrame(response.data)
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"Error with query: {e}")
            raise

    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Get schema information for a table.

        Args:
            table_name: Name of the table

        Returns:
            List of column definitions
        """
        try:
            # Fetch one row to infer schema
            response = self.client.table(table_name).select('*').limit(1).execute()

            if response.data:
                row = response.data[0]
                return [
                    {
                        'name': key,
                        'type': type(value).__name__ if value is not None else 'unknown'
                    }
                    for key, value in row.items()
                ]
            return []
        except Exception as e:
            logger.error(f"Error getting schema for {table_name}: {e}")
            raise

    def get_row_count(self, table_name: str) -> int:
        """Get approximate row count for a table."""
        try:
            response = self.client.table(table_name).select('*', count='exact').limit(0).execute()
            return response.count if response.count else 0
        except Exception as e:
            logger.error(f"Error getting row count: {e}")
            return 0


def get_supabase_service(url: str, key: str) -> SupabaseService:
    """Factory function to create SupabaseService instance."""
    return SupabaseService(url, key)
