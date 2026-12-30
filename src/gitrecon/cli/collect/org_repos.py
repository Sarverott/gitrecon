"""``gitrecon org-repos``: repositories of an organization."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.collect.repository_options import repo_filters, repo_summary, repo_text
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_org_repos(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.repos import org_repos

    found = org_repos(
        args.org,
        shared.client(config),
        include_forks=not args.no_forks,
        include_archived=not args.no_archived,
    )
    out.listing(
        found,
        text=repo_text,
        data=lambda r: r,
        url=lambda r: r["url"],
        summary=repo_summary(args.org),
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("org-repos", help="repositories of an organization")
    p.add_argument("org", help="organization login, e.g. The-Apokryf")
    repo_filters(p)
    add_output_flags(p)
    p.set_defaults(func=cmd_org_repos)
