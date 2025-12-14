"""
BigQuery Pipeline Framework

A lightweight framework for building ETL/ELT pipelines with BigQuery.
Provides a base pipeline class with lifecycle hooks and orchestration.

Example usage:
    from bq_pipeline import BasePipeline, PipelineContext, PipelineResult

    class MyPipeline(BasePipeline):
        def setup(self, context: PipelineContext) -> None:
            # Initialize resources
            pass

        def extract(self, context: PipelineContext):
            # Extract data from source
            return data

        def transform(self, context: PipelineContext, data):
            # Transform data
            return transformed_data

        def load(self, context: PipelineContext, data) -> int:
            # Load data to BigQuery
            return rows_loaded

        def teardown(self, context: PipelineContext) -> None:
            # Clean up resources
            pass

    # Run the pipeline
    pipeline = MyPipeline(
        project_id="my-project",
        dataset_id="my_dataset",
    )
    result = pipeline.run()
    print(f"Success: {result.success}")
    print(f"Execution time: {result.execution_time_seconds}s")
"""

from .base import BasePipeline
from .connections import BigQueryConnection
from .models import PipelineContext, PipelineResult
from .exceptions import (
    PipelineException,
    PipelineSetupError,
    PipelineExtractionError,
    PipelineTransformationError,
    PipelineLoadError,
    PipelineTeardownError,
    PipelineConnectionError,
)

__all__ = [
    "BasePipeline",
    "BigQueryConnection",
    "PipelineContext",
    "PipelineResult",
    "PipelineException",
    "PipelineSetupError",
    "PipelineExtractionError",
    "PipelineTransformationError",
    "PipelineLoadError",
    "PipelineTeardownError",
    "PipelineConnectionError",
]

__version__ = "0.1.0"
