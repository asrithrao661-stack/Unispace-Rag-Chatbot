"""
Custom exception classes for the BigQuery pipeline framework.
"""


class PipelineException(Exception):
    """Base exception for all pipeline-related errors."""
    pass


class PipelineSetupError(PipelineException):
    """Raised when pipeline setup fails."""
    pass


class PipelineExtractionError(PipelineException):
    """Raised when data extraction fails."""
    pass


class PipelineTransformationError(PipelineException):
    """Raised when data transformation fails."""
    pass


class PipelineLoadError(PipelineException):
    """Raised when data loading fails."""
    pass


class PipelineTeardownError(PipelineException):
    """Raised when pipeline teardown fails."""
    pass


class PipelineConnectionError(PipelineException):
    """Raised when BigQuery connection fails."""
    pass
