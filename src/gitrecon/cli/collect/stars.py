"""``gitrecon stars``: starred repositories of a user."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_stars(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github import stars

    raw = stars.starred_raw(shared.client(config), args.user)
    if args.save:
        RawBuffer(config.raw_dir).append("stars", raw, suffix=f"user-{args.user}")

    def text(star) -> str:
        when = f"{star.starred_at:%Y-%m-%d}" if star.starred_at else "?"
        return f"{when}  {star.repo.full_name:<50} {star.repo.language or '-':<14} *{star.repo.stargazers_count or 0}"

    out.listing(
        [stars.Star.from_api(args.user, item) for item in raw],
        text=text,
        summary=lambda found: f"-- {len(found)} repositories starred by {args.user}",
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("stars", help="list repositories starred by a user")
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    p.add_argument("--save", action="store_true", help="also store them in the raw buffer")
    add_output_flags(p)
    p.set_defaults(func=cmd_stars)
