"""``gitrecon org-clone``: clone an organization's repositories."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.collect.clone_listed import clone_listed
from gitrecon.cli.collect.repository_options import clone_options, repo_filters
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_org_clone(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.repos import org_repos

    repos = org_repos(
        args.org,
        shared.client(config),
        include_forks=not args.no_forks,
        include_archived=not args.no_archived,
    )
    return clone_listed(repos, args, config, out, args.org)


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "org-clone", help="clone the repositories of an organization into PATH/<name>"
    )
    p.add_argument("org", help="organization login, e.g. The-Apokryf")
    clone_options(p)
    repo_filters(p)
    add_output_flags(p)
    p.set_defaults(func=cmd_org_clone)
