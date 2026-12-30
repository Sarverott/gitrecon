"""Who is left out: patterns with * and ?."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

from gitrecon.config import resource


def read_ignorelist(path: str | Path | None = None) -> list[str]:
    """Patterns of an ignorelist file (default: ``resources/ignorelist.txt``), lowercase."""
    source = Path(path).expanduser() if path else resource("ignorelist.txt")
    lines = source.read_text(encoding="utf-8").splitlines()
    return [
        line.strip().lower() for line in lines if line.strip() and not line.lstrip().startswith("#")
    ]


@cache
def _matcher(pattern: str) -> re.Pattern:
    # only * and ? are wildcards: "[bot]" in a name is three plain characters, not a character class
    return re.compile(re.escape(pattern).replace(r"\*", ".*").replace(r"\?", "."), re.DOTALL)


def is_ignored(patterns: list[str], *identities: str) -> bool:
    """Whether any of the names / addresses matches a pattern of the ignorelist."""
    return any(
        _matcher(pattern).fullmatch(identity.lower())
        for identity in identities
        if identity
        for pattern in patterns
    )
