"""Markdown to HTML conversion utilities."""

from __future__ import annotations

import html
from datetime import datetime

from markdown_it import MarkdownIt

from ..models import MarkdownResult

_md = MarkdownIt("commonmark", {})


def render_html(
    markdown: str,
    *,
    title: str | None = None,
    lang: str = "ja",
    source_url: str | None = None,
    fetched_at: datetime | None = None,
    metadata: MarkdownResult | None = None,
) -> str:
    """Render Markdown as a full HTML document using markdown-it-py."""

    body = _md.render(markdown)
    document_title = html.escape(title or "Document")
    lang_attr = html.escape(lang)

    meta_lines = ["<meta charset=\"utf-8\">"]
    if source_url:
        meta_lines.append(
            f"<meta name=\"source-url\" content=\"{html.escape(source_url)}\">"
        )
    if fetched_at:
        meta_lines.append(
            f"<meta name=\"fetched-at\" content=\"{fetched_at.isoformat()}\">"
        )

    if metadata and metadata.metadata:
        for key, value in metadata.metadata.items():
            meta_lines.append(
                f"<meta name=\"{html.escape(str(key))}\" content=\"{html.escape(str(value))}\">"
            )

    meta_block = "\n".join(meta_lines)

    return (
        "<!DOCTYPE html>\n"
        f"<html lang=\"{lang_attr}\">\n"
        "<head>\n"
        f"{meta_block}\n"
        f"<title>{document_title}</title>\n"
        "</head>\n"
        "<body>\n"
        f"{body}\n"
        "</body>\n"
        "</html>\n"
    )
