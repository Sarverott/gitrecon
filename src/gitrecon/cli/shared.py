"""What commands of every area share."""

from __future__ import annotations

from typing import TYPE_CHECKING

from gitrecon.config import Config

if TYPE_CHECKING:
    from gitrecon.sources.github.api import GitHubClient


def client(config: Config) -> GitHubClient:
    """The GitHub client; commands call it as ``shared.client``, so that tests can replace it."""
    from gitrecon.sources.github.api import GitHubClient

    return GitHubClient(config)
