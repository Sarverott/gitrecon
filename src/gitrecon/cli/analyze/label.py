"""``gitrecon label``: conclusions from the raw buffer."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_label(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.analysis import Labeler

    labeler = Labeler()
    labeler.ingest(RawBuffer(config.raw_dir).read(args.source))
    labels = labeler.run()
    if args.name:
        labels = [label for label in labels if label.name in args.name]
    # --limit trims the readable list; --json and --urls hand over everything
    shown = labels if out.machine else labels[: args.limit]
    out.listing(shown, text=str, summary=f"-- {len(labels)} labels")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("label", help="conclude labels from the raw buffer")
    p.add_argument("--source")
    p.add_argument("--name", action="append", help="only this label (repeatable), e.g. star-burst")
    p.add_argument(
        "--limit", type=int, default=50, help="how many to print as text (machine output: all)"
    )
    add_output_flags(p)  # --urls: pages of the labeled entities
    p.set_defaults(func=cmd_label)
