"""What the readers share: comments, folders, types."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Callable

Texts = Callable[[str], str | None]  # file -> its text, None when unreadable


Targets = tuple[set[str], set[str]]


BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)


LINE_COMMENT = re.compile(r"//[^\n]*")


def folder_of(file: str) -> str:
    return posixpath.dirname(file)


def folders_above(folder: str) -> list[str]:
    """``a/b`` -> ``["a/b", "a", ""]``."""
    parts = folder.split("/") if folder else []
    return ["/".join(parts[:end]) for end in range(len(parts), -1, -1)]
