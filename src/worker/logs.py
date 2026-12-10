"""Structured logging for Cloud Logging."""

import logging
import os

logger = logging.getLogger("text-analysis")


def configure(level=logging.INFO):
    """Route logs to Cloud Logging on Cloud Run, plain stdout anywhere else."""
    logging.basicConfig(level=level)

    if not os.environ.get("K_SERVICE"):
        return

    try:
        import google.cloud.logging

        google.cloud.logging.Client().setup_logging(log_level=level)
    except Exception:
        logger.exception("Falling back to standard output logging")


def log_event(event, level=logging.INFO, **fields):
    """Emit one structured entry carrying `event` plus any additional fields."""
    logger.log(level, event, extra={"json_fields": {"event": event, **fields}})