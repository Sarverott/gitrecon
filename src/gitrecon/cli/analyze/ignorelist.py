"""The --ignorelist option, shared by contributors and score."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output


def add_ignorelist_flag(p: argparse.ArgumentParser, effect: str) -> None:
    p.add_argument(
        "--ignorelist",
        nargs="?",
        const="",
        metavar="FILE",
        help=f"skip the identities listed in FILE (default list: resources/ignorelist.txt - bots): {effect}",
    )


def read_ignored(args: argparse.Namespace, out: Output) -> list[str] | None:
    if args.ignorelist is None:
        return None
    from gitrecon.mapping.history.contributors import read_ignorelist

    return read_ignorelist(args.ignorelist or None)
