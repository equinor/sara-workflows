from logging.config import dictConfig


def setup_logger() -> None:
    """Log to the console at INFO, and the Azure SDK at WARNING."""
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(levelname)s - %(asctime)s - %(name)s -  %(message)s",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                },
            },
            "root": {
                "handlers": ["console"],
                "level": "INFO",
            },
            "loggers": {
                "azure.core": {"level": "WARNING"},
            },
        }
    )
