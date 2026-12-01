"""Human-readable structured file logging for signature-printer."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from signature_printer.config import default_log_path

LOGGER_NAME = "signature_printer"


def configure_logging(log_file: Path | None = None) -> Path | None:
    """Configure rotating human-readable structured logging and return the log path."""
    target = log_file or default_log_path()

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    for existing in list(logger.handlers):
        existing.close()
        logger.removeHandler(existing)

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            target,
            maxBytes=1_048_576,
            backupCount=3,
            encoding="utf-8",
        )
    except OSError:
        logger.addHandler(logging.NullHandler())
        return None

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return target
