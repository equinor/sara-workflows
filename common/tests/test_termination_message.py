from pathlib import Path

import pytest

from sara_workflows import report_failure


def test_writes_exception_to_termination_log(tmp_path: Path) -> None:
    termination_log = tmp_path / "termination-log"
    termination_log.touch()

    with pytest.raises(ValueError), report_failure(termination_log):
        raise ValueError("Connection string is either blank or malformed.")

    assert (
        termination_log.read_text()
        == "ValueError: Connection string is either blank or malformed."
    )


def test_skips_writing_outside_kubernetes(tmp_path: Path) -> None:
    termination_log = tmp_path / "termination-log"

    with pytest.raises(ValueError), report_failure(termination_log):
        raise ValueError("boom")

    assert not termination_log.exists()
