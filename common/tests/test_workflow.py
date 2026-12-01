import json
from pathlib import Path

import pytest
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk.trace import TracerProvider
from pydantic import BaseModel, Field

from sara_workflows import workflow
from sara_workflows.settings import WorkflowSettings
from sara_workflows.workflow import WorkflowArguments, run_workflow

LOCATION = {"storageAccount": "acct", "blobContainer": "container", "blobName": "a.jpg"}


class _Extras(BaseModel):
    threshold: float


@pytest.fixture(autouse=True)
def _no_exporters(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        workflow,
        "setup_open_telemetry",
        lambda *_: (TracerProvider(), LoggerProvider()),
    )


@pytest.fixture(autouse=True)
def termination_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "termination-log"
    path.touch()
    monkeypatch.setattr(workflow, "TERMINATION_LOG", path)
    return path


def _argv(result_file: Path) -> list[str]:
    return [
        "--input-blob-storage-locations",
        json.dumps([LOCATION]),
        "--output-blob-storage-location",
        json.dumps(LOCATION),
        "--extras",
        json.dumps({"threshold": 0.5}),
        "--result-output-file",
        str(result_file),
    ]


def test_run_workflow_passes_parsed_arguments_and_writes_result(
    tmp_path: Path,
) -> None:
    result_file = tmp_path / "result.json"

    def handler(arguments: WorkflowArguments[_Extras]) -> dict[str, object]:
        return {
            "threshold": arguments.extras.threshold,
            "outputBlobStorageLocation": arguments.output_location,
        }

    run_workflow(
        handler,
        description="test",
        settings=WorkflowSettings(),
        extras_model=_Extras,
        argv=_argv(result_file),
    )

    assert json.loads(result_file.read_text()) == {
        "threshold": 0.5,
        "outputBlobStorageLocation": LOCATION,
    }


def test_run_workflow_does_not_write_result_when_handler_fails(
    tmp_path: Path,
) -> None:
    result_file = tmp_path / "result.json"

    def handler(arguments: WorkflowArguments[_Extras]) -> dict[str, object]:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        run_workflow(
            handler,
            description="test",
            settings=WorkflowSettings(),
            extras_model=_Extras,
            argv=_argv(result_file),
        )

    assert not result_file.exists()


def test_run_workflow_exits_with_code_2_on_invalid_input(
    tmp_path: Path, termination_log: Path
) -> None:
    argv = _argv(tmp_path / "result.json")
    argv[argv.index("--extras") + 1] = json.dumps({"threshold": "high"})

    def handler(arguments: WorkflowArguments[_Extras]) -> dict[str, object]:
        raise AssertionError("handler must not run on invalid input")

    with pytest.raises(SystemExit) as exc_info:
        run_workflow(
            handler,
            description="test",
            settings=WorkflowSettings(),
            extras_model=_Extras,
            argv=argv,
        )

    assert exc_info.value.code == 2
    assert termination_log.read_text().startswith("Invalid input: --extras")


def test_run_workflow_exits_with_code_2_on_missing_argument(
    tmp_path: Path, termination_log: Path
) -> None:
    argv = _argv(tmp_path / "result.json")[:-2]

    def handler(arguments: WorkflowArguments[_Extras]) -> dict[str, object]:
        raise AssertionError("handler must not run on invalid input")

    with pytest.raises(SystemExit) as exc_info:
        run_workflow(
            handler,
            description="test",
            settings=WorkflowSettings(),
            extras_model=_Extras,
            argv=argv,
        )

    assert exc_info.value.code == 2
    assert termination_log.read_text() == (
        "Invalid input: the following arguments are required: --result-output-file"
    )


def test_run_workflow_writes_handler_failure_to_termination_log(
    tmp_path: Path, termination_log: Path
) -> None:
    def handler(arguments: WorkflowArguments[_Extras]) -> dict[str, object]:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        run_workflow(
            handler,
            description="test",
            settings=WorkflowSettings(),
            extras_model=_Extras,
            argv=_argv(tmp_path / "result.json"),
        )

    assert termination_log.read_text() == "RuntimeError: boom"


class _DescribedExtras(BaseModel):
    reference_polygon: list[float] = Field(
        alias="referencePolygon", description="Polygon on the reference image"
    )
    output_fps: int | None = Field(default=None, alias="outputFps")


def test_run_workflow_help_describes_extras_and_single_image_input(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def handler(arguments: WorkflowArguments[_DescribedExtras]) -> dict[str, object]:
        raise AssertionError("handler must not run for --help")

    with pytest.raises(SystemExit) as exc_info:
        run_workflow(
            handler,
            description="test",
            settings=WorkflowSettings(),
            extras_model=_DescribedExtras,
            single_image_analyzer="fencilla",
            argv=["--help"],
        )

    help_text = " ".join(capsys.readouterr().out.split())
    assert exc_info.value.code == 0
    assert "fencilla is a single-image analyzer" in help_text
    assert "'referencePolygon': Polygon on the reference image" in help_text
    assert "'outputFps' (optional)" in help_text
