"""
Unit tests for BigQueryConnection class.
"""

import unittest
from unittest.mock import MagicMock, patch, Mock
from bq_pipeline import BigQueryConnection
from bq_pipeline.exceptions import PipelineConnectionError


class TestBigQueryConnection(unittest.TestCase):
    """Test BigQueryConnection functionality."""

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_connection_initialization_with_adc(self, mock_client_class):
        """Test connection initialization with Application Default Credentials."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")

        self.assertEqual(conn.project_id, "test-project")
        self.assertIsNone(conn.credentials_path)

    @patch("bq_pipeline.connections.service_account.Credentials.from_service_account_file")
    @patch("bq_pipeline.connections.bigquery.Client")
    def test_connection_initialization_with_service_account(
        self, mock_client_class, mock_credentials
    ):
        """Test connection initialization with service account credentials."""
        mock_creds = MagicMock()
        mock_credentials.return_value = mock_creds
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(
            project_id="test-project",
            credentials_path="/path/to/creds.json",
        )

        self.assertEqual(conn.credentials_path, "/path/to/creds.json")

        # Access client to trigger credential loading
        _ = conn.client

        # Should have called from_service_account_file
        mock_credentials.assert_called_once_with("/path/to/creds.json")

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_client_property_lazy_initialization(self, mock_client_class):
        """Test that client is lazily initialized."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")

        # Client should not be created yet
        self.assertIsNone(conn._client)

        # Access client property
        client = conn.client

        # Now client should be created
        self.assertIsNotNone(conn._client)
        self.assertEqual(client, mock_client)

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_client_property_returns_same_instance(self, mock_client_class):
        """Test that client property returns the same instance."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")

        client1 = conn.client
        client2 = conn.client

        self.assertIs(client1, client2)

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_connection_close(self, mock_client_class):
        """Test closing the connection."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        client = conn.client

        # Close the connection
        conn.close()

        self.assertIsNone(conn._client)
        mock_client.close.assert_called_once()

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_test_connection_success(self, mock_client_class):
        """Test successful connection test."""
        mock_client = MagicMock()
        mock_client.list_datasets.return_value = [MagicMock()]
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        result = conn.test_connection()

        self.assertTrue(result)
        mock_client.list_datasets.assert_called_once()

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_test_connection_failure(self, mock_client_class):
        """Test failed connection test."""
        mock_client = MagicMock()
        mock_client.list_datasets.side_effect = Exception("Connection failed")
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        result = conn.test_connection()

        self.assertFalse(result)

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_get_dataset(self, mock_client_class):
        """Test getting a dataset."""
        mock_client = MagicMock()
        mock_dataset = MagicMock()
        mock_client.get_dataset.return_value = mock_dataset
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        dataset = conn.get_dataset("test_dataset")

        self.assertEqual(dataset, mock_dataset)
        mock_client.get_dataset.assert_called_once_with("test_dataset")

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_get_dataset_error(self, mock_client_class):
        """Test dataset retrieval error."""
        mock_client = MagicMock()
        mock_client.get_dataset.side_effect = Exception("Dataset not found")
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")

        with self.assertRaises(PipelineConnectionError):
            conn.get_dataset("test_dataset")

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_get_table(self, mock_client_class):
        """Test getting a table."""
        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.get_table.return_value = mock_table
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        table = conn.get_table("test_dataset", "test_table")

        self.assertEqual(table, mock_table)
        mock_client.get_table.assert_called_once_with(
            "test-project.test_dataset.test_table"
        )

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_table_exists_true(self, mock_client_class):
        """Test table exists check returns True."""
        mock_client = MagicMock()
        mock_client.get_table.return_value = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        exists = conn.table_exists("test_dataset", "test_table")

        self.assertTrue(exists)

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_table_exists_false(self, mock_client_class):
        """Test table exists check returns False."""
        mock_client = MagicMock()
        mock_client.get_table.side_effect = Exception("Table not found")
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        exists = conn.table_exists("test_dataset", "test_table")

        self.assertFalse(exists)

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_delete_table(self, mock_client_class):
        """Test deleting a table."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        conn.delete_table("test_dataset", "test_table")

        mock_client.delete_table.assert_called_once_with(
            "test-project.test_dataset.test_table"
        )

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_delete_table_error(self, mock_client_class):
        """Test table deletion error."""
        mock_client = MagicMock()
        mock_client.delete_table.side_effect = Exception("Delete failed")
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")

        with self.assertRaises(PipelineConnectionError):
            conn.delete_table("test_dataset", "test_table")

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_create_dataset_if_not_exists(self, mock_client_class):
        """Test creating a dataset if it doesn't exist."""
        mock_client = MagicMock()
        mock_dataset = MagicMock()
        mock_client.create_dataset.return_value = mock_dataset
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")
        dataset = conn.create_dataset_if_not_exists(
            "test_dataset",
            location="US",
            description="Test dataset",
        )

        self.assertEqual(dataset, mock_dataset)
        mock_client.create_dataset.assert_called_once()

    @patch("bq_pipeline.connections.bigquery.Client")
    def test_get_client_context_manager(self, mock_client_class):
        """Test context manager for client usage."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        conn = BigQueryConnection(project_id="test-project")

        with conn.get_client() as client:
            self.assertEqual(client, mock_client)


if __name__ == "__main__":
    unittest.main()
