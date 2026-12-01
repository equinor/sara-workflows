from pydantic import Field
from pydantic_settings import BaseSettings


class WorkflowSettings(BaseSettings):
    """Settings every workflow reads; subclass to add workflow-specific ones."""

    SOURCE_STORAGE_ACCOUNT: str = Field(default="")
    SOURCE_STORAGE_CONNECTION_STRING: str = Field(default="")
    DESTINATION_STORAGE_ACCOUNT: str = Field(default="")
    DESTINATION_STORAGE_CONNECTION_STRING: str = Field(default="")
    OTEL_SERVICE_NAME: str = Field(default="sara-workflow")
    OTEL_EXPORTER_OTLP_ENDPOINT: str = Field(default="http://localhost:4318")
