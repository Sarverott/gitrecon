"""``gitrecon relations`` of one repository: its ties to the world."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output
from gitrecon.config import Config


def outward(args: argparse.Namespace, config: Config, out: Output) -> int:
    """`relations` on one repository: what it holds on to outside itself (the third circle)."""
    from gitrecon.code.ties.mentions import LINK_CODE, LINK_TEXT
    from gitrecon.code.ties.relations import (
        OUTWARD_ORDER,
        STAR,
        STARRED_BY,
        add_link_ties,
        add_star_ties,
        outward_ties,
    )
    from gitrecon.mapping.history.contributors import pie

    client = None
    if not args.offline:
        from gitrecon.sources.github.api import GitHubClient

        client = GitHubClient(config)
    found = outward_ties(args.path, client)
    order = list(OUTWARD_ORDER)
    if args.stars:
        order += [STAR, STARRED_BY]
        if client is None:
            found["notes"].append("stars not read: --offline")
        else:
            add_star_ties(found, client, args.stars)
    if args.links:
        order += [LINK_CODE, LINK_TEXT]
        add_link_ties(found)
    diagram = pie(
        dict(found["counts"].items()),
        f"What {found['name']} holds on to, by kind of tie",
    )

    def summary() -> str:
        lines = [
            f"{found['name']}: "
            + ", ".join(f"{found['counts'].get(kind, 0)} {kind}" for kind in order)
        ]
        for kind in order:
            ties = [t for t in found["ties"] if t["kind"] == kind]
            if not ties:
                continue
            if kind == "registry":  # the long, ordinary part: names only
                by_ecosystem: dict[str, list[str]] = {}
                for tie in ties:
                    by_ecosystem.setdefault(tie["ecosystem"], []).append(tie["name"])
                lines += [
                    f"  registry   {eco}: {', '.join(names)}" for eco, names in by_ecosystem.items()
                ]
            elif kind in (STAR, STARRED_BY):  # long too; dates stay in --json
                lines.append(f"  {kind:<10} {', '.join(t['name'] for t in ties)}")
            else:
                lines += [
                    f"  {kind:<10} {t['ecosystem']}: {t['name']}"
                    + (f"  <- {t['detail']}" if t["detail"] else "")
                    for t in ties
                ]
        lines += [f"  note: {note}" for note in found["notes"]]
        return "\n".join(lines)

    out.result(
        found | {"mermaid": diagram},
        text=diagram.rstrip("\n") if args.format == "mermaid" else summary,
    )
    return 0


def positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number
