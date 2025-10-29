"""Logging configuration for MRI processing."""

import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Setup logging configuration for the application.

    :param level: Logging level (default: logging.INFO)
    """
    # Create formatter
    formatter = logging.Formatter("[%(levelname)s] %(message)s")

    # Setup console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger("mri_processing")
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)

    # Prevent duplicate logs
    root_logger.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for the given module.

    :param name: Name of the module (typically __name__)
    :return: Configured logger instance
    """
    # Setup logging if not already done
    if not logging.getLogger("mri_processing").handlers:
        setup_logging()

    # Return logger for this module
    return logging.getLogger(f'mri_processing.{name.replace("mri_processing.", "")}')
