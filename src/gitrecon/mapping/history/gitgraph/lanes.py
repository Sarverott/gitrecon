"""Which branch a commit belongs to."""

from __future__ import annotations

import re

from gitrecon.mapping.history.gitgraph.log import Commit

PRIORITY = [
    "master",
    "main",
    "trunk",
    "releasing",
    "testing",
    "revision",
    "development",
    "develop",
    "dev",
    "rejection",
]


MERGE_SOURCE = [
    re.compile(r"^Merge pull request #\d+ from [^/\s]+/(\S+)"),
    re.compile(r"^Merge remote-tracking branch '(?:refs/remotes/)?([^']+)'"),  # keeps "origin/x"
    re.compile(r"^Merge branch '([^']+)'"),
    re.compile(r"^Merge branch (\S+)"),
]


def _priority(name: str) -> tuple[int, str]:
    return (PRIORITY.index(name) if name in PRIORITY else len(PRIORITY), name)


def assign_lanes(commits: list[Commit], tips: dict[str, str]) -> list[str]:
    """Set ``commit.lane`` for every commit; returns the lane names in the order they were claimed."""
    by_sha = {c.sha: c for c in commits}
    lanes: list[str] = []

    def claim(start: str, lane: str) -> bool:
        claimed, sha = False, start
        while sha in by_sha and not by_sha[sha].lane:
            by_sha[sha].lane = lane
            claimed = True
            parents = by_sha[sha].parents
            sha = parents[0] if parents else ""
        if claimed and lane not in lanes:
            lanes.append(lane)
        return claimed

    for name in sorted(tips, key=_priority):
        claim(tips[name], name)

    def unique(name: str) -> str:
        candidate, n = name, 2
        while candidate in lanes:
            candidate, n = f"{name}-{n}", n + 1
        return candidate

    # what only a merge brought in: lanes of branches that are gone, newest merge first
    for commit in reversed(commits):
        for parent in commit.parents[1:]:
            if parent in by_sha and not by_sha[parent].lane:
                source = next(
                    (m.group(1) for p in MERGE_SOURCE if (m := p.match(commit.subject))), None
                )
                claim(parent, unique(source or f"merged-{by_sha[parent].short}"))
    for commit in reversed(commits):  # anything left: unreachable through first parents or merges
        if not commit.lane:
            claim(commit.sha, unique(f"detached-{commit.short}"))
    return lanes
