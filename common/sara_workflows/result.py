import json
import logging
from pathlib import Path

from pydantic_core import to_jsonable_python

logger = logging.getLogger(__name__)


def write_result(path: Path, result: dict[str, object]) -> None:
    path.write_text(json.dumps(to_jsonable_python(result, by_alias=True)))
    logger.info(f"Result written: {result}")
