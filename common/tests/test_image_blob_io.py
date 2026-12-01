from io import BytesIO
from unittest.mock import MagicMock

import numpy as np
from PIL import Image

from sara_workflows.blob_storage_location import BlobStorageLocation
from sara_workflows.image_blob_io import download_blob_to_image, upload_image_to_blob

LOCATION = BlobStorageLocation(
    storageAccount="acct", blobContainer="container", blobName="image.jpg"
)


def uploaded_image(service_client: MagicMock) -> Image.Image:
    upload_blob = service_client.get_blob_client.return_value.upload_blob
    return Image.open(BytesIO(upload_blob.call_args.args[0]))


def test_download_decodes_blob_to_array() -> None:
    encoded = BytesIO()
    Image.new("RGB", (4, 3), color=(10, 20, 30)).save(encoded, format="PNG")
    service_client = MagicMock()
    blob_client = service_client.get_blob_client.return_value
    blob_client.download_blob.return_value.readall.return_value = encoded.getvalue()

    image = download_blob_to_image(service_client, LOCATION)

    assert image.shape == (3, 4, 3)
    assert tuple(image[0, 0]) == (10, 20, 30)


def test_upload_encodes_array_as_jpeg() -> None:
    service_client = MagicMock()

    upload_image_to_blob(service_client, LOCATION, np.zeros((3, 4, 3), dtype=np.uint8))

    upload_blob = service_client.get_blob_client.return_value.upload_blob
    assert upload_blob.call_args.kwargs["content_settings"].content_type == "image/jpeg"
    assert uploaded_image(service_client).format == "JPEG"
    assert uploaded_image(service_client).size == (4, 3)


def test_upload_drops_alpha_channel() -> None:
    service_client = MagicMock()

    upload_image_to_blob(service_client, LOCATION, np.zeros((3, 4, 4), dtype=np.uint8))

    assert uploaded_image(service_client).mode == "RGB"
