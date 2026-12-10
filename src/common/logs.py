"""Structured logging for Cloud Logging."""

import logging
import os

logger = logging.getLogger("text-analysis")


def configure(level=logging.INFO):
    """Route logs to Cloud Logging on Cloud Run, plain stdout anywhere else."""
    if os.environ.get("K_SERVICE"):
        try:
            import google.cloud.logging

            google.cloud.logging.Client().setup_logging(log_level=level)
            return
        except Exception as error:
            logging.basicConfig(level=level)
            logger.warning("Cloud Logging setup failed, using stdout: %s", error)
            return

    logging.basicConfig(level=level)


def log_event(event, level=logging.INFO, **fields):
    """Emit one structured entry carrying `event` plus any additional fields."""
    logger.log(level, event, extra={"json_fields": {"event": event, **fields}})