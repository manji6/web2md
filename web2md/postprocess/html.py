"""Markdown to HTML conversion utilities."""

from __future__ import annotations

from markdown_it import MarkdownIt

_md = MarkdownIt("commonmark", {})


def render_html(markdown: str) -> str:
    """Render Markdown as HTML using markdown-it-py."""

    return _md.render(markdown)
