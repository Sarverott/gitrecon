"""The weakest tie: repositories a repository only mentions, by an address in its code or its text.

    mentions = repository_mentions("~/__WORKSHOP/forge/redscope-technologies/gitrecon")

Code is code, markup and configuration (comments in them included); text is prose. Data files
and lockfiles are not read: they are written by tools and name thousands of repositories
nobody chose to link. Only repositories on GitHub are recognised.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from gitrecon.code.analyze import MAX_FILE_BYTES, _read, repo_files
from gitrecon.code.peeker.languages import detect
from gitrecon.sources.web.links import GITHUB_RESERVED, URL, clean_url

LINK_CODE, LINK_TEXT = "link-code", "link-text"
LOCKFILES = {
    "uv.lock",
    "poetry.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "composer.lock",
    "Gemfile.lock",
    "yarn.lock",
    "pnpm-lock.yaml",
    "package-lock.json",
    "go.sum",
}
IN_CODE = {"code", "markup", "config"}
ADDRESS = re.compile(
    r"^https?://(?:www\.)?(?:github\.com|raw\.githubusercontent\.com)/"
    r"([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/([\w.-]+)",
    re.ASCII,
)


def repository_in(url: str) -> str | None:
    """``owner/name`` of the repository an address points into; ``None`` for anything else."""
    match = ADDRESS.match(clean_url(url))
    if not match or match.group(1).lower() in GITHUB_RESERVED:
        return None
    name = match.group(2).removesuffix(".git").rstrip(".")
    return f"{match.group(1)}/{name}" if name else None


def repository_mentions(root: str | Path) -> list[dict[str, Any]]:
    """``{"name", "kind", "places": ["file:line"]}``: named in code first, then only in text; most named first.

    A repository named in both is ``link-code``, the firmer of the two, with the places in code first.
    """
    root = Path(root).expanduser().resolve()
    found: dict[str, dict[str, Any]] = {}
    for path in dict.fromkeys(repo_files(root)):
        language = detect(path)
        if (
            language is None
            or path.name in LOCKFILES
            or not (language.kind in IN_CODE or language.kind == "prose")
        ):
            continue
        if path.stat().st_size > MAX_FILE_BYTES or (text := _read(path)) is None:
            continue
        kind = LINK_CODE if language.kind in IN_CODE else LINK_TEXT
        for number, line in enumerate(text.splitlines(), start=1):
            for name in dict.fromkeys(repository_in(url) for url in URL.findall(line)):
                if name:
                    entry = found.setdefault(
                        name.lower(), {"name": name, LINK_CODE: [], LINK_TEXT: []}
                    )
                    if kind == LINK_CODE and not entry[LINK_CODE]:
                        entry["name"] = name  # letter case as code has it
                    entry[kind].append(f"{path.relative_to(root).as_posix()}:{number}")
    mentions = [
        {
            "name": e["name"],
            "kind": LINK_CODE if e[LINK_CODE] else LINK_TEXT,
            "places": e[LINK_CODE] + e[LINK_TEXT],
        }
        for e in found.values()
    ]
    return sorted(mentions, key=lambda m: (m["kind"], -len(m["places"]), m["name"].lower()))
