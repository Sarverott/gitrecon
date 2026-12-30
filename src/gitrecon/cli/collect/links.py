"""``gitrecon links``: links found in gist clones."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_links(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.web import links as harvest

    root = Path(args.root)
    found = (
        harvest.harvest(root, exclude=[config.data_dir])
        if args.all
        else harvest.harvest_gists(root)
    )
    if args.kind:
        found = [link for link in found if link.kind in args.kind]
    if args.save:
        out.note(f"saved {harvest.save_catalog(found, config.links_catalog)}")

    def summary(items) -> str:
        counts = ", ".join(
            f"{k} {n}" for k, n in Counter(link.kind for link in items).most_common()
        )
        return f"-- {len(items)} links: {counts}"

    out.listing(
        found,
        text=lambda link: f"{link.kind:<16} {link.url}",
        data=lambda link: link.to_dict(),
        url=lambda link: link.url,
        summary=summary,
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("links", help="harvest data source links from cloned gists (or any notes)")
    p.add_argument(
        "root", nargs="?", default="..", help="directory holding gist clones (default: ..)"
    )
    p.add_argument(
        "--all", action="store_true", help="scan every note file under root, not only gists"
    )
    p.add_argument("--kind", action="append", help="keep only this kind (repeatable), e.g. feed")
    p.add_argument(
        "--save", action="store_true", help="write the catalog to data/catalog/links.jsonl"
    )
    add_output_flags(p)
    p.set_defaults(func=cmd_links)
