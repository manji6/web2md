from pathlib import Path

import pytest

from web2md import cli
from web2md.config import CliSettings
from web2md.models import RuntimeOptions
from web2md.runner import ProcessingError, TaskCollectionError


def test_parse_args_requires_url() -> None:
    with pytest.raises(SystemExit):
        cli.parse_args([])


def test_parse_args_defaults(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = tmp_path / "settings.ini"
    config_path.write_text("[cli]\nimages_mode = link\n")
    monkeypatch.chdir(tmp_path)
    args = cli.parse_args(["--url", "https://example.com"])  # ensures no crash
    assert args.url == "https://example.com"
    assert args.relative_paths is False


def test_merge_cli_settings(tmp_path: Path) -> None:
    settings = CliSettings(
        default_mode="standard",
        default_output_dir=tmp_path,
        enable_toc=False,
        images_mode="download",
        log_to_stdout=False,
        log_file=None,
    )
    args = cli.argparse.Namespace(
        mode="ai",
        output_dir=str(tmp_path / "data"),
        toc=True,
        images="link",
        log=True,
        log_file=str(tmp_path / "logs"),
        output_html=False,
        relative_paths=True,
    )
    merged = cli._merge_cli_settings(settings, args)
    assert merged.default_mode == "ai"
    assert merged.enable_toc is True
    assert merged.images_mode == "link"
    assert merged.log_to_stdout is True
    assert merged.log_file == tmp_path / "logs"


def test_build_runtime_options(tmp_path: Path) -> None:
    cli_settings = CliSettings(
        default_mode="ai",
        default_output_dir=tmp_path,
        enable_toc=True,
        images_mode="link",
        log_to_stdout=False,
        log_file=None,
    )
    args = cli.argparse.Namespace(output_html=True, relative_paths=True)
    runtime = cli._build_runtime_options(cli_settings, args)
    assert isinstance(runtime, RuntimeOptions)
    assert runtime.mode == "ai"
    assert runtime.output_dir == tmp_path
    assert runtime.enable_toc is True
    assert runtime.images_mode == "link"
    assert runtime.output_html is True
    assert runtime.relative_paths is True


def _base_args(tmp_path: Path) -> cli.argparse.Namespace:
    return cli.argparse.Namespace(
        url="https://example.com",
        mode=None,
        output_dir=None,
        toc=False,
        images=None,
        output_html=False,
        config=None,
        log=False,
        log_file=None,
        quiet=False,
        version=False,
        relative_paths=False,
    )


def test_main_handles_task_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    args = _base_args(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "parse_args", lambda argv: args)
    monkeypatch.setattr(cli, "configure_logging", lambda *a, **k: None)
    monkeypatch.setattr(cli, "run", lambda settings, runtime, url: (_ for _ in ()).throw(TaskCollectionError("no urls")))

    exit_code = cli.main([])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "エラー" in captured.err


def test_main_handles_processing_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    args = _base_args(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "parse_args", lambda argv: args)
    monkeypatch.setattr(cli, "configure_logging", lambda *a, **k: None)
    monkeypatch.setattr(cli, "run", lambda settings, runtime, url: (_ for _ in ()).throw(ProcessingError("failed")))

    exit_code = cli.main([])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "failed" in captured.err
