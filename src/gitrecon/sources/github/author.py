"""The catalog of one author's work: which gists and repositories a dataset of it would hold.

    write_catalog("sarverott", Path("datasets/repos-by-sarverott"), client)

Writes one JSON Lines file per kind (``gists.jsonl``, ``repos.jsonl``) and ``manifest.json``.
Public work only, whatever the token could see. Nothing is cloned.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gitrecon.sources.github.api import GitHubClient
from gitrecon.sources.github.gists import gist_catalog
from gitrecon.sources.github.repos import user_repos

KINDS = ("gists", "repos")
MANIFEST = "manifest.json"


def author_catalog(
    username: str,
    client: GitHubClient,
    include_forks: bool = False,
    with_commits: bool = True,
    progress: Callable[[str], None] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """``{"gists": [...], "repos": [...]}``, public only, each oldest first and in the same order every time."""
    gists = [
        g
        for g in gist_catalog(username, client, with_commits=with_commits, progress=progress)
        if g["public"]
    ]
    repos = [
        r for r in user_repos(username, client, include_forks=include_forks) if not r["private"]
    ]
    return {
        "gists": sorted(gists, key=lambda g: (g["created_at"] or "", g["gistID"])),
        "repos": sorted(repos, key=lambda r: (r["created_at"] or "", r["full_name"])),
    }


def manifest(
    username: str, catalog: dict[str, list[dict[str, Any]]], include_forks: bool = False
) -> dict[str, Any]:
    """What the dataset holds, in numbers. ``licenses``: repositories per licence GitHub recognised."""
    repos = catalog["repos"]
    licenses = Counter(r["license"] or "none" for r in repos)
    return {
        "author": username,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "public_only": True,
        "forks_included": include_forks,
        "gists": {
            "count": len(catalog["gists"]),
            "size_bytes": sum(g["size"] for g in catalog["gists"]),
        },
        "repos": {
            "count": len(repos),
            "archived": sum(r["archived"] for r in repos),
            "forks": sum(r["fork"] for r in repos),
            "size_kib": sum(r["size_kib"] for r in repos),
        },
        "licenses": dict(sorted(licenses.items(), key=lambda item: (-item[1], item[0]))),
    }


def save_catalog(
    folder: Path, catalog: dict[str, list[dict[str, Any]]], summary: dict[str, Any]
) -> list[Path]:
    """Write the catalog files; anything else in the folder is left alone."""
    folder.mkdir(parents=True, exist_ok=True)
    texts = {
        f"{kind}.jsonl": "".join(
            json.dumps(row, ensure_ascii=False) + "\n" for row in catalog[kind]
        )
        for kind in KINDS
    }
    texts[MANIFEST] = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    for name, text in texts.items():
        (folder / name).write_text(text, encoding="utf-8")
    return [folder / name for name in texts]
