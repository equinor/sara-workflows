# common

Shared Python helpers for the SARA analysis workflows, installed as the
`sara-workflows` package.

## Installation

Add it as a git dependency in the workflow's `pyproject.toml`:

```toml
dependencies = [
  "sara-workflows @ git+https://github.com/equinor/sara-workflows.git@<ref>#subdirectory=common",
]
```

`<ref>` is a branch, tag or commit; `uv.lock` pins the resolved commit. Run
`uv lock --upgrade-package sara-workflows` to pick up a newer one. The image
build needs `git` to install it.

## Helpers

### `BlobStorageLocation`

The blob reference SARA passes to a workflow, parsed from `storageAccount`,
`blobContainer` and `blobName`. It prints as `account/container/blob`.

### `cli_inputs`

Parsers for the JSON arguments SARA passes to every workflow. Invalid input
raises `ValueError`.

```python
from sara_workflows.blob_storage_location import BlobStorageLocation
from sara_workflows.cli_inputs import (
    parse_extras,
    parse_input_blob_storage_locations,
    parse_output_blob_storage_location,
)

inputs = parse_input_blob_storage_locations(
    value, BlobStorageLocation, single_image_analyzer="my-analyzer"
)
output = parse_output_blob_storage_location(value, BlobStorageLocation)
extras = parse_extras(value, MyExtras)
```

`single_image_analyzer` rejects anything but exactly one input location.

### `setup_logger` and `setup_open_telemetry`

`setup_logger()` configures console logging at INFO and the Azure SDK at
WARNING. `setup_open_telemetry(service_name, endpoint)` exports logs and traces
over OTLP/HTTP, so the endpoint is the collector's HTTP port (4318).

## Development

```bash
cd common
uv sync --extra dev
uv run pytest
uv run black --check . && uv run isort --check-only . && uv run mypy
```
