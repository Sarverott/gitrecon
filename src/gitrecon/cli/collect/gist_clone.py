"""``gitrecon gist-clone``: clone a user's gists."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_gist_clone(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.cloning import default_clone_path
    from gitrecon.sources.github.gists import GISTS_DIRNAME, clone_gists, gist_catalog

    path = (
        Path(args.path).expanduser() if args.path else default_clone_path(args.user, GISTS_DIRNAME)
    )
    catalog = gist_catalog(
        args.user, shared.client(config), privacy=args.privacy, with_commits=False
    )
    chosen = catalog[: args.limit] if args.limit else catalog
    size = sum(g["size"] for g in chosen) / 2**20
    if args.dry_run:
        out.listing(
            chosen,
            text=lambda g: (
                f"would clone {g['gistID']}  {g['size'] / 1024:>8.1f} KiB  "
                f"{', '.join(g['filelist'])[:50]}"
            ),
            data=lambda g: g,
            url=lambda g: g["url"],
            summary=f"-- {len(chosen)} of {len(catalog)} gists, {size:.1f} MiB of files (plus history) "
            f"-> {path}",
        )
        return 0
    out.note(f"cloning {len(chosen)} of {len(catalog)} gists ({size:.1f} MiB of files) into {path}")
    results = clone_gists(
        chosen, path, update=args.update, progress=out.note if not out.machine else None
    )
    failed = [r for r in results if r["status"] == "failed"]
    out.listing(
        results,
        text=lambda r: (
            f"{r['status']:<8} {r['gistID']}" + (f"  {r['error']}" if r["error"] else "")
        ),
        data=lambda r: r,
        url=lambda r: f"https://gist.github.com/{r['gistID']}",
        summary=f"-- {len(results) - len(failed)} ok, {len(failed)} failed",
    )
    return 1 if failed else 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("gist-clone", help="clone a user's gists into PATH/<gistID>, as they are")
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    p.add_argument(
        "path",
        nargs="?",
        help="where the clones go, PATH/<gistID> (created when missing); "
        "default: <forge>/<USER>/my-gists, i.e. ~/__WORKSHOP/forge/<USER>/my-gists",
    )
    p.add_argument("--privacy", choices=["public", "all", "secret"], default="public")
    p.add_argument("--limit", type=int, help="only the first N (oldest first)")
    p.add_argument("--update", action="store_true", help="fast-forward clones that exist already")
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="list what would be cloned and its size, clone nothing",
    )
    add_output_flags(p)
    p.set_defaults(func=cmd_gist_clone)
