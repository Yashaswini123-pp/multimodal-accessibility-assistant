"""
Structured logging utility for the Multimodal Accessibility Assistant Backend.
Provides consistent JSON-friendly log format with request context.
"""
import logging
import sys
from datetime import datetime, timezone


class UTCFormatter(logging.Formatter):
    """Custom formatter using UTC timestamps."""

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:  # noqa: N802
        dt = datetime.fromtimestamp(record.created, tz=timezone.utc)
        return dt.isoformat()

    def format(self, record: logging.LogRecord) -> str:
        record.utc_time = self.formatTime(record)
        return super().format(record)


def get_logger(name: str) -> logging.Logger:
    """
    Return a configured logger for the given module name.
    Avoids duplicate handlers on repeated calls.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    fmt = UTCFormatter(
        fmt="[%(utc_time)s] %(levelname)-8s | %(name)s | %(message)s"
    )
    handler.setFormatter(fmt)
    logger.addHandler(handler)
    logger.propagate = False
    return logger


# Root application logger
app_logger = get_logger("accessibility_backend")
