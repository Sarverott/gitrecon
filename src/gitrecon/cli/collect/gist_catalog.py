"""``gitrecon gist-catalog``: every gist of a user."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_gist_catalog(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.gists import gist_catalog

    catalog = gist_catalog(
        args.user, shared.client(config), privacy=args.privacy, with_commits=not args.no_commits
    )

    def text(g: dict) -> str:
        files = ", ".join(g["filelist"])[:48]
        commits = "-" if g["commits"] is None else g["commits"]
        lock = " " if g["public"] else "🔒"
        return (
            f"{(g['created_at'] or '')[:10]} {lock} {g['gistID']}  *{g['stars']:<3} forks {g['forks']:<3} "
            f"comments {g['comments']:<3} commits {commits!s:<4} {g['size'] / 1024:>8.1f} KiB  {files}"
        )

    def summary(items: list) -> str:
        size = sum(g["size"] for g in items) / 2**20
        return f"-- {len(items)} gists of {args.user} ({args.privacy}), {size:.1f} MiB of files"

    out.listing(catalog, text=text, data=lambda g: g, url=lambda g: g["url"], summary=summary)
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "gist-catalog", help="every gist of a user: files, stars, comments, forks, commits, size"
    )
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    p.add_argument(
        "--privacy",
        choices=["public", "all", "secret"],
        default="public",
        help="all/secret need that user's own token",
    )
    p.add_argument(
        "--no-commits", action="store_true", help="skip counting commits (one request per gist)"
    )
    add_output_flags(p)
    p.set_defaults(func=cmd_gist_catalog)
