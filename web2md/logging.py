"""Logging helpers for Web2MD."""

from __future__ import annotations

import logging
from logging import Logger
from pathlib import Path
from typing import Optional

from .config import CliSettings, LoggingSettings

_LOGGER_NAME = "web2md"


def configure_logging(
    cli_settings: CliSettings,
    logging_settings: LoggingSettings,
    *,
    quiet: bool = False,
) -> Logger:
    """Configure logging based on settings and return the package logger."""

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.DEBUG)

    _clear_handlers(logger)

    if cli_settings.log_to_stdout and not quiet:
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(_level_from_name(logging_settings.stdout_level))
        stream_handler.setFormatter(_default_formatter())
        logger.addHandler(stream_handler)

    log_file = cli_settings.log_file
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(_level_from_name(logging_settings.file_level))
        file_handler.setFormatter(_default_formatter())
        logger.addHandler(file_handler)

    if not logger.handlers:
        logger.addHandler(logging.NullHandler())

    return logger


def _clear_handlers(logger: Logger) -> None:
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


def _default_formatter() -> logging.Formatter:
    return logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")


def _level_from_name(name: Optional[str]) -> int:
    if not name:
        return logging.INFO
    level = logging.getLevelName(name.upper())
    if isinstance(level, int):
        return level
    return logging.INFO
