"""Report why a run failed in the step message that Argo, and in turn SARA, shows."""

import logging
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

TERMINATION_LOG = Path("/dev/termination-log")
MAX_MESSAGE_LENGTH = 1024

logger = logging.getLogger(__name__)


@contextmanager
def report_failure(termination_log: Path = TERMINATION_LOG) -> Generator[None]:
    """Write an escaping exception to the Kubernetes termination log, then re-raise it."""
    try:
        yield
    except Exception as e:
        message = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
        # Kubernetes mounts this file in every container; elsewhere there is nothing to report to.
        if termination_log.exists():
            try:
                termination_log.write_text(message[:MAX_MESSAGE_LENGTH])
            except OSError:
                logger.warning("Could not write termination message", exc_info=True)
        raise
