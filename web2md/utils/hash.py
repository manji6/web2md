"""Hashing helpers."""

from __future__ import annotations

import hashlib


def hash_url(value: str, *, length: int = 8) -> str:
    """Return a short stable hash for a URL or any string value."""

    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()
    return digest[:length]
