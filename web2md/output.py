"""Output helpers for writing Markdown, HTML, and assets."""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urlparse

from .utils.hash import hash_url
from .utils.slug import slugify


def derive_markdown_path(url: str, output_dir: Path) -> Path:
    """Derive the Markdown output path for a given URL."""

    parsed = urlparse(url)
    host = parsed.netloc or parsed.path
    path_segments = [segment for segment in parsed.path.split("/") if segment]

    slug_parts = []
    if host:
        slug_parts.append(slugify(host))
    for segment in path_segments:
        slugged = slugify(unquote(segment))
        if slugged:
            slug_parts.append(slugged)

    slug = "-".join(filter(None, slug_parts)) or "index"

    if parsed.path.endswith("/") and slug != "index":
        slug = f"{slug}-index"

    candidate = output_dir / f"{slug}.md"

    if parsed.query:
        slug = f"{slug}-{hash_url(parsed.query)}"
        candidate = output_dir / f"{slug}.md"

    if candidate.exists():
        slug = f"{slug}-{hash_url(url)}"
        candidate = output_dir / f"{slug}.md"

    return candidate


def derive_html_path(markdown_path: Path) -> Path:
    """Return the HTML path based on a Markdown path."""

    return markdown_path.with_suffix(".html")


def ensure_directory(path: Path) -> None:
    """Ensure the parent directory for a path exists."""

    path.parent.mkdir(parents=True, exist_ok=True)


def write_text(path: Path, content: str) -> None:
    """Write text content to disk, ensuring directories exist."""

    ensure_directory(path)
    path.write_text(content, encoding="utf-8")


def write_binary(path: Path, data: bytes) -> None:
    """Write binary content to disk, ensuring directories exist."""

    ensure_directory(path)
    path.write_bytes(data)


def derive_image_filename(image_url: str, *, suffix: Optional[str] = None) -> str:
    """Generate a deterministic filename for an image URL."""

    base = hash_url(image_url)
    if suffix:
        cleaned = suffix.lstrip(".")
        return f"{base}.{cleaned}"
    return base
