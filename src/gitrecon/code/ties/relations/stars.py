"""Stars, the ties after every dependency; read only when asked for."""

from __future__ import annotations

from typing import Any

from gitrecon.code.ties.relations.kinds import STAR, STARRED_BY


def add_star_ties(found: dict[str, Any], client: Any, limit: int = 100) -> None:
    """Add stars to what ``outward_ties`` found: what the owner starred, then who starred this repository.

    They go after every dependency. ``found["stars"]`` holds the totals, so a cut list shows.
    """
    from gitrecon.sources.github.stars import star_ties

    source = found["origin"]
    if not source or source["platform"].lower() != "github.com":
        found["notes"].append("stars not read: the origin is not a repository on github.com")
        return
    try:
        stars = star_ties(client, source["owner"], source["name"], limit)
    except Exception as error:
        found["notes"].append(f"stars not read: {error}")
        return
    starred, users = stars["owner_starred"]["repositories"], stars["starred_by"]["users"]
    found["ties"] += [
        {
            "kind": STAR,
            "ecosystem": "github",
            "name": r["full_name"],
            "detail": r["starred_at"] or "",
        }
        for r in starred
    ]
    found["ties"] += [
        {
            "kind": STARRED_BY,
            "ecosystem": "github",
            "name": u["login"],
            "detail": u["starred_at"] or "",
        }
        for u in users
    ]
    found["counts"] |= {STAR: len(starred), STARRED_BY: len(users)}
    found["stars"] = {
        "owner_starred": stars["owner_starred"]["total"],
        "starred_by": stars["starred_by"]["total"],
        "limit": limit,
    }
    for what, read, total in (
        (
            f"repositories starred by {source['owner']}",
            len(starred),
            stars["owner_starred"]["total"],
        ),
        ("stargazers", len(users), stars["starred_by"]["total"]),
    ):
        if total > read:
            found["notes"].append(f"{what}: {read} of {total} read (--stars N reads more)")
