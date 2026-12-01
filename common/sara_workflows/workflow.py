"""Entrypoint shared by the workflows: parse SARA's arguments, run the handler, write its result."""

import argparse
import logging
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from opentelemetry import trace
from pydantic import BaseModel

from sara_workflows.blob_storage_location import BlobStorageLocation
from sara_workflows.cli_inputs import (
    parse_extras,
    parse_input_blob_storage_locations,
    parse_output_blob_storage_location,
)
from sara_workflows.logger import setup_logger
from sara_workflows.open_telemetry import setup_open_telemetry
from sara_workflows.result import write_result
from sara_workflows.settings import WorkflowSettings

TERMINATION_LOG = Path("/dev/termination-log")

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WorkflowArguments[ExtrasT: BaseModel]:
    input_locations: list[BlobStorageLocation]
    output_location: BlobStorageLocation
    extras: ExtrasT


def run_workflow[ExtrasT: BaseModel](
    handler: Callable[[WorkflowArguments[ExtrasT]], dict[str, object]],
    *,
    description: str,
    settings: WorkflowSettings,
    extras_model: type[ExtrasT],
    single_image_analyzer: str | None = None,
    argv: Sequence[str] | None = None,
) -> None:
    setup_logger()
    tracer_provider, log_provider = setup_open_telemetry(
        settings.OTEL_SERVICE_NAME, settings.OTEL_EXPORTER_OTLP_ENDPOINT
    )
    try:
        result_output_file, arguments = _parse_workflow_arguments(
            description, extras_model, single_image_analyzer, argv
        )
        tracer = trace.get_tracer(settings.OTEL_SERVICE_NAME)
        with tracer.start_as_current_span(
            "cli.run", attributes=_span_attributes(arguments)
        ):
            result = handler(arguments)
        write_result(result_output_file, result)
    except Exception as e:
        logger.exception("Workflow failed")
        _write_termination_message(f"{type(e).__name__}: {e}")
        raise
    finally:
        tracer_provider.shutdown()
        log_provider.shutdown()


def _parse_workflow_arguments[ExtrasT: BaseModel](
    description: str,
    extras_model: type[ExtrasT],
    single_image_analyzer: str | None,
    argv: Sequence[str] | None,
) -> tuple[Path, WorkflowArguments[ExtrasT]]:
    try:
        args = _parse_args(description, extras_model, single_image_analyzer, argv)
        return args.result_output_file, WorkflowArguments(
            input_locations=parse_input_blob_storage_locations(
                args.input_blob_storage_locations,
                BlobStorageLocation,
                single_image_analyzer=single_image_analyzer,
            ),
            output_location=parse_output_blob_storage_location(
                args.output_blob_storage_location, BlobStorageLocation
            ),
            extras=parse_extras(args.extras, extras_model),
        )
    except (argparse.ArgumentError, ValueError) as e:
        logger.error(f"Invalid input: {e}")
        _write_termination_message(f"Invalid input: {e}")
        sys.exit(2)


def _write_termination_message(message: str) -> None:
    if TERMINATION_LOG.exists():
        TERMINATION_LOG.write_text(message)


def _parse_args(
    description: str,
    extras_model: type[BaseModel],
    single_image_analyzer: str | None,
    argv: Sequence[str] | None,
) -> argparse.Namespace:
    input_help = "JSON array of blob locations to analyze."
    if single_image_analyzer is not None:
        input_help += (
            f" {single_image_analyzer} is a single-image analyzer, "
            "so the array must contain exactly one entry."
        )
    parser = argparse.ArgumentParser(description=description, exit_on_error=False)
    parser.add_argument(
        "--input-blob-storage-locations",
        required=True,
        help=input_help,
    )
    parser.add_argument(
        "--output-blob-storage-location",
        required=True,
        help="JSON object describing the destination blob.",
    )
    parser.add_argument(
        "--extras",
        required=True,
        help=_extras_help(extras_model),
    )
    parser.add_argument(
        "--result-output-file",
        type=Path,
        required=True,
        help="Local path to write the result JSON object to.",
    )
    return parser.parse_args(argv)


def _extras_help(extras_model: type[BaseModel]) -> str:
    fields = [
        f"'{field.alias or name}'"
        + ("" if field.is_required() else " (optional)")
        + (f": {field.description}" if field.description else "")
        for name, field in extras_model.model_fields.items()
    ]
    if not fields:
        return "JSON object of per-workflow custom fields. Pass '{}'."
    help_text = "JSON object of per-workflow custom fields. " + "; ".join(fields) + "."
    return help_text.replace("%", "%%")


def _span_attributes[ExtrasT: BaseModel](
    arguments: WorkflowArguments[ExtrasT],
) -> dict[str, str]:
    attributes = {
        "dst.container": arguments.output_location.blob_container,
        "dst.blob": arguments.output_location.blob_name,
    }
    if arguments.input_locations:
        attributes["src.container"] = arguments.input_locations[0].blob_container
        attributes["src.blob"] = arguments.input_locations[0].blob_name
    return attributes
