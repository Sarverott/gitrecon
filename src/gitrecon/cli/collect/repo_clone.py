"""``gitrecon repo-clone``: clone a user's repositories."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.collect.clone_listed import clone_listed
from gitrecon.cli.collect.repository_options import clone_options, repo_filters
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_repo_clone(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.repos import user_repos

    repos = user_repos(
        args.user,
        shared.client(config),
        privacy=args.privacy,
        include_forks=not args.no_forks,
        include_archived=not args.no_archived,
    )
    return clone_listed(repos, args, config, out, args.user)


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("repo-clone", help="clone the repositories a user owns into PATH/<name>")
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    clone_options(p)
    p.add_argument(
        "--privacy",
        choices=["public", "all"],
        default="public",
        help="all: private too (own token)",
    )
    repo_filters(p)
    add_output_flags(p)
    p.set_defaults(func=cmd_repo_clone)
