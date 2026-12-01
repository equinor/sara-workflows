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

## Development

```bash
cd common
uv sync --extra dev
uv run pytest
uv run black --check . && uv run isort --check-only . && uv run mypy
```
