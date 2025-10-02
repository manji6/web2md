"""Base converter protocol."""

from typing import Protocol

from ..models import HtmlDocument, MarkdownResult


class Converter(Protocol):
    """Abstract converter interface."""

    mode: str

    def convert(self, html_doc: HtmlDocument) -> MarkdownResult:
        """Convert HTML to Markdown."""
        raise NotImplementedError
