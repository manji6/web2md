"""Standard converter using markdownify."""

from __future__ import annotations

from typing import Dict

from markdownify import markdownify as md

from ..models import HtmlDocument, MarkdownResult


def convert(html_doc: HtmlDocument) -> MarkdownResult:
    """Convert HTML to Markdown using markdownify with project defaults."""

    markdown = md(
        html_doc.content,
        heading_style="ATX",
        bullets="-",
        strip_comments=True,
    ).strip()

    metadata: Dict[str, str] = {}
    if html_doc.title:
        metadata["title"] = html_doc.title

    return MarkdownResult(
        markdown=markdown,
        metadata=metadata,
        token_usage=None,
    )
