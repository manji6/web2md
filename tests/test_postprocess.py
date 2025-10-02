from datetime import datetime, timezone
from pathlib import Path

import pytest

from web2md.config import NetworkSettings
from web2md.models import HtmlDocument
from web2md.postprocess import html as html_renderer
from web2md.postprocess import images as image_processor
from web2md.postprocess import toc as toc_builder


def _doc(url: str = "https://example.com") -> HtmlDocument:
    return HtmlDocument(
        url=url,
        title="Example",
        fetched_at=datetime.now(timezone.utc),
        content="",
        inferred_encoding="utf-8",
    )


def test_add_toc_inserts_block() -> None:
    markdown = "# Title\n\n## Section\n"
    result = toc_builder.add_toc(markdown)
    assert "## Table of Contents" in result
    assert "- [Title](#title)" in result
    assert "- [Section](#section)" in result


def test_add_toc_no_headings() -> None:
    markdown = "Just text"
    assert toc_builder.add_toc(markdown) == markdown


def test_process_images_ignore() -> None:
    markdown = "![alt](https://example.com/image.png)"
    result, downloaded = image_processor.process_images(
        markdown,
        "ignore",
        _doc(),
        Path("/tmp"),
        NetworkSettings(fetch_timeout_seconds=1, retry_backoff_seconds=0, max_retries=0),
    )
    assert "!" not in result
    assert downloaded == []


def test_process_images_download(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    markdown = "Content ![alt](/images/foo.png)"  # relative path
    calls = []

    class DummyResponse:
        def __init__(self):
            self.headers = {"Content-Type": "image/png"}
            self.content = b"binary"

        def raise_for_status(self) -> None:
            return None

    class DummySession:
        def get(self, url, timeout):  # noqa: ANN001
            calls.append((url, timeout))
            return DummyResponse()

    monkeypatch.setattr(image_processor.requests, "Session", DummySession)

    result, downloaded = image_processor.process_images(
        markdown,
        "download",
        _doc("https://example.com/docs/page"),
        tmp_path,
        NetworkSettings(fetch_timeout_seconds=5, retry_backoff_seconds=0, max_retries=0),
    )

    assert "images/" in result
    assert len(downloaded) == 1
    assert downloaded[0].read_bytes() == b"binary"
    assert calls[0][0] == "https://example.com/images/foo.png"


def test_render_html() -> None:
    result = html_renderer.render_html(
        "# Title", title="Sample", source_url="https://example.com", fetched_at=datetime.now(timezone.utc)
    )
    assert result.startswith("<!DOCTYPE html>")
    assert "<html" in result
    assert "<title>Sample</title>" in result
    assert "<h1>Title</h1>" in result
    assert result.rstrip().endswith("</html>")
