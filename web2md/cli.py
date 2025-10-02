"""Command line interface entry point."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import List

from .config import CliSettings, load_settings
from .fetcher.http import FetchError
from .logging import configure_logging
from .models import RuntimeOptions
from .runner import ProcessingError, TaskCollectionError, run

logger = logging.getLogger("web2md.cli")


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="web2md")
    parser.add_argument(
        "--url",
        "-u",
        required=True,
        help="URL to process or path to a text file containing URLs",
    )
    parser.add_argument(
        "--mode",
        "-m",
        choices=["standard", "ai"],
        help="Conversion mode",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        help="Output directory",
    )
    parser.add_argument(
        "--toc",
        "-t",
        action="store_true",
        help="Enable table of contents generation",
    )
    parser.add_argument(
        "--images",
        "-I",
        choices=["ignore", "download", "link"],
        help="Image handling strategy",
    )
    parser.add_argument(
        "--output-html",
        "-H",
        action="store_true",
        help="Emit HTML output alongside Markdown",
    )
    parser.add_argument(
        "--relative-paths",
        action="store_true",
        help="Display output paths relative to current working directory",
    )
    parser.add_argument(
        "--config",
        "-c",
        help="Path to settings.ini",
    )
    parser.add_argument(
        "--log",
        action="store_true",
        help="Enable verbose logging to stdout",
    )
    parser.add_argument(
        "--log-file",
        help="Write logs to the given file",
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Reduce console output",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show version and exit",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    args = parse_args(argv)

    if args.version:
        print("web2md 0.1.0")
        return 0

    settings_path = Path(args.config) if args.config else None
    settings = load_settings(settings_path)
    merged_cli = _merge_cli_settings(settings.cli, args)

    configure_logging(merged_cli, settings.logging, quiet=args.quiet)

    runtime_options = _build_runtime_options(merged_cli, args)

    try:
        result = run(settings, runtime_options, args.url)
    except (TaskCollectionError, FetchError, ValueError, ProcessingError) as exc:
        message = f"エラー: {exc}"
        print(message, file=sys.stderr)
        logger.error(message)
        return 1
    except Exception as exc:  # pragma: no cover - safety net
        print(f"予期せぬエラー: {exc}", file=sys.stderr)
        logger.exception("Unexpected error")
        return 1

    return 0 if isinstance(result, int) and result >= 0 else 1


def _merge_cli_settings(cli_settings: CliSettings, args: argparse.Namespace) -> CliSettings:
    output_dir = Path(args.output_dir) if args.output_dir else cli_settings.default_output_dir
    log_file = Path(args.log_file) if args.log_file else cli_settings.log_file
    return CliSettings(
        default_mode=args.mode or cli_settings.default_mode,
        default_output_dir=output_dir,
        enable_toc=args.toc or cli_settings.enable_toc,
        images_mode=args.images or cli_settings.images_mode,
        log_to_stdout=args.log or cli_settings.log_to_stdout,
        log_file=log_file,
    )


def _build_runtime_options(
    cli_settings: CliSettings,
    args: argparse.Namespace,
) -> RuntimeOptions:
    return RuntimeOptions(
        mode=cli_settings.default_mode,
        output_dir=cli_settings.default_output_dir,
        enable_toc=cli_settings.enable_toc,
        images_mode=cli_settings.images_mode,
        output_html=bool(args.output_html),
        relative_paths=bool(getattr(args, "relative_paths", False)),
    )
