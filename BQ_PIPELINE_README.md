# BigQuery Pipeline Framework

A lightweight, reusable framework for building ETL/ELT pipelines with BigQuery. Provides a base pipeline class with lifecycle hooks, orchestration, timing, and structured result tracking.

## Features

- **Lifecycle Hooks**: `setup`, `extract`, `transform`, `load`, `teardown`
- **Orchestration**: Automatic wiring of hooks with execution timing and error handling
- **Structured Results**: `PipelineResult` dataclass with metrics and error tracking
- **Context Management**: `PipelineContext` for passing data between pipeline stages
- **Connection Management**: `BigQueryConnection` class for handling BigQuery client creation (service account or ADC)
- **Type Safety**: Fully typed with Python type hints
- **Error Handling**: Custom exception classes for different failure points
- **Testing**: Comprehensive unit tests for orchestration logic

## Installation

The framework requires the following dependencies (included in `requirements.txt`):

```bash
google-cloud-bigquery
google-cloud-storage
pandas
```

## Quick Start

### 1. Create a Pipeline Class

```python
from bq_pipeline import BasePipeline, PipelineContext

class MyDataPipeline(BasePipeline):
    def setup(self, context: PipelineContext) -> None:
        """Initialize resources like connections, tables, etc."""
        print(f"Setting up pipeline {context.pipeline_id}")

    def extract(self, context: PipelineContext):
        """Extract data from your source system."""
        # Return extracted data
        return [{"id": 1, "value": "a"}, {"id": 2, "value": "b"}]

    def transform(self, context: PipelineContext, data):
        """Transform the extracted data."""
        return [{"id": row["id"], "value": row["value"].upper()} for row in data]

    def load(self, context: PipelineContext, data) -> int:
        """Load transformed data to BigQuery."""
        # Load data to BigQuery table
        # Return the number of rows loaded
        return len(data)

    def teardown(self, context: PipelineContext) -> None:
        """Clean up resources."""
        print(f"Cleaning up pipeline {context.pipeline_id}")
```

### 2. Run the Pipeline

```python
# Create pipeline instance
pipeline = MyDataPipeline(
    project_id="my-gcp-project",
    dataset_id="my_dataset",
    # Optional: credentials_path="/path/to/service-account.json"
)

# Run the pipeline
result = pipeline.run()

# Check results
print(f"Success: {result.success}")
print(f"Execution time: {result.execution_time_seconds}s")
print(f"Rows extracted: {result.rows_extracted}")
print(f"Rows transformed: {result.rows_transformed}")
print(f"Rows loaded: {result.rows_loaded}")

if result.errors:
    print(f"Errors: {result.errors}")
```

## API Reference

### BasePipeline

Abstract base class for all pipelines.

#### Constructor
```python
BasePipeline(
    project_id: str,           # GCP project ID
    dataset_id: str,           # BigQuery dataset ID
    credentials_path: Optional[str] = None  # Service account JSON path
)
```

#### Lifecycle Methods (Override These)

- **setup(context: PipelineContext) -> None**: Initialize resources
- **extract(context: PipelineContext) -> object**: Extract data from source
- **transform(context: PipelineContext, data: object) -> object**: Transform data
- **load(context: PipelineContext, data: object) -> int**: Load data, return row count
- **teardown(context: PipelineContext) -> None**: Clean up resources

#### Orchestration Method

- **run() -> PipelineResult**: Execute the pipeline with all hooks

### PipelineContext

Data class holding context information for a pipeline run.

```python
@dataclass
class PipelineContext:
    pipeline_id: str                        # Unique ID for this run
    project_id: str                         # GCP project ID
    dataset_id: str                         # BigQuery dataset ID
    timestamp: datetime                     # Execution timestamp
    parameters: Dict[str, Any] = {}         # Custom parameters
    metadata: Dict[str, Any] = {}           # Custom metadata
```

### PipelineResult

Data class containing execution results and metrics.

```python
@dataclass
class PipelineResult:
    success: bool                           # Execution success
    execution_time_seconds: float          # Total execution time
    stage_times: Dict[str, float] = {}     # Per-stage timing
    rows_extracted: int = 0                # Row counts
    rows_transformed: int = 0
    rows_loaded: int = 0
    errors: list = []                      # Error messages
    warnings: list = []                    # Warning messages
    output: Dict[str, Any] = {}            # Custom output data
```

### BigQueryConnection

Manages BigQuery client connections.

