"""``gitrecon gists``: fetch gists into the raw buffer."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_gists(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.models import Gist
    from gitrecon.sources.github import gists

    client = shared.client(config)
    if args.user:
        raw, suffix = gists.user_gists(client, args.user), f"user-{args.user}"
    else:
        raw, suffix = gists.public_gists(client, since=args.since, max_pages=args.pages), "public"
    stored = RawBuffer(config.raw_dir).append("gists", raw, suffix=suffix)

    def text(gist: Gist) -> str:
        when = f"{gist.created_at:%Y-%m-%d %H:%M}" if gist.created_at else "?"
        names = ", ".join(f.filename for f in gist.files)[:60]
        return f"{when}  {gist.owner or '-':<20} {names:<60} {(gist.description or '')[:50]}"

    out.listing(
        [Gist.from_api(item) for item in raw],
        text=text,
        summary=f"-- gists ({suffix}): {stored} stored",
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("gists", help="fetch public (or one user's) gists into the raw buffer")
    p.add_argument("--user")
    p.add_argument("--since", help="ISO timestamp")
    p.add_argument("--pages", type=int, default=3)
    add_output_flags(p)
    p.set_defaults(func=cmd_gists)
