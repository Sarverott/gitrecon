"""The kinds of outward ties, the firmest first."""

from __future__ import annotations

STAR, STARRED_BY = "star", "starred-by"  # after every dependency; read only when asked for


FORK, LOCAL, REGISTRY, CUSTOM_REGISTRY, GIT, HTTP = (
    "fork",
    "local",
    "registry",
    "custom-registry",
    "git",
    "http",
)


# the firmest tie first; `local` (a path on disk: file:, link:, workspace:) is a neighbour of the second circle
OUTWARD_ORDER = [FORK, LOCAL, REGISTRY, CUSTOM_REGISTRY, GIT, HTTP]
