# sara-workflows

Home of the SARA analysis workflows and the code they share.

Each top-level folder is an independent Python project with its own
`pyproject.toml`, lockfile and tests.

| Folder | Contents |
|---|---|
| [`common/`](common/README.md) | Shared helpers used by every workflow, such as `report_failure`. |

## Releasing `common`

`common/` is published to PyPI as
[`sara-workflows`](https://pypi.org/project/sara-workflows/). To release it,
create a GitHub release with a new tag such as `v0.1.0`. The
[publish workflow](.github/workflows/pythonpublish.yml) builds the package and
uploads it, and the version is taken from the tag.
