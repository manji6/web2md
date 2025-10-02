from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from web2md.config import AppSettings, load_settings
from web2md.models import HtmlDocument, MarkdownResult, RuntimeOptions, TokenUsage
from web2md.runner import ProcessingError, TaskCollectionError, collect_tasks, run


def _runtime(tmp_path: Path, mode: str = "standard", relative: bool = False) -> RuntimeOptions:
    return RuntimeOptions(
        mode=mode,
        output_dir=tmp_path / "output",
        enable_toc=False,
        images_mode="download",
        output_html=False,
        relative_paths=relative,
    )


def _settings() -> AppSettings:
    return load_settings(settings_path=None)


def test_collect_tasks_single_url() -> None:
    tasks = collect_tasks("https://example.com")
    assert len(tasks) == 1
    assert tasks[0].url == "https://example.com"


def test_collect_tasks_from_file(tmp_path: Path) -> None:
    url_file = tmp_path / "urls.txt"
    url_file.write_text(
        """
# comment
https://example.com

https://example.org
""".strip()
    )
    tasks = collect_tasks(str(url_file))
    assert len(tasks) == 2
    assert tasks[0].url == "https://example.com"
    assert tasks[1].url == "https://example.org"


def test_collect_tasks_empty_file(tmp_path: Path) -> None:
    url_file = tmp_path / "urls.txt"
    url_file.write_text("# no urls\n")
    with pytest.raises(TaskCollectionError):
        collect_tasks(str(url_file))


def test_run_standard_writes_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runtime = _runtime(tmp_path)
    settings = _settings()

    html_doc = HtmlDocument(
        url="https://example.com",
        title="Example",
        fetched_at=datetime.now(timezone.utc),
        content="<h1>Hello</h1><p>World</p>",
        inferred_encoding="utf-8",
    )

    def fake_fetch(url: str, network_settings):  # noqa: ANN001
        return html_doc

    def fake_convert(doc: HtmlDocument) -> MarkdownResult:
        assert doc is html_doc
        return MarkdownResult(markdown="# Hello\n\nWorld", metadata={}, token_usage=None)

    monkeypatch.setattr("web2md.fetcher.http.fetch", fake_fetch)
    monkeypatch.setattr("web2md.converter.standard.convert", fake_convert)

    processed = run(settings, runtime, "https://example.com")
    captured = capsys.readouterr()

    assert processed == 1
    assert "成功 1 件" in captured.out
    assert "トークン使用量" not in captured.out
    assert "保存先:" in captured.out
    output_file = runtime.output_dir / "example-com.md"
    assert str(output_file) in captured.out
    assert "失敗 0 件" in captured.out


def test_run_ai_invokes_ai_converter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runtime = _runtime(tmp_path, mode="ai")
    settings = _settings()

    html_doc = HtmlDocument(
        url="https://example.com",
        title="Example",
        fetched_at=datetime.now(timezone.utc),
        content="<h1>Hello</h1><p>World</p>",
        inferred_encoding="utf-8",
    )

    def fake_fetch(url: str, network_settings):  # noqa: ANN001
        return html_doc

    def fake_convert_with_ai(doc: HtmlDocument, ai_settings, template, client):  # noqa: ANN001
        return MarkdownResult(
            markdown="# AI\n",
            metadata={"mode": "ai"},
            token_usage=TokenUsage(1, 1, 2, Decimal("0.1234")),
        )

    monkeypatch.setattr("web2md.fetcher.http.fetch", fake_fetch)
    monkeypatch.setattr("web2md.converter.ai.load_prompt_template", lambda path: None)
    monkeypatch.setattr("web2md.converter.ai.convert_with_ai", fake_convert_with_ai)
    monkeypatch.setattr("web2md.ai_client.AiClient", lambda api, ai, estimator=None: object())

    processed = run(settings, runtime, "https://example.com")
    captured = capsys.readouterr()

    assert processed == 1
    assert "成功 1 件" in captured.out
    assert "推定コスト" in captured.out
    assert "保存先:" in captured.out
    output_file = runtime.output_dir / "example-com.md"
    assert str(output_file) in captured.out
    assert "トークン使用量" in captured.out


def test_run_reports_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runtime = _runtime(tmp_path)
    settings = _settings()

    html_doc = HtmlDocument(
        url="https://example.com",
        title="Example",
        fetched_at=datetime.now(timezone.utc),
        content="<h1>Hello</h1><p>World</p>",
        inferred_encoding="utf-8",
    )

    def fake_fetch(url: str, network_settings):  # noqa: ANN001
        return html_doc

    def fake_convert(doc: HtmlDocument) -> MarkdownResult:
        raise RuntimeError("convert error")

    monkeypatch.setattr("web2md.fetcher.http.fetch", fake_fetch)
    monkeypatch.setattr("web2md.converter.standard.convert", fake_convert)

    with pytest.raises(ProcessingError):
        run(settings, runtime, "https://example.com")

    captured = capsys.readouterr()
    assert "失敗 1 件" in captured.out


def test_run_relative_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runtime = _runtime(tmp_path, relative=True)
    settings = _settings()

    html_doc = HtmlDocument(
        url="https://example.com",
        title="Example",
        fetched_at=datetime.now(timezone.utc),
        content="<h1>Hello</h1><p>World</p>",
        inferred_encoding="utf-8",
    )

    def fake_fetch(url: str, network_settings):  # noqa: ANN001
        return html_doc

    def fake_convert(doc: HtmlDocument) -> MarkdownResult:
        return MarkdownResult(markdown="# Hello", metadata={}, token_usage=None)

    monkeypatch.setattr("web2md.fetcher.http.fetch", fake_fetch)
    monkeypatch.setattr("web2md.converter.standard.convert", fake_convert)

    processed = run(settings, runtime, "https://example.com")
    captured = capsys.readouterr()

    assert processed == 1
    assert "保存先:" in captured.out
    # relative path should not contain tmp_path absolute prefix
    assert str(runtime.output_dir) not in captured.out
    assert "example-com.md" in captured.out
