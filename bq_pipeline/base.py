"""
Base pipeline class for BigQuery ETL/ELT operations.
Provides orchestration framework with lifecycle hooks and execution timing.
"""

import time
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional

from .connections import BigQueryConnection
from .models import PipelineContext, PipelineResult
from .exceptions import (
    PipelineSetupError,
    PipelineExtractionError,
    PipelineTransformationError,
    PipelineLoadError,
    PipelineTeardownError,
)


class BasePipeline(ABC):
    """
    Abstract base class for BigQuery pipelines.

    Provides orchestration framework with lifecycle hooks:
    - setup(): Initialize pipeline resources
    - extract(): Extract data from source
    - transform(): Transform extracted data
    - load(): Load data to BigQuery
    - teardown(): Clean up resources

    The run() method orchestrates these hooks and captures timing and metrics.
    """

    def __init__(
        self,
        project_id: str,
        dataset_id: str,
        credentials_path: Optional[str] = None,
    ):
        """
        Initialize the base pipeline.

        Args:
            project_id: Google Cloud project ID.
            dataset_id: BigQuery dataset ID.
            credentials_path: Optional path to service account JSON.
        """
        self.project_id = project_id
        self.dataset_id = dataset_id
        self.credentials_path = credentials_path
        self.pipeline_id = str(uuid.uuid4())
        self.context: Optional[PipelineContext] = None
        self.connection: Optional[BigQueryConnection] = None

    def _initialize_context(self) -> None:
        """Initialize the pipeline context."""
        self.context = PipelineContext(
            pipeline_id=self.pipeline_id,
            project_id=self.project_id,
            dataset_id=self.dataset_id,
            timestamp=datetime.now(timezone.utc),
        )

    def _initialize_connection(self) -> None:
        """Initialize the BigQuery connection."""
        self.connection = BigQueryConnection(
            project_id=self.project_id,
            credentials_path=self.credentials_path,
        )

    @abstractmethod
    def setup(self, context: PipelineContext) -> None:
        """
        Setup hook - called before extraction.
        Override this method to initialize resources.

        Args:
            context: The pipeline context.

        Raises:
            PipelineSetupError: If setup fails.
        """
        pass

    @abstractmethod
    def extract(self, context: PipelineContext) -> object:
        """
        Extract hook - retrieve data from source.
        Override this method to implement extraction logic.

        Args:
            context: The pipeline context.

        Returns:
            Extracted data (format depends on implementation).

        Raises:
            PipelineExtractionError: If extraction fails.
        """
        pass

    @abstractmethod
    def transform(self, context: PipelineContext, data: object) -> object:
        """
        Transform hook - transform extracted data.
        Override this method to implement transformation logic.

        Args:
            context: The pipeline context.
            data: The extracted data to transform.

        Returns:
            Transformed data (format depends on implementation).

        Raises:
            PipelineTransformationError: If transformation fails.
        """
        pass

    @abstractmethod
    def load(self, context: PipelineContext, data: object) -> int:
        """
        Load hook - load data to BigQuery.
        Override this method to implement loading logic.

        Args:
            context: The pipeline context.
            data: The transformed data to load.

        Returns:
            Number of rows loaded.

        Raises:
            PipelineLoadError: If loading fails.
        """
        pass

    @abstractmethod
    def teardown(self, context: PipelineContext) -> None:
        """
        Teardown hook - called after loading (or on error).
        Override this method to clean up resources.

        Args:
            context: The pipeline context.

        Raises:
            PipelineTeardownError: If teardown fails.
        """
        pass

    def run(self) -> PipelineResult:
        """
        Orchestrate the pipeline execution.

        Executes: setup -> extract -> transform -> load -> teardown
        Captures execution time and metrics for each stage.
        Ensures teardown is called even if an error occurs.

        Returns:
            PipelineResult with execution metrics and status.
        """
        result = PipelineResult(
            success=False,
            execution_time_seconds=0.0,
        )

        start_time = time.time()
        stage_times = {}

        try:
            # Initialize context and connection
            self._initialize_context()
            self._initialize_connection()

            if self.context is None:
                raise RuntimeError("Failed to initialize pipeline context")

            # Setup
            try:
                stage_start = time.time()
                self.setup(self.context)
                stage_times["setup"] = time.time() - stage_start
            except Exception as e:
                result.errors.append(f"Setup failed: {str(e)}")
                raise PipelineSetupError(f"Setup failed: {str(e)}") from e

            # Extract
            extracted_data = None
            try:
                stage_start = time.time()
                extracted_data = self.extract(self.context)
                stage_times["extract"] = time.time() - stage_start
                if hasattr(extracted_data, "__len__"):
                    result.rows_extracted = len(extracted_data)
            except Exception as e:
                result.errors.append(f"Extraction failed: {str(e)}")
                raise PipelineExtractionError(
                    f"Extraction failed: {str(e)}"
                ) from e

            # Transform
            transformed_data = None
            try:
                stage_start = time.time()
                transformed_data = self.transform(self.context, extracted_data)
                stage_times["transform"] = time.time() - stage_start
                if hasattr(transformed_data, "__len__"):
                    result.rows_transformed = len(transformed_data)
            except Exception as e:
                result.errors.append(f"Transformation failed: {str(e)}")
                raise PipelineTransformationError(
                    f"Transformation failed: {str(e)}"
                ) from e

            # Load
            try:
                stage_start = time.time()
                rows_loaded = self.load(self.context, transformed_data)
                stage_times["load"] = time.time() - stage_start
                result.rows_loaded = rows_loaded
            except Exception as e:
                result.errors.append(f"Loading failed: {str(e)}")
                raise PipelineLoadError(f"Loading failed: {str(e)}") from e

            # Mark as successful
            result.success = True

        except Exception as e:
            result.success = False
            if not result.errors:
                result.errors.append(str(e))

        finally:
            # Teardown
            try:
                if self.context is not None:
                    stage_start = time.time()
                    self.teardown(self.context)
                    stage_times["teardown"] = time.time() - stage_start
            except Exception as e:
                result.errors.append(f"Teardown failed: {str(e)}")
                if result.success:
                    result.success = False

            # Close connection
            if self.connection is not None:
                self.connection.close()

        # Calculate total execution time
        result.execution_time_seconds = time.time() - start_time
        result.stage_times = stage_times

        return result
