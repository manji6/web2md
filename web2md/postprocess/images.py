"""Image handling utilities."""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path
from typing import List, Tuple
from urllib.parse import urljoin, urlparse

import requests

from ..config import NetworkSettings
from ..models import HtmlDocument
from ..output import derive_image_filename, write_binary

_IMAGE_PATTERN = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<url>[^\)]+)\)")


class ImageProcessingError(RuntimeError):
    """Raised when image downloading fails."""


def process_images(
    markdown: str,
    mode: str,
    document: HtmlDocument,
    output_dir: Path,
    network_settings: NetworkSettings,
    *,
    session: requests.Session | None = None,
) -> Tuple[str, List[Path]]:
    """Process images in Markdown according to the configured mode."""

    if mode == "ignore":
        return _strip_images(markdown), []
    if mode == "link":
        return markdown, []
    if mode == "download":
        return _download_images(markdown, document, output_dir, network_settings, session=session)
    raise ValueError(f"Unknown images mode: {mode}")


def _strip_images(markdown: str) -> str:
    return _IMAGE_PATTERN.sub("", markdown)


def _download_images(
    markdown: str,
    document: HtmlDocument,
    output_dir: Path,
    network_settings: NetworkSettings,
    *,
    session: requests.Session | None = None,
) -> Tuple[str, List[Path]]:
    images_dir = output_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    downloaded: List[Path] = []
    session = session or requests.Session()

    def replacement(match: re.Match[str]) -> str:
        url = match.group("url").strip()
        full_url = urljoin(document.url, url)
        try:
            path = _download_image(full_url, images_dir, network_settings, session)
        except requests.RequestException as exc:  # pragma: no cover - simple passthrough
            raise ImageProcessingError(f"Failed to download image '{full_url}': {exc}") from exc
        downloaded.append(path)
        relative = Path("images") / path.name
        alt = match.group("alt")
        return f"![{alt}]({relative.as_posix()})"

    new_markdown = _IMAGE_PATTERN.sub(replacement, markdown)
    return new_markdown, downloaded


def _download_image(
    url: str,
    images_dir: Path,
    network_settings: NetworkSettings,
    session: requests.Session,
) -> Path:
    timeout = network_settings.fetch_timeout_seconds
    response = session.get(url, timeout=timeout)
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")
    suffix = _suffix_from_content_type(content_type)
    if not suffix:
        suffix = Path(urlparse(url).path).suffix.lstrip(".") or None

    filename = derive_image_filename(url, suffix=suffix)
    path = images_dir / filename
    write_binary(path, response.content)
    return path


def _suffix_from_content_type(content_type: str) -> str | None:
    if not content_type:
        return None
    mime = content_type.split(";")[0].strip()
    if not mime:
        return None
    suffix = mimetypes.guess_extension(mime)
    if suffix:
        return suffix.lstrip(".")
    return None
