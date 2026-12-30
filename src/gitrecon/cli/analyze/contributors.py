"""``gitrecon contributors``: who made a repository."""

from __future__ import annotations

import argparse

from gitrecon.cli.analyze.ignorelist import add_ignorelist_flag, read_ignored
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_contributors(args: argparse.Namespace, config: Config, out: Output) -> int:
    from pathlib import Path

    from gitrecon.mapping.history import contributors as who

    path = Path(args.path).expanduser().resolve()
    people = who.contributors(path, args.max_commits or None, ignore=read_ignored(args, out))
    if args.format == "authors":
        text = who.authors_text(people, path.name)
    elif args.format == "pie":
        text = who.contributors_pie(people, path.name, by=args.by, top=args.top)
    else:
        text = None
    if text is None:
        out.listing(
            people,
            data=lambda c: c.to_json(),
            url=lambda c: None,
            text=lambda c: (
                f"{c.commits + c.merges:>6} commits ({c.merges} merges)  +{c.added:<8} -{c.deleted:<8} "
                f"{c.to_json()['first']} .. {c.to_json()['last']}  {c.name}"
                + (f" <{c.emails[0]}>" if c.emails else "")
                + (f"  (also: {', '.join(c.names[:3])})" if c.names else "")
            ),
            summary=lambda found: f"-- {len(found)} contributors of {path.name}",
        )
    else:
        out.result(
            {
                "repository": path.name,
                "format": args.format,
                "text": text,
                "contributors": [c.to_json() for c in people],
            },
            text=text.rstrip("\n"),
        )
    if args.save:
        folder = config.data_dir / "contributors"
        folder.mkdir(parents=True, exist_ok=True)
        if args.format == "pie":
            target = folder / f"{path.name}-{args.by}.md"
            target.write_text(
                f"# Contributors of {path.name}\n\n```mermaid\n{text}```\n", encoding="utf-8"
            )
        else:
            target = folder / f"{path.name}.AUTHORS"
            target.write_text(who.authors_text(people, path.name), encoding="utf-8")
        out.note(f"saved {target}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "contributors",
        help="who made a cloned repository: commits, lines, dates; AUTHORS text; pie",
    )
    p.add_argument(
        "path", nargs="?", default=".", help="the repository (default: the current folder)"
    )
    p.add_argument(
        "--format",
        choices=["list", "authors", "pie"],
        default="list",
        help="list (default), the text of an AUTHORS file, or a Mermaid pie",
    )
    p.add_argument(
        "--by",
        choices=["commits", "lines", "added"],
        default="commits",
        help="pie: what a slice measures",
    )
    p.add_argument(
        "--top", type=int, default=12, help="pie: slices before the rest becomes 'others'"
    )
    p.add_argument(
        "--max-commits", type=int, default=0, help="only the newest N commits (default: all)"
    )
    add_ignorelist_flag(p, "they are not listed, credited or drawn")
    p.add_argument(
        "--save",
        action="store_true",
        help="write data/contributors/<repository>.AUTHORS (pie: <repository>-<by>.md)",
    )
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_contributors)
