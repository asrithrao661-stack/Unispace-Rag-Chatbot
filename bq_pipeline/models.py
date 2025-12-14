"""
Data models for the BigQuery pipeline framework.
Contains typed dataclasses for pipeline context and results.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from datetime import datetime, timezone


@dataclass
class PipelineContext:
    """
    Context information for a pipeline execution.

    Attributes:
        pipeline_id: Unique identifier for this pipeline run.
        project_id: Google Cloud project ID.
        dataset_id: BigQuery dataset ID.
        timestamp: Execution timestamp.
        parameters: Optional dictionary of custom parameters.
        metadata: Optional dictionary for storing custom metadata.
    """

    pipeline_id: str
    project_id: str
    dataset_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    parameters: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PipelineResult:
    """
    Result information from a pipeline execution.

    Attributes:
        success: Whether the pipeline execution was successful.
        execution_time_seconds: Total execution time in seconds.
        stage_times: Dictionary mapping stage names to execution times.
        rows_extracted: Number of rows extracted.
        rows_transformed: Number of rows transformed.
        rows_loaded: Number of rows loaded.
        errors: List of error messages encountered.
        warnings: List of warning messages.
        output: Optional dictionary containing pipeline output data.
    """

    success: bool
    execution_time_seconds: float
    stage_times: Dict[str, float] = field(default_factory=dict)
    rows_extracted: int = 0
    rows_transformed: int = 0
    rows_loaded: int = 0
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    output: Dict[str, Any] = field(default_factory=dict)
