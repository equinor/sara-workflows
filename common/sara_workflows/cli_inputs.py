"""Parsers for the generic SARA blob-location CLI contract.

SARA invokes analyzer images with three JSON-encoded options:

* ``--input-blob-storage-locations``  -- a JSON array of blob locations.
* ``--output-blob-storage-location``  -- a single JSON object.
* ``--extras``                        -- a JSON object of per-workflow-type
  custom fields. The schema is owned by each image.
"""

import json

from pydantic import BaseModel, ValidationError


def parse_input_blob_storage_locations[LocationT: BaseModel](
    value: str,
    model: type[LocationT],
    *,
    single_image_analyzer: str | None = None,
) -> list[LocationT]:
    """Parse the input locations; ``single_image_analyzer`` names an analyzer that takes exactly one."""
    try:
        raw = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"--input-blob-storage-locations is not valid JSON: {exc}"
        ) from exc

    if not isinstance(raw, list):
        raise ValueError(
            "--input-blob-storage-locations must be a JSON array of blob "
            f"locations, got {type(raw).__name__}."
        )

    if single_image_analyzer is not None and len(raw) != 1:
        raise ValueError(
            "--input-blob-storage-locations must contain exactly one entry "
            f"({single_image_analyzer} is a single-image analyzer); got {len(raw)}."
        )

    try:
        return [model.model_validate(item) for item in raw]
    except ValidationError as exc:
        raise ValueError(
            f"--input-blob-storage-locations entry is invalid: {exc}"
        ) from exc


def parse_output_blob_storage_location[LocationT: BaseModel](
    value: str,
    model: type[LocationT],
) -> LocationT:
    try:
        raw = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"--output-blob-storage-location is not valid JSON: {exc}"
        ) from exc

    if not isinstance(raw, dict):
        raise ValueError(
            "--output-blob-storage-location must be a JSON object, "
            f"got {type(raw).__name__}."
        )

    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"--output-blob-storage-location is invalid: {exc}") from exc


def parse_extras[ExtrasT: BaseModel](
    value: str,
    model: type[ExtrasT],
) -> ExtrasT:
    try:
        raw = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"--extras is not valid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"--extras must be a JSON object, got {type(raw).__name__}.")

    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"--extras is invalid: {exc}") from exc
