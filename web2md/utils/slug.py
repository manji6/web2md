"""Slug generation helpers."""

from __future__ import annotations

import re

_SLUG_PATTERN = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    """Return a URL-friendly slug composed of lowercase letters, numbers, and dashes."""

    normalized = value.strip().lower()
    if not normalized:
        return ""
    normalized = _SLUG_PATTERN.sub("-", normalized)
    normalized = normalized.strip("-")
    # Collapse repeated dashes that may result from replacement
    normalized = re.sub(r"-+", "-", normalized)
    return normalized
