"""TOC generation utilities."""

from __future__ import annotations

import re
from typing import List

from ..utils.slug import slugify

_HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*)")


def add_toc(markdown: str) -> str:
    """Insert a table of contents at the beginning of the document."""

    headings = _extract_headings(markdown)
    if not headings:
        return markdown

    toc_lines = ["## Table of Contents"]
    for level, title in headings:
        anchor = slugify(title)
        indent = "  " * (level - 1)
        toc_lines.append(f"{indent}- [{title}](#{anchor})")

    toc_block = "\n".join(toc_lines)
    return f"{toc_block}\n\n{markdown}" if markdown else toc_block


def _extract_headings(markdown: str) -> List[tuple[int, str]]:
    headings: List[tuple[int, str]] = []
    for line in markdown.splitlines():
        match = _HEADING_PATTERN.match(line)
        if not match:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        if title:
            headings.append((level, title))
    return headings
