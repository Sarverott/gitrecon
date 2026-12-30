"""Stars, in both directions: what a user starred, and who starred a repository."""

from __future__ import annotations

from itertools import islice
from typing import Any

from gitrecon.models.star import Star
from gitrecon.sources.github.api import GitHubClient

__all__ = ["Star", "star_ties", "stargazers", "starred", "starred_raw"]

# Media type that wraps each repo as {"starred_at": ..., "repo": {...}}
STAR_MEDIA_TYPE = "application/vnd.github.star+json"


def starred_raw(client: GitHubClient, login: str, max_pages: int = 1000) -> list[dict[str, Any]]:
    return list(
        client.paginate(f"/users/{login}/starred", max_pages=max_pages, accept=STAR_MEDIA_TYPE)
    )


def starred(client: GitHubClient, login: str, max_pages: int = 1000) -> list[Star]:
    """Every repository ``login`` has starred, newest star first."""
    return [Star.from_api(login, item) for item in starred_raw(client, login, max_pages)]


def _pages(limit: int) -> int:
    return -(-limit // 100)


def stargazers(client: GitHubClient, full_name: str, limit: int = 100) -> list[dict[str, Any]]:
    """``{"login", "starred_at"}`` of who starred a repository, earliest first - at most ``limit``."""
    items = client.paginate(
        f"/repos/{full_name}/stargazers", max_pages=_pages(limit), accept=STAR_MEDIA_TYPE
    )
    return [
        {"login": item["user"]["login"], "starred_at": item.get("starred_at")}
        for item in islice(items, limit)
        if item.get("user")
    ]  # a deleted account leaves no user


def star_ties(client: GitHubClient, owner: str, name: str, limit: int = 100) -> dict[str, Any]:
    """Stars as ties of one repository, both directions, each read up to ``limit``.

    ``{"starred_by": {"total", "users"}, "owner_starred": {"total", "repositories"}, "limit"}``;
    a total above the length of its list means the limit was reached. The owner's stars come
    newest first, stargazers earliest first (GitHub's order). An organization stars nothing.
    """
    total = (client.get(f"/repos/{owner}/{name}").data or {}).get("stargazers_count", 0)
    users = stargazers(client, f"{owner}/{name}", limit) if total else []
    items = client.paginate(
        f"/users/{owner}/starred", max_pages=_pages(limit), accept=STAR_MEDIA_TYPE
    )
    repositories = [
        {
            "full_name": star.repo.full_name,
            "url": star.html_url,
            "starred_at": star.starred_at.isoformat() if star.starred_at else None,
        }
        for star in (Star.from_api(owner, item) for item in islice(items, limit))
    ]
    # the listing has no total: count only when the limit cut it
    starred_total = (
        client.count(f"/users/{owner}/starred") if len(repositories) == limit else len(repositories)
    )
    return {
        "starred_by": {"total": total, "users": users},
        "owner_starred": {"total": starred_total, "repositories": repositories},
        "limit": limit,
    }
