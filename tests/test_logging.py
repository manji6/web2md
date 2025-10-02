import logging
from pathlib import Path

from web2md.config import CliSettings
from web2md.logging import configure_logging
from web2md.config import LoggingSettings


def _base_cli(tmp_path: Path) -> CliSettings:
    return CliSettings(
        default_mode="standard",
        default_output_dir=tmp_path,
        enable_toc=False,
        images_mode="download",
        log_to_stdout=False,
        log_file=None,
    )


def test_configure_logging_stdout(tmp_path: Path) -> None:
    cli_settings = _base_cli(tmp_path)
    cli_settings.log_to_stdout = True
    logger = configure_logging(
        cli_settings,
        LoggingSettings(stdout_level="info", file_level="debug"),
    )
    handlers = [type(h) for h in logger.handlers]
    assert logging.StreamHandler in handlers


def test_configure_logging_file(tmp_path: Path) -> None:
    cli_settings = _base_cli(tmp_path)
    cli_settings.log_file = tmp_path / "logs" / "app.log"
    logger = configure_logging(
        cli_settings,
        LoggingSettings(stdout_level="warning", file_level="info"),
    )
    handlers = [type(h) for h in logger.handlers]
    assert logging.FileHandler in handlers
    assert cli_settings.log_file.exists()


def test_configure_logging_quiet(tmp_path: Path) -> None:
    cli_settings = _base_cli(tmp_path)
    cli_settings.log_to_stdout = True
    logger = configure_logging(
        cli_settings,
        LoggingSettings(stdout_level="info", file_level="info"),
        quiet=True,
    )
    assert not any(isinstance(h, logging.StreamHandler) for h in logger.handlers)
    assert any(isinstance(h, logging.NullHandler) for h in logger.handlers)
