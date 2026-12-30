"""Collecting commands, a file each: they bring data in."""

import argparse

from gitrecon.cli.collect import (
    archive,
    author_catalog,
    blog,
    events,
    feeds,
    gist_catalog,
    gist_clone,
    gists,
    links,
    org_clone,
    org_repos,
    orgs,
    repo_clone,
    repos,
    rfc,
    stars,
)

COMMANDS = (
    events,
    gists,
    gist_catalog,
    gist_clone,
    author_catalog,
    repos,
    orgs,
    org_repos,
    repo_clone,
    org_clone,
    stars,
    archive,
    links,
    feeds,
    rfc,
    blog,
)  # in the order of --help


def register(sub: argparse._SubParsersAction) -> None:
    for command in COMMANDS:
        command.register(sub)
