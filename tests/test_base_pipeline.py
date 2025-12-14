"""
Unit tests for the BasePipeline class and orchestration logic.
"""

import unittest
from unittest.mock import MagicMock, patch, Mock
from bq_pipeline import (
    BasePipeline,
    PipelineContext,
    PipelineResult,
    PipelineSetupError,
    PipelineExtractionError,
    PipelineTransformationError,
    PipelineLoadError,
)


class SimplePipeline(BasePipeline):
    """Simple test pipeline implementation."""

    def setup(self, context: PipelineContext) -> None:
        """Setup implementation for testing."""
        pass

    def extract(self, context: PipelineContext):
        """Extract implementation for testing."""
        return [1, 2, 3, 4, 5]

    def transform(self, context: PipelineContext, data):
        """Transform implementation for testing."""
        return [x * 2 for x in data]

    def load(self, context: PipelineContext, data) -> int:
        """Load implementation for testing."""
        return len(data)

    def teardown(self, context: PipelineContext) -> None:
        """Teardown implementation for testing."""
        pass


class FailingSetupPipeline(BasePipeline):
    """Pipeline that fails during setup."""

    def setup(self, context: PipelineContext) -> None:
        raise RuntimeError("Setup failed")

    def extract(self, context: PipelineContext):
        return []

    def transform(self, context: PipelineContext, data):
        return []

    def load(self, context: PipelineContext, data) -> int:
        return 0

    def teardown(self, context: PipelineContext) -> None:
        pass


class FailingExtractionPipeline(BasePipeline):
    """Pipeline that fails during extraction."""

    def setup(self, context: PipelineContext) -> None:
        pass

    def extract(self, context: PipelineContext):
        raise RuntimeError("Extraction failed")

    def transform(self, context: PipelineContext, data):
        return []

    def load(self, context: PipelineContext, data) -> int:
        return 0

    def teardown(self, context: PipelineContext) -> None:
        pass


class FailingTransformPipeline(BasePipeline):
    """Pipeline that fails during transformation."""

    def setup(self, context: PipelineContext) -> None:
        pass

    def extract(self, context: PipelineContext):
        return [1, 2, 3]

    def transform(self, context: PipelineContext, data):
        raise RuntimeError("Transform failed")

    def load(self, context: PipelineContext, data) -> int:
        return 0

    def teardown(self, context: PipelineContext) -> None:
        pass


class FailingLoadPipeline(BasePipeline):
    """Pipeline that fails during loading."""

    def setup(self, context: PipelineContext) -> None:
        pass

    def extract(self, context: PipelineContext):
        return [1, 2, 3]

    def transform(self, context: PipelineContext, data):
        return [x * 2 for x in data]

    def load(self, context: PipelineContext, data) -> int:
        raise RuntimeError("Load failed")

    def teardown(self, context: PipelineContext) -> None:
        pass


class FailingTeardownPipeline(BasePipeline):
    """Pipeline that fails during teardown."""

    def setup(self, context: PipelineContext) -> None:
        pass

    def extract(self, context: PipelineContext):
        return [1, 2, 3]

    def transform(self, context: PipelineContext, data):
        return [x * 2 for x in data]

    def load(self, context: PipelineContext, data) -> int:
        return len(data)

    def teardown(self, context: PipelineContext) -> None:
        raise RuntimeError("Teardown failed")