```python
from bq_pipeline import BigQueryConnection

conn = BigQueryConnection(
    project_id="my-project",
    credentials_path="/path/to/service-account.json"  # Optional
)

# Get the client
client = conn.client

# Context manager usage
with conn.get_client() as client:
    # Use client
    pass

# Helper methods
conn.get_dataset(dataset_id)
conn.get_table(dataset_id, table_id)
conn.create_dataset_if_not_exists(dataset_id, location="US")
conn.table_exists(dataset_id, table_id)
conn.delete_table(dataset_id, table_id)
conn.test_connection()  # Returns bool
conn.close()
```

## Exception Classes

- **PipelineException**: Base exception
- **PipelineSetupError**: Setup phase failed
- **PipelineExtractionError**: Extraction phase failed
- **PipelineTransformationError**: Transformation phase failed
- **PipelineLoadError**: Loading phase failed
- **PipelineTeardownError**: Teardown phase failed
- **PipelineConnectionError**: BigQuery connection failed

## Authentication

### Application Default Credentials (ADC)

```python
pipeline = MyPipeline(
    project_id="my-project",
    dataset_id="my_dataset"
    # No credentials_path - uses ADC
)
```

Requires `GOOGLE_APPLICATION_CREDENTIALS` environment variable to point to service account JSON.

### Service Account

```python
pipeline = MyPipeline(
    project_id="my-project",
    dataset_id="my_dataset",
    credentials_path="/path/to/service-account.json"
)
```

## Testing

The framework includes comprehensive unit tests:

```bash
python -m pytest tests/test_base_pipeline.py -v
```

Test coverage includes:
- Successful pipeline execution
- Stage timing capture
- Error handling at each stage
- Teardown execution on errors
- Context initialization
- Result metrics

## Error Handling

The framework ensures:

1. **Teardown Always Runs**: Even if an error occurs in setup/extract/transform/load, teardown is called
2. **Error Tracking**: All errors are captured in `result.errors`
3. **Partial Success**: Row counts are recorded even if the pipeline fails
4. **Graceful Degradation**: Pipeline execution continues through as many stages as possible

## Best Practices

1. **Handle Large Datasets**: Use pagination or streaming for large extracts
2. **Validate Data**: Add validation in transform stage
3. **Idempotent Operations**: Make load operations idempotent for retry safety
4. **Resource Cleanup**: Always release resources in teardown
5. **Logging**: Add logging in each lifecycle method for debugging
6. **Error Messages**: Provide clear error messages for troubleshooting

## Example: CSV to BigQuery Pipeline

```python
import csv
from bq_pipeline import BasePipeline, PipelineContext
from google.cloud import bigquery

class CSVToBigQueryPipeline(BasePipeline):
    def __init__(self, project_id, dataset_id, csv_path, table_id):
        super().__init__(project_id, dataset_id)
        self.csv_path = csv_path
        self.table_id = table_id

    def setup(self, context: PipelineContext) -> None:
        # Ensure dataset exists
        self.connection.create_dataset_if_not_exists(context.dataset_id)

    def extract(self, context: PipelineContext):
        with open(self.csv_path, 'r') as f:
            reader = csv.DictReader(f)
            return list(reader)

    def transform(self, context: PipelineContext, data):
        # Convert string values to appropriate types
        transformed = []
        for row in data:
            row['id'] = int(row['id'])
            transformed.append(row)
        return transformed

    def load(self, context: PipelineContext, data) -> int:
        table_id = f"{self.project_id}.{context.dataset_id}.{self.table_id}"
        self.connection.client.load_table_from_json(
            data,
            table_id,
            job_config=bigquery.LoadJobConfig(
                autodetect=True,
            )
        ).result()
        return len(data)

    def teardown(self, context: PipelineContext) -> None:
        self.connection.close()

# Run it
pipeline = CSVToBigQueryPipeline(
    project_id="my-project",
    dataset_id="my_dataset",
    csv_path="data.csv",
    table_id="my_table"
)
result = pipeline.run()
print(f"Loaded {result.rows_loaded} rows in {result.execution_time_seconds}s")
```

## Architecture

```
BasePipeline
├── setup() ────────────────────┐
├── extract() ───────────────────┤
├── transform() ─────────────────┤→ run() orchestrator
├── load() ─────────────────────┤
├── teardown() ──────────────────┤
└── Result Metrics ─────────────┘

BigQueryConnection
├── Client management (ADC or service account)
├── Dataset helpers
├── Table helpers
└── Connection testing
```

## Contributing

When extending this framework:

1. Inherit from `BasePipeline`
2. Implement all abstract methods
3. Use `PipelineContext` to pass data between stages
4. Leverage `BigQueryConnection` for database operations
5. Add tests for your pipeline logic
6. Handle exceptions appropriately
