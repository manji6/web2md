"""HTTP fetching utilities."""

from __future__ import annotations

import html
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from requests import Response

from ..config import NetworkSettings
from ..models import HtmlDocument

_TRANSIENT_STATUS = {429, 503}


class FetchError(RuntimeError):
    """Raised when fetching a URL ultimately fails."""


def fetch(
    url: str,
    network_settings: NetworkSettings,
    *,
    session: Optional[requests.Session] = None,
) -> HtmlDocument:
    """Fetch a URL and return an HtmlDocument, applying retry policy."""

    requester = session.get if session else requests.get
    attempts = network_settings.max_retries + 1

    last_error: Optional[Exception] = None
    for attempt in range(attempts):
        try:
            response = requester(url, timeout=network_settings.fetch_timeout_seconds)
        except requests.RequestException as exc:  # network error
            last_error = exc
            if attempt < network_settings.max_retries:
                time.sleep(network_settings.retry_backoff_seconds)
                continue
            raise FetchError(f"Network error while fetching '{url}': {exc}") from exc

        if response.status_code in _TRANSIENT_STATUS and attempt < network_settings.max_retries:
            time.sleep(network_settings.retry_backoff_seconds)
            continue

        if response.status_code >= 400:
            raise FetchError(f"HTTP {response.status_code} for '{url}'")

        return _to_document(url, response)

    raise FetchError(f"Failed to fetch '{url}' after {attempts} attempts") from last_error


def _to_document(url: str, response: Response) -> HtmlDocument:
    content = response.text
    encoding = response.encoding or getattr(response, "apparent_encoding", None)
    title = _extract_title(content)
    return HtmlDocument(
        url=url,
        title=title,
        fetched_at=datetime.now(timezone.utc),
        content=content,
        inferred_encoding=encoding,
    )


def _extract_title(content: str) -> Optional[str]:
    match = re.search(r"<title\b[^>]*>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    raw_title = match.group(1).strip()
    return html.unescape(raw_title) if raw_title else None
