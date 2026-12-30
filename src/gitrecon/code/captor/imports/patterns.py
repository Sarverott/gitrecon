"""Imports read by the patterns of ``resources/imports.yml``."""

from __future__ import annotations

import posixpath
import re
from functools import cache
from typing import Any

import yaml

from gitrecon.config import resource


@cache
def rules() -> dict[str, Any]:
    table = yaml.safe_load(resource("imports.yml").read_text(encoding="utf-8"))["languages"]
    for spec in table.values():
        for key in ("patterns", "external"):
            if spec.get(key) and isinstance(spec[key][0], str):
                spec[key] = [re.compile(pattern, re.MULTILINE) for pattern in spec[key]]
    return table


def resolve(
    target: str, file: str, spec: dict[str, Any], files: set[str], by_suffix: dict[str, list[str]]
) -> str | None:
    how = spec.get("resolve", "relative")
    target = target.split("?", maxsplit=1)[0].split("#", maxsplit=1)[0]
    if how == "relative" and not target.startswith("."):
        return None
    folder = posixpath.dirname(file)
    bases = [posixpath.normpath(posixpath.join(folder, target))]
    if how in ("path", "include"):
        bases.append(posixpath.normpath(target.lstrip("/")))
    for base in bases:
        if base.startswith(".."):
            continue
        candidates = [
            base,
            *(base + ext for ext in spec.get("extensions", [])),
            *(posixpath.join(base, index) for index in spec.get("index", [])),
        ]
        if base.endswith(".js"):  # TypeScript sources are imported under the name of their output
            candidates += [base[:-3] + ".ts", base[:-3] + ".tsx"]
        for candidate in candidates:
            if candidate in files:
                return candidate
    if how == "include":
        matches = by_suffix.get(posixpath.basename(target), [])
        matches = [m for m in matches if m == target or m.endswith("/" + target.lstrip("./"))]
        if len(matches) == 1:
            return matches[0]
    return None
