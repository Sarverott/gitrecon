"""What the repository commands share: filters, clone options, how a repository is printed."""

from __future__ import annotations

import argparse


def repo_text(r: dict) -> str:
    flags = " ".join(
        f
        for f, on in (("fork", r["fork"]), ("archived", r["archived"]), ("private", r["private"]))
        if on
    )
    return (
        f"{(r['created_at'] or '')[:10]}  {r['full_name']:<50} {r['language'] or '-':<12} *{r['stars']:<5} "
        f"{r['size_kib'] / 1024:>8.1f} MiB  {flags}"
    )


def repo_summary(what: str):
    def summary(items: list) -> str:
        size = sum(r["size_kib"] for r in items) / 1024
        forks = sum(r["fork"] for r in items)
        return f"-- {len(items)} repositories of {what} ({forks} forks), about {size:,.1f} MiB on GitHub"

    return summary


def repo_filters(p: argparse.ArgumentParser) -> None:
    p.add_argument("--no-forks", action="store_true", help="leave forks out")
    p.add_argument("--no-archived", action="store_true", help="leave archived repositories out")


def clone_options(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "path",
        nargs="?",
        help="where the clones go, PATH/<name> (created when missing); "
        "default: <forge>/<USER or ORG>/, i.e. ~/__WORKSHOP/forge/<name>/",
    )
    p.add_argument("--limit", type=int, help="only the first N (oldest first)")
    p.add_argument(
        "--depth", type=int, help="shallow clones, e.g. 1 = newest commit only (much smaller)"
    )
    p.add_argument("--update", action="store_true", help="fast-forward clones that exist already")
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="list what would be cloned and its size, clone nothing",
    )
    p.add_argument(
        "--no-analysis",
        action="store_true",
        help="only clone: by default every clone is analysed (languages, frameworks) and the "
        "result kept in the raw buffer and the map dataset",
    )

    p.add_argument(
        "--map-priv-repos",
        action="store_true",
        help="write the analysis of private repositories to the map dataset too",
    )
