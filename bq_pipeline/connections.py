"""
BigQuery connection management and helpers.
Provides context-managed access to BigQuery client and dataset/table operations.
"""

import os
from contextlib import contextmanager
from typing import Generator, Optional
from google.cloud import bigquery
from google.oauth2 import service_account

from .exceptions import PipelineConnectionError


class BigQueryConnection:
    """
    Manager for BigQuery client connections.
    Supports both service account and Application Default Credentials (ADC).
    """

    def __init__(
        self,
        project_id: str,
        credentials_path: Optional[str] = None,
    ):
        """
        Initialize BigQuery connection.

        Args:
            project_id: Google Cloud project ID.
            credentials_path: Path to service account JSON file.
                            If None, uses Application Default Credentials.

        Raises:
            PipelineConnectionError: If connection initialization fails.
        """
        self.project_id = project_id
        self.credentials_path = credentials_path
        self._client: Optional[bigquery.Client] = None

    @property
    def client(self) -> bigquery.Client:
        """
        Get or create the BigQuery client.

        Returns:
            bigquery.Client instance.

        Raises:
            PipelineConnectionError: If client creation fails.
        """
        if self._client is None:
            self._client = self._create_client()
        return self._client

    def _create_client(self) -> bigquery.Client:
        """
        Create a BigQuery client.

        Returns:
            Initialized BigQuery client.

        Raises:
            PipelineConnectionError: If client creation fails.
        """
        try:
            if self.credentials_path:
                credentials = service_account.Credentials.from_service_account_file(
                    self.credentials_path
                )
                return bigquery.Client(
                    project=self.project_id,
                    credentials=credentials,
                )
            else:
                return bigquery.Client(project=self.project_id)
        except Exception as e:
            raise PipelineConnectionError(
                f"Failed to create BigQuery client: {str(e)}"
            ) from e

    def close(self) -> None:
        """Close the BigQuery client connection."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def test_connection(self) -> bool:
        """
        Test the BigQuery connection.

        Returns:
            True if connection is successful, False otherwise.
        """
        try:
            self.client.list_datasets(max_results=1)
            return True
        except Exception:
            return False

    @contextmanager
    def get_client(self) -> Generator[bigquery.Client, None, None]:
        """
        Context manager for BigQuery client usage.

        Yields:
            BigQuery client instance.
        """
        try:
            yield self.client
        finally:
            pass

    def get_dataset(self, dataset_id: str) -> bigquery.Dataset:
        """
        Get a BigQuery dataset reference.

        Args:
            dataset_id: Dataset ID.

        Returns:
            BigQuery Dataset object.

        Raises:
            PipelineConnectionError: If dataset retrieval fails.
        """
        try:
            return self.client.get_dataset(dataset_id)
        except Exception as e:
            raise PipelineConnectionError(
                f"Failed to get dataset {dataset_id}: {str(e)}"
            ) from e

    def get_table(self, dataset_id: str, table_id: str) -> bigquery.Table:
        """
        Get a BigQuery table reference.

        Args:
            dataset_id: Dataset ID.
            table_id: Table ID.

        Returns:
            BigQuery Table object.

        Raises:
            PipelineConnectionError: If table retrieval fails.
        """
        try:
            table_id_full = f"{self.project_id}.{dataset_id}.{table_id}"
            return self.client.get_table(table_id_full)
        except Exception as e:
            raise PipelineConnectionError(
                f"Failed to get table {dataset_id}.{table_id}: {str(e)}"
            ) from e

    def create_dataset_if_not_exists(
        self,
        dataset_id: str,
        location: str = "US",
        description: Optional[str] = None,
    ) -> bigquery.Dataset:
        """
        Create a BigQuery dataset if it doesn't already exist.

        Args:
            dataset_id: Dataset ID.
            location: Dataset location (default: US).
            description: Optional dataset description.

        Returns:
            BigQuery Dataset object.

        Raises:
            PipelineConnectionError: If dataset creation fails.
        """
        try:
            dataset_id_full = f"{self.project_id}.{dataset_id}"
            dataset = bigquery.Dataset(dataset_id_full)
            dataset.location = location
            if description:
                dataset.description = description

            dataset = self.client.create_dataset(dataset, exists_ok=True)
            return dataset
        except Exception as e:
            raise PipelineConnectionError(
                f"Failed to create dataset {dataset_id}: {str(e)}"
            ) from e

    def table_exists(self, dataset_id: str, table_id: str) -> bool:
        """
        Check if a table exists.

        Args:
            dataset_id: Dataset ID.
            table_id: Table ID.

        Returns:
            True if table exists, False otherwise.
        """
        try:
            table_id_full = f"{self.project_id}.{dataset_id}.{table_id}"
            self.client.get_table(table_id_full)
            return True
        except Exception:
            return False

    def delete_table(self, dataset_id: str, table_id: str) -> None:
        """
        Delete a BigQuery table.

        Args:
            dataset_id: Dataset ID.
            table_id: Table ID.

        Raises:
            PipelineConnectionError: If table deletion fails.
        """
        try:
            table_id_full = f"{self.project_id}.{dataset_id}.{table_id}"
            self.client.delete_table(table_id_full)
        except Exception as e:
            raise PipelineConnectionError(
                f"Failed to delete table {dataset_id}.{table_id}: {str(e)}"
            ) from e
