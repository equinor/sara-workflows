import logging
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from sara_workflows.blob_io import (
    build_blob_service_client,
    download_blob_to_bytes,
    download_blob_to_file,
    resolve_expected_account,
    upload_bytes_to_blob,
    validate_locations,
    validate_storage_account,
)
from sara_workflows.blob_storage_location import BlobStorageLocation

LOCATION = BlobStorageLocation(
    storageAccount="acct", blobContainer="container", blobName="blob.mp4"
)


def test_download_returns_blob_bytes() -> None:
    service_client = MagicMock()
    blob_client = service_client.get_blob_client.return_value
    blob_client.download_blob.return_value.readall.return_value = b"payload"

    result = download_blob_to_bytes(service_client, LOCATION)

    assert result == b"payload"
    service_client.get_blob_client.assert_called_once_with(
        container="container", blob="blob.mp4"
    )


def test_upload_overwrites_blob_with_content_type() -> None:
    service_client = MagicMock()
    blob_client = service_client.get_blob_client.return_value

    upload_bytes_to_blob(service_client, LOCATION, b"payload", content_type="video/mp4")

    service_client.get_blob_client.assert_called_once_with(
        container="container", blob="blob.mp4"
    )
    args, kwargs = blob_client.upload_blob.call_args
    assert args[0] == b"payload"
    assert kwargs["overwrite"] is True
    assert kwargs["content_settings"].content_type == "video/mp4"


def test_upload_logs_and_reraises_failure(caplog: pytest.LogCaptureFixture) -> None:
    service_client = MagicMock()
    blob_client = service_client.get_blob_client.return_value
    blob_client.upload_blob.side_effect = RuntimeError("boom")

    with caplog.at_level(logging.ERROR), pytest.raises(RuntimeError, match="boom"):
        upload_bytes_to_blob(service_client, LOCATION, b"payload")

    assert "Failed to upload acct/container/blob.mp4: boom" in caplog.text


def test_validate_storage_account_passes_when_accounts_match() -> None:
    validate_storage_account("acct", "acct")


def test_validate_storage_account_raises_on_mismatch() -> None:
    with pytest.raises(ValueError, match="'wrong' does not match .* 'acct'"):
        validate_storage_account("wrong", "acct")


def test_download_to_file_creates_parent_directory(tmp_path: Path) -> None:
    service_client = MagicMock()
    blob_client = service_client.get_blob_client.return_value
    blob_client.download_blob.return_value.readinto.side_effect = lambda f: f.write(
        b"payload"
    )
    path = tmp_path / "nested" / "blob.mp4"

    download_blob_to_file(service_client, LOCATION, path)

    assert path.read_bytes() == b"payload"


def test_resolve_expected_account_falls_back_to_connection_string() -> None:
    connection_string = "DefaultEndpointsProtocol=https;AccountName=acct;AccountKey=k"

    assert resolve_expected_account("", connection_string) == "acct"


def test_validate_locations_checks_every_output_against_destination() -> None:
    other = LOCATION.model_copy(update={"storage_account": "other"})

    with pytest.raises(ValueError, match="'other' does not match .* 'acct'"):
        validate_locations([LOCATION], [LOCATION, other], "acct", "acct")


def test_build_client_raises_without_account_or_connection_string() -> None:
    with pytest.raises(ValueError, match="Neither a storage account"):
        build_blob_service_client("", "")
