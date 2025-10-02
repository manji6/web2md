"""Shared data models for Web2MD."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class FetchTask:
    """Represents a single page to fetch and convert."""

    url: str


@dataclass
class HtmlDocument:
    """Fetched HTML document with metadata."""

    url: str
    title: Optional[str]
    fetched_at: datetime
    content: str
    inferred_encoding: Optional[str]


@dataclass
class TokenUsage:
    """Holds token usage information for AI conversions."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: Optional[Decimal]


@dataclass
class MarkdownResult:
    """Result of converting an HTML document to Markdown."""

    markdown: str
    metadata: Dict[str, Any]
    token_usage: Optional[TokenUsage]


@dataclass
class RuntimeOptions:
    """Runtime CLI options resolved after merging settings and flags."""

    mode: str
    output_dir: Path
    enable_toc: bool
    images_mode: str
    output_html: bool
    relative_paths: bool
