import json

import pytest
from pydantic import BaseModel, ConfigDict

from sara_workflows.blob_storage_location import BlobStorageLocation
from sara_workflows.cli_inputs import (
    parse_extras,
    parse_input_blob_storage_locations,
    parse_output_blob_storage_location,
)


class _ClosedExtras(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _loc(container: str = "b", blob: str = "c") -> dict[str, str]:
    return {
        "storageAccount": "account",
        "blobContainer": container,
        "blobName": blob,
    }


def test_parse_input_returns_every_location() -> None:
    payload = json.dumps([_loc("first", "a.tiff"), _loc("second", "b.tiff")])

    result = parse_input_blob_storage_locations(payload, BlobStorageLocation)

    assert [str(location) for location in result] == [
        "account/first/a.tiff",
        "account/second/b.tiff",
    ]


def test_parse_input_accepts_one_location_for_single_image_analyzer() -> None:
    result = parse_input_blob_storage_locations(
        json.dumps([_loc()]), BlobStorageLocation, single_image_analyzer="analyzer"
    )

    assert [str(location) for location in result] == ["account/b/c"]


@pytest.mark.parametrize(
    "payload",
    [json.dumps([]), json.dumps([_loc(), _loc("d", "e")])],
    ids=["empty-array", "multiple-entries"],
)
def test_parse_input_rejects_other_counts_for_single_image_analyzer(
    payload: str,
) -> None:
    with pytest.raises(ValueError, match="exactly one entry \\(analyzer is"):
        parse_input_blob_storage_locations(
            payload, BlobStorageLocation, single_image_analyzer="analyzer"
        )


@pytest.mark.parametrize(
    "payload, expected_message_fragment",
    [
        ("not json{", "not valid JSON"),
        (json.dumps({"blobContainer": "a"}), "JSON array"),
        (json.dumps([{"blobContainer": "a"}]), "entry is invalid"),
    ],
    ids=["malformed-json", "object-instead-of-array", "missing-required-field"],
)
def test_parse_input_rejects_invalid_payloads(
    payload: str, expected_message_fragment: str
) -> None:
    with pytest.raises(ValueError, match=expected_message_fragment):
        parse_input_blob_storage_locations(payload, BlobStorageLocation)


def test_parse_output_returns_location() -> None:
    result = parse_output_blob_storage_location(
        json.dumps(_loc("dst", "out.png")), BlobStorageLocation
    )

    assert str(result) == "account/dst/out.png"


@pytest.mark.parametrize(
    "payload, expected_message_fragment",
    [
        ("not json{", "not valid JSON"),
        (json.dumps([_loc()]), "JSON object"),
        (json.dumps({"blobContainer": "a"}), "is invalid"),
    ],
    ids=["malformed-json", "array-instead-of-object", "missing-required-field"],
)
def test_parse_output_rejects_invalid_payloads(
    payload: str, expected_message_fragment: str
) -> None:
    with pytest.raises(ValueError, match=expected_message_fragment):
        parse_output_blob_storage_location(payload, BlobStorageLocation)


def test_parse_extras_returns_validated_model() -> None:
    result = parse_extras("{}", _ClosedExtras)

    assert isinstance(result, _ClosedExtras)


@pytest.mark.parametrize(
    "payload, expected_message_fragment",
    [
        ("not json{", "not valid JSON"),
        (json.dumps([]), "JSON object"),
        (json.dumps({"unexpected": "field"}), "is invalid"),
    ],
    ids=["malformed-json", "array-instead-of-object", "unknown-key-rejected"],
)
def test_parse_extras_rejects_invalid_payloads(
    payload: str, expected_message_fragment: str
) -> None:
    with pytest.raises(ValueError, match=expected_message_fragment):
        parse_extras(payload, _ClosedExtras)