class TestBasePipelineOrchestration(unittest.TestCase):
    """Test pipeline orchestration and lifecycle hooks."""

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_successful_pipeline_run(self, mock_connection_class):
        """Test successful execution of all pipeline stages."""
        pipeline = SimplePipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertTrue(result.success)
        self.assertGreater(result.execution_time_seconds, 0)
        self.assertEqual(result.rows_extracted, 5)
        self.assertEqual(result.rows_transformed, 5)
        self.assertEqual(result.rows_loaded, 5)
        self.assertEqual(len(result.errors), 0)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_stage_timing_captured(self, mock_connection_class):
        """Test that stage execution times are captured."""
        pipeline = SimplePipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertIn("setup", result.stage_times)
        self.assertIn("extract", result.stage_times)
        self.assertIn("transform", result.stage_times)
        self.assertIn("load", result.stage_times)
        self.assertIn("teardown", result.stage_times)

        for stage_time in result.stage_times.values():
            self.assertGreaterEqual(stage_time, 0)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_setup_failure(self, mock_connection_class):
        """Test that setup errors are captured."""
        pipeline = FailingSetupPipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertFalse(result.success)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("Setup failed", result.errors[0])

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_extraction_failure(self, mock_connection_class):
        """Test that extraction errors are captured."""
        pipeline = FailingExtractionPipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertFalse(result.success)
        self.assertGreater(len(result.errors), 0)
        error_messages = " ".join(result.errors)
        self.assertIn("Extraction failed", error_messages)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_transform_failure(self, mock_connection_class):
        """Test that transformation errors are captured."""
        pipeline = FailingTransformPipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertFalse(result.success)
        self.assertGreater(len(result.errors), 0)
        error_messages = " ".join(result.errors)
        self.assertIn("Transformation failed", error_messages)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_load_failure(self, mock_connection_class):
        """Test that load errors are captured."""
        pipeline = FailingLoadPipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertFalse(result.success)
        self.assertGreater(len(result.errors), 0)
        error_messages = " ".join(result.errors)
        self.assertIn("Loading failed", error_messages)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_teardown_failure(self, mock_connection_class):
        """Test that teardown errors are captured but don't prevent result."""
        pipeline = FailingTeardownPipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        # Pipeline should still run but teardown error should be recorded
        self.assertFalse(result.success)
        error_messages = " ".join(result.errors)
        self.assertIn("Teardown failed", error_messages)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_teardown_called_on_error(self, mock_connection_class):
        """Test that teardown is called even when an error occurs."""
        teardown_called = []

        class TrackingPipeline(BasePipeline):
            def setup(self, context: PipelineContext) -> None:
                pass

            def extract(self, context: PipelineContext):
                raise RuntimeError("Extract error")

            def transform(self, context: PipelineContext, data):
                return []

            def load(self, context: PipelineContext, data) -> int:
                return 0

            def teardown(self, context: PipelineContext) -> None:
                teardown_called.append(True)

        pipeline = TrackingPipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertFalse(result.success)
        self.assertTrue(teardown_called)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_context_initialization(self, mock_connection_class):
        """Test that pipeline context is properly initialized."""

        class ContextCapturePipeline(BasePipeline):
            captured_context = None

            def setup(self, context: PipelineContext) -> None:
                ContextCapturePipeline.captured_context = context

            def extract(self, context: PipelineContext):
                return []

            def transform(self, context: PipelineContext, data):
                return []

            def load(self, context: PipelineContext, data) -> int:
                return 0

            def teardown(self, context: PipelineContext) -> None:
                pass

        pipeline = ContextCapturePipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        context = ContextCapturePipeline.captured_context
        self.assertIsNotNone(context)
        self.assertEqual(context.project_id, "test-project")
        self.assertEqual(context.dataset_id, "test_dataset")
        self.assertIsNotNone(context.pipeline_id)
        self.assertIsNotNone(context.timestamp)

    @patch("bq_pipeline.base.BigQueryConnection")
    def test_result_metrics(self, mock_connection_class):
        """Test that result metrics are properly populated."""
        pipeline = SimplePipeline(
            project_id="test-project",
            dataset_id="test_dataset",
        )

        result = pipeline.run()

        self.assertIsInstance(result, PipelineResult)
        self.assertTrue(result.success)
        self.assertGreater(result.execution_time_seconds, 0)
        self.assertGreaterEqual(result.rows_extracted, 0)
        self.assertGreaterEqual(result.rows_transformed, 0)
        self.assertGreaterEqual(result.rows_loaded, 0)
        self.assertIsInstance(result.errors, list)
        self.assertIsInstance(result.warnings, list)
        self.assertIsInstance(result.stage_times, dict)


class TestPipelineResultDataclass(unittest.TestCase):
    """Test PipelineResult dataclass functionality."""

    def test_result_creation(self):
        """Test creating a PipelineResult."""
        result = PipelineResult(
            success=True,
            execution_time_seconds=1.5,
            rows_extracted=100,
            rows_transformed=100,
            rows_loaded=100,
        )

        self.assertTrue(result.success)
        self.assertEqual(result.execution_time_seconds, 1.5)
        self.assertEqual(result.rows_extracted, 100)

    def test_result_default_values(self):
        """Test PipelineResult default values."""
        result = PipelineResult(
            success=False,
            execution_time_seconds=0.0,
        )

        self.assertEqual(result.rows_extracted, 0)
        self.assertEqual(result.rows_transformed, 0)
        self.assertEqual(result.rows_loaded, 0)
        self.assertEqual(len(result.errors), 0)
        self.assertEqual(len(result.warnings), 0)


class TestPipelineContextDataclass(unittest.TestCase):
    """Test PipelineContext dataclass functionality."""

    def test_context_creation(self):
        """Test creating a PipelineContext."""
        context = PipelineContext(
            pipeline_id="test-id",
            project_id="test-project",
            dataset_id="test_dataset",
        )

        self.assertEqual(context.pipeline_id, "test-id")
        self.assertEqual(context.project_id, "test-project")
        self.assertEqual(context.dataset_id, "test_dataset")
        self.assertIsNotNone(context.timestamp)

    def test_context_with_parameters(self):
        """Test PipelineContext with custom parameters."""
        params = {"key": "value", "number": 42}
        context = PipelineContext(
            pipeline_id="test-id",
            project_id="test-project",
            dataset_id="test_dataset",
            parameters=params,
        )

        self.assertEqual(context.parameters, params)
        self.assertEqual(context.parameters["key"], "value")


if __name__ == "__main__":
    unittest.main()
