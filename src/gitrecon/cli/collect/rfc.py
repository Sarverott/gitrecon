"""``gitrecon rfc``: search the RFC Editor index."""

from __future__ import annotations

import argparse
import json

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_rfc(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.web import rfc_index

    rfcs = rfc_index.parse_index(rfc_index.fetch_index())
    if args.save:
        path = config.data_dir / "catalog" / "rfc-index.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            for rfc in rfcs:
                fh.write(json.dumps(rfc.to_dict(), ensure_ascii=False) + "\n")
        out.note(f"saved {path}")
    words = [w.lower() for w in args.search or []]
    if args.number:
        shown = [r for r in rfcs if r.number in args.number]
    elif words:
        shown = [r for r in rfcs if all(w in r.description.lower() for w in words)]
    else:
        shown = rfcs[-args.limit :]

    def text(rfc) -> str:
        line = f"RFC{rfc.number:<6} {rfc.date or '':<15} {(rfc.status or '-'):<22} {rfc.title[:90]}"
        if not args.number:
            return line
        relations = [
            f"{name}: {', '.join(getattr(rfc, attr))}"
            for name, attr in (
                ("obsoletes", "obsoletes"),
                ("obsoleted by", "obsoleted_by"),
                ("updates", "updates"),
                ("updated by", "updated_by"),
                ("also", "also"),
            )
            if getattr(rfc, attr)
        ]
        return "\n".join(
            [
                line,
                f"        {', '.join(rfc.authors)}",
                f"        {rfc.url}",
                *(f"        {r}" for r in relations),
            ]
        )

    out.listing(shown, text=text, summary=f"-- {len(shown)} of {len(rfcs)} RFCs")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("rfc", help="RFC Editor index: list, search, save")
    p.add_argument("--search", nargs="+", help="words that must all appear in the entry")
    p.add_argument("--number", type=int, action="append", help="show one RFC in full (repeatable)")
    p.add_argument("--limit", type=int, default=20, help="newest N when not searching")
    p.add_argument("--save", action="store_true", help="write data/catalog/rfc-index.jsonl")
    add_output_flags(p)
    p.set_defaults(func=cmd_rfc)
