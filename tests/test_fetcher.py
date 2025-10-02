from __future__ import annotations

import types

import pytest
import requests

from web2md.config import NetworkSettings
from web2md.fetcher.http import FetchError, fetch


class DummyResponse:
    def __init__(self, status_code: int = 200, text: str = "", encoding: str | None = "utf-8"):
        self.status_code = status_code
        self.text = text
        self.encoding = encoding
        self.apparent_encoding = encoding


class DummySession:
    def __init__(self, responses: list[object]):
        self._responses = responses
        self.calls = 0

    def get(self, url: str, timeout: int):
        self.calls += 1
        if not self._responses:
            raise RuntimeError("No more responses queued")
        outcome = self._responses.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _network(max_retries: int = 1) -> NetworkSettings:
    return NetworkSettings(
        fetch_timeout_seconds=1,
        retry_backoff_seconds=0,
        max_retries=max_retries,
    )


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("web2md.fetcher.http.time.sleep", lambda _: None)


def test_fetch_success_extracts_title() -> None:
    html_text = "<html><head><title>Example</title></head><body></body></html>"
    session = DummySession([DummyResponse(200, html_text)])
    doc = fetch("https://example.com", _network(), session=session)
    assert doc.title == "Example"
    assert doc.content == html_text


def test_fetch_retries_on_transient_status() -> None:
    session = DummySession([DummyResponse(429), DummyResponse(200, "ok")])
    doc = fetch("https://example.com", _network(), session=session)
    assert session.calls == 2
    assert doc.content == "ok"


def test_fetch_retries_on_network_error() -> None:
    session = DummySession([requests.exceptions.Timeout(), DummyResponse(200, "ok")])
    doc = fetch("https://example.com", _network(), session=session)
    assert session.calls == 2
    assert doc.content == "ok"


def test_fetch_fails_on_non_transient_status() -> None:
    session = DummySession([DummyResponse(404)])
    with pytest.raises(FetchError):
        fetch("https://example.com", _network(), session=session)


def test_fetch_exhausts_retries() -> None:
    session = DummySession([DummyResponse(503), DummyResponse(503)])
    with pytest.raises(FetchError):
        fetch("https://example.com", _network(max_retries=1), session=session)
    assert session.calls == 2
