import logging
from collections.abc import Iterable
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings

from sara_workflows.blob_storage_location import BlobStorageLocation

logger = logging.getLogger(__name__)


def build_blob_service_client(
    storage_account: str, connection_string: str
) -> BlobServiceClient:
    if connection_string:
        return BlobServiceClient.from_connection_string(connection_string)
    if storage_account:
        return BlobServiceClient(
            account_url=f"https://{storage_account}.blob.core.windows.net",
            credential=DefaultAzureCredential(),
        )
    raise ValueError(
        "Neither a storage account nor a connection string was configured."
    )


def resolve_expected_account(storage_account: str, connection_string: str) -> str:
    if storage_account:
        return storage_account
    for part in connection_string.split(";"):
        if part.startswith("AccountName="):
            return part[len("AccountName=") :]
    return ""


def download_blob_to_bytes(
    blob_service_client: BlobServiceClient,
    blob_storage_location: BlobStorageLocation,
) -> bytes:
    blob_client = blob_service_client.get_blob_client(
        container=blob_storage_location.blob_container,
        blob=blob_storage_location.blob_name,
    )
    return blob_client.download_blob().readall()


def download_blob_to_file(
    blob_service_client: BlobServiceClient,
    blob_storage_location: BlobStorageLocation,
    path: Path,
) -> None:
    blob_client = blob_service_client.get_blob_client(
        container=blob_storage_location.blob_container,
        blob=blob_storage_location.blob_name,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as file:
        blob_client.download_blob(max_concurrency=4).readinto(file)
    logger.debug(f"Downloaded {blob_storage_location} to {path}")


def upload_bytes_to_blob(
    blob_service_client: BlobServiceClient,
    blob_storage_location: BlobStorageLocation,
    data: bytes,
    content_type: str = "application/octet-stream",
) -> None:
    try:
        blob_client = blob_service_client.get_blob_client(
            container=blob_storage_location.blob_container,
            blob=blob_storage_location.blob_name,
        )
        logger.debug(f"Uploading {len(data)} bytes to {blob_storage_location}")
        blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
        )
        logger.debug(f"Successfully uploaded {blob_storage_location}")
    except Exception as e:
        logger.error(f"Failed to upload {blob_storage_location}: {e}")
        raise


def upload_file_to_blob(
    blob_service_client: BlobServiceClient,
    blob_storage_location: BlobStorageLocation,
    path: Path,
    content_type: str = "application/octet-stream",
) -> None:
    blob_client = blob_service_client.get_blob_client(
        container=blob_storage_location.blob_container,
        blob=blob_storage_location.blob_name,
    )
    with open(path, "rb") as file:
        blob_client.upload_blob(
            file,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
            max_concurrency=4,
        )
    logger.debug(f"Uploaded {path} to {blob_storage_location}")


def validate_storage_account(
    storage_account: str, expected_storage_account: str
) -> None:
    if storage_account != expected_storage_account:
        raise ValueError(
            f"Provided storageAccount '{storage_account}' does not match the "
            f"expected account '{expected_storage_account}'."
        )


def validate_locations(
    input_locations: Iterable[BlobStorageLocation],
    output_locations: Iterable[BlobStorageLocation],
    expected_source_account: str,
    expected_destination_account: str,
) -> None:
    for location in input_locations:
        validate_storage_account(location.storage_account, expected_source_account)
    for location in output_locations:
        validate_storage_account(location.storage_account, expected_destination_account)
    logger.info("Storage account validation successful.")
