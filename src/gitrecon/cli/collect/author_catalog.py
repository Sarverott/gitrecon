"""``gitrecon author-catalog``: a user's public work as a dataset."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_author_catalog(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github.author import author_catalog, manifest, save_catalog

    folder = (
        Path(args.path).expanduser()
        if args.path
        else config.datasets_dir / f"repos-by-{args.user.lower()}"
    )
    catalog = author_catalog(
        args.user, shared.client(config), include_forks=args.forks, with_commits=not args.no_commits
    )
    summary = manifest(args.user, catalog, include_forks=args.forks)
    written = [] if args.dry_run else [str(path) for path in save_catalog(folder, catalog, summary)]
    gists, repos = summary["gists"], summary["repos"]
    licenses = ", ".join(f"{name} {count}" for name, count in summary["licenses"].items()) or "-"
    out.result(
        summary | {"path": str(folder), "written": written},
        text="\n".join(
            [
                f"{args.user}: {gists['count']} gists ({gists['size_bytes'] / 2**20:.1f} MiB of files), "
                f"{repos['count']} repositories ({repos['archived']} archived, {repos['forks']} forks, "
                f"about {repos['size_kib'] / 1024:,.1f} MiB on GitHub)",
                f"licences of repositories: {licenses}",
                f"{'would write to' if args.dry_run else 'written to'} {folder}",
            ]
        ),
        urls=[row["url"] for kind in ("gists", "repos") for row in catalog[kind]],
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "author-catalog", help="catalog of one author's public gists and repositories, as a dataset"
    )
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    p.add_argument(
        "path", nargs="?", help="folder of the dataset; default: <datasets>/repos-by-<USER>"
    )
    p.add_argument("--forks", action="store_true", help="forks too (they are other people's work)")
    p.add_argument(
        "--no-commits",
        action="store_true",
        help="skip counting commits of gists (one request per gist)",
    )
    p.add_argument(
        "--dry-run", action="store_true", help="only say what the catalog would hold, write nothing"
    )
    add_output_flags(p)
    p.set_defaults(func=cmd_author_catalog, rest="path", rest_single=True)
