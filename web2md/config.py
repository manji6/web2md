"""Configuration loading utilities."""

from __future__ import annotations

import configparser
import os
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Mapping, Optional

_DEFAULT_SETTINGS_FILE = Path("settings.ini")
_WEB2MD_API_KEY_ENV = "WEB2MD_API_KEY"


@dataclass
class CliSettings:
    """CLI-related defaults loaded from settings.ini."""

    default_mode: str
    default_output_dir: Path
    enable_toc: bool
    images_mode: str
    log_to_stdout: bool
    log_file: Optional[Path]


@dataclass
class AiSettings:
    """AI conversion related options."""

    model: str
    max_input_tokens: int
    max_output_tokens: int
    prompt_template: Path
    prompt_token_rate: Optional[Decimal] = None
    completion_token_rate: Optional[Decimal] = None


@dataclass
class ApiSettings:
    """External API configuration."""

    provider: str
    api_key: Optional[str]
    api_base: str


@dataclass
class NetworkSettings:
    """HTTP/network behaviour configuration."""

    fetch_timeout_seconds: int
    retry_backoff_seconds: int
    max_retries: int


@dataclass
class LoggingSettings:
    """Logging preferences."""

    stdout_level: str
    file_level: str


@dataclass
class AppSettings:
    """Aggregate application settings."""

    cli: CliSettings
    ai: AiSettings
    api: ApiSettings
    network: NetworkSettings
    logging: LoggingSettings
    source_path: Optional[Path]


def load_settings(
    settings_path: Optional[Path] = None,
    *,
    environ: Mapping[str, str] | None = None,
) -> AppSettings:
    """Load application settings from an INI file with sensible defaults."""

    environ = environ or os.environ
    candidate_path = _resolve_settings_path(settings_path)
    parser = configparser.ConfigParser()

    if candidate_path and candidate_path.exists():
        parser.read(candidate_path, encoding="utf-8")
    else:
        candidate_path = None

    cli_section = parser["cli"] if parser.has_section("cli") else {}
    ai_section = parser["ai"] if parser.has_section("ai") else {}
    api_section = parser["api"] if parser.has_section("api") else {}
    network_section = parser["network"] if parser.has_section("network") else {}
    logging_section = parser["logging"] if parser.has_section("logging") else {}

    cli_settings = CliSettings(
        default_mode=cli_section.get("default_mode", "standard"),
        default_output_dir=_to_path(
            cli_section.get("default_output_dir", "output"), candidate_path
        ),
        enable_toc=_to_bool(cli_section.get("enable_toc", "false")),
        images_mode=cli_section.get("images_mode", "download"),
        log_to_stdout=_to_bool(cli_section.get("log_to_stdout", "false")),
        log_file=_optional_path(cli_section.get("log_file"), candidate_path),
    )

    ai_settings = AiSettings(
        model=ai_section.get("model", "gpt-5-large"),
        max_input_tokens=int(ai_section.get("max_input_tokens", "8000")),
        max_output_tokens=int(ai_section.get("max_output_tokens", "4000")),
        prompt_template=_to_path(
            ai_section.get("prompt_template", "prompts/default_prompt.md"),
            candidate_path,
        ),
        prompt_token_rate=_optional_decimal(ai_section.get("prompt_token_rate")),
        completion_token_rate=_optional_decimal(ai_section.get("completion_token_rate")),
    )

    api_settings = ApiSettings(
        provider=api_section.get("provider", "openai"),
        api_key=_env_override(
            environ,
            api_section.get("api_key"),
            _WEB2MD_API_KEY_ENV,
        ),
        api_base=api_section.get("api_base", "https://api.openai.com/v1"),
    )

    network_settings = NetworkSettings(
        fetch_timeout_seconds=int(network_section.get("fetch_timeout_seconds", "10")),
        retry_backoff_seconds=int(network_section.get("retry_backoff_seconds", "1")),
        max_retries=int(network_section.get("max_retries", "1")),
    )

    logging_settings = LoggingSettings(
        stdout_level=logging_section.get("stdout_level", "warning"),
        file_level=logging_section.get("file_level", "info"),
    )

    return AppSettings(
        cli=cli_settings,
        ai=ai_settings,
        api=api_settings,
        network=network_settings,
        logging=logging_settings,
        source_path=candidate_path,
    )


def _resolve_settings_path(candidate: Optional[Path]) -> Optional[Path]:
    if candidate:
        return candidate
    default_path = Path.cwd() / _DEFAULT_SETTINGS_FILE
    if default_path.exists():
        return default_path
    return None


def _to_bool(raw: str) -> bool:
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _to_path(raw: str, base: Optional[Path]) -> Path:
    path = Path(raw)
    if not path.is_absolute() and base:
        return base.parent / path
    return path


def _optional_path(raw: Optional[str], base: Optional[Path]) -> Optional[Path]:
    if not raw:
        return None
    raw = raw.strip()
    if not raw:
        return None
    return _to_path(raw, base)


def _optional_decimal(raw: Optional[str]) -> Optional[Decimal]:
    if not raw:
        return None
    raw = raw.strip()
    if not raw:
        return None
    try:
        return Decimal(raw)
    except Exception:
        return None


def _env_override(
    environ: Mapping[str, str],
    config_value: Optional[str],
    env_key: str,
) -> Optional[str]:
    if env_key in environ and environ[env_key]:
        return environ[env_key]
    if config_value and config_value.strip():
        return config_value.strip()
    return None
