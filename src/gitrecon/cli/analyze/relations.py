"""``gitrecon relations`` of a folder: how an owner's repositories hold on to each other."""

from __future__ import annotations

import argparse

from gitrecon.cli.analyze.outward import outward, positive
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_relations(args: argparse.Namespace, config: Config, out: Output) -> int:
    from pathlib import Path

    from gitrecon.code.ties.relations import owner_relations, relations_mermaid

    if (Path(args.path).expanduser() / ".git").exists():
        return outward(args, config, out)
    relations = owner_relations(args.path)
    if not relations["repositories"]:
        out.note(
            f"no repositories directly inside {relations['folder']} (expected: a folder of clones, "
            "such as ~/__WORKSHOP/forge/<owner>)"
        )
        return 2
    mermaid = relations_mermaid(relations, show_untied=args.all)

    def summary() -> str:
        edges = relations["edges"]
        lines = [
            f"{relations['name']}: {len(relations['repositories'])} repositories, "
            f"{sum(e['kind'] == 'submodule' for e in edges)} submodule ties, "
            f"{sum(e['kind'] == 'dependency' for e in edges)} dependency ties between them"
        ]
        lines += [f"  {e['kind']:<10} {e['from']} -> {e['to']}  ({e['detail']})" for e in edges]
        outside = relations["outside_submodules"]
        if outside:
            lines.append(f"  submodules from outside the folder: {len(outside)}")
            lines += [f"    {m['from']}: {m['path']} <- {m['url']}" for m in outside[:20]]
        lines.append(
            f"  untied: {len(relations['untied'])}"
            + (
                f" ({', '.join(relations['untied'][:12])}{' ...' if len(relations['untied']) > 12 else ''})"
                if relations["untied"]
                else ""
            )
        )
        return "\n".join(lines)

    out.result(
        relations | {"mermaid": mermaid},
        text=mermaid.rstrip("\n") if args.format == "mermaid" else summary,
    )
    if args.save:
        folder = config.data_dir / "relations"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{relations['name']}.md"
        target.write_text(
            f"# Ties between the repositories in {relations['name']}\n\n```mermaid\n{mermaid}```\n",
            encoding="utf-8",
        )
        out.note(f"saved {target}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "relations",
        help="ties between an owner's cloned repositories (a folder of clones), or what "
        "one repository holds on to outside itself (a clone)",
    )
    p.add_argument(
        "path", help="a folder of clones, e.g. ~/__WORKSHOP/forge/rattish - or one repository"
    )
    p.add_argument(
        "--offline",
        action="store_true",
        help="one repository: do not ask GitHub whether it is a fork",
    )
    p.add_argument(
        "--stars",
        nargs="?",
        type=positive,
        const=100,
        default=0,
        metavar="N",
        help="one repository: also what its owner starred and who starred it, up to N each (default 100)",
    )
    p.add_argument(
        "--links",
        action="store_true",
        help="one repository: also the repositories it only mentions, in code and then in text",
    )
    p.add_argument("--format", choices=["summary", "mermaid"], default="summary")
    p.add_argument("--all", action="store_true", help="mermaid: draw repositories without ties too")
    p.add_argument(
        "--save", action="store_true", help="write the diagram to data/relations/<folder>.md"
    )
    add_output_flags(
        p, urls=False
    )  # --json: repositories, edges, outside_submodules, untied, mermaid
    p.set_defaults(func=cmd_relations)
