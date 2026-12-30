"""The time in names of written files."""

from __future__ import annotations

from datetime import UTC, datetime


def stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
