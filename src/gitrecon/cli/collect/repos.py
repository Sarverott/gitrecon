"""``gitrecon repos``: repositories of a user."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.collect.repository_options import repo_filters, repo_summary, repo_text
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_repos(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.repos import user_repos

    found = user_repos(
        args.user,
        shared.client(config),
        privacy=args.privacy,
        include_forks=not args.no_forks,
        include_archived=not args.no_archived,
    )
    out.listing(
        found,
        text=repo_text,
        data=lambda r: r,
        url=lambda r: r["url"],
        summary=repo_summary(args.user),
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("repos", help="repositories a user owns")
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    p.add_argument(
        "--privacy",
        choices=["public", "all"],
        default="public",
        help="all: private too (own token)",
    )
    repo_filters(p)
    add_output_flags(p)
    p.set_defaults(func=cmd_repos)
