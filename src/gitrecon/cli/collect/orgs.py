"""``gitrecon orgs``: organizations of a user."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_orgs(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.repos import user_orgs

    found = user_orgs(args.user, shared.client(config))
    out.listing(
        found,
        text=lambda o: f"{o['login']:<28} {o['description'][:80]}",
        data=lambda o: o,
        url=lambda o: o["url"],
        summary=f"-- {len(found)} organizations of {args.user}",
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "orgs", help="organizations a user belongs to (all of them with the user's own token)"
    )
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    add_output_flags(p)
    p.set_defaults(func=cmd_orgs)
