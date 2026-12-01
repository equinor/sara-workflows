import logging
from io import BytesIO

import numpy as np
from azure.storage.blob import BlobServiceClient
from numpy.typing import NDArray
from PIL import Image

from sara_workflows.blob_io import download_blob_to_bytes, upload_bytes_to_blob
from sara_workflows.blob_storage_location import BlobStorageLocation

logger = logging.getLogger(__name__)


def download_blob_to_image(
    blob_service_client: BlobServiceClient,
    blob_storage_location: BlobStorageLocation,
) -> NDArray[np.uint8]:
    blob_data = download_blob_to_bytes(blob_service_client, blob_storage_location)
    return np.array(Image.open(BytesIO(blob_data)))


def upload_image_to_blob(
    blob_service_client: BlobServiceClient,
    blob_storage_location: BlobStorageLocation,
    image: NDArray[np.uint8],
) -> None:
    """Upload the image as a JPEG; an alpha channel is dropped."""
    img = Image.fromarray(image)
    if img.mode == "RGBA":
        img = img.convert("RGB")

    buffer = BytesIO()
    try:
        img.save(buffer, format="JPEG")
    except Exception as e:
        logger.error(f"Failed to encode image for {blob_storage_location}: {e}")
        raise

    upload_bytes_to_blob(
        blob_service_client,
        blob_storage_location,
        buffer.getvalue(),
        content_type="image/jpeg",
    )
