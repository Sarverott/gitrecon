"""``gitrecon commits``: what kinds of commits a repository has."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_commits(args: argparse.Namespace, config: Config, out: Output) -> int:
    from pathlib import Path

    from gitrecon.code.store import origin
    from gitrecon.humanish import commit_labels, read_commits, summarize_commits

    path = Path(args.path).expanduser().resolve()
    commits = read_commits(path, args.max_commits or None)
    source = origin(path)
    target = f"repo:{source['owner']}/{source['name']}".lower() if source else f"repo:{path.name}"
    summary = summarize_commits(commits)
    labels = commit_labels(target, commits)

    def text() -> str:
        counts = lambda d: ", ".join(f"{k} {v}" for k, v in d.items()) or "-"  # noqa: E731
        lines = [
            f"{path.name}: {summary['commits']} commits ({counts(summary['forms'])})",
            f"  conventional form: {summary['conventional_share']:.0%} of {summary['own']} own commits",
            f"  types:  {counts(summary['types'])}",
            f"  work:   {counts(summary['work'])}",
            f"  scopes: {counts(dict(list(summary['scopes'].items())[:8]))}",
            f"  breaking: {summary['breaking']}",
        ]
        if summary["unknown_types"]:
            lines.append(
                f"  types without a meaning in resources/humanish.yml: {', '.join(summary['unknown_types'])}"
            )
        lines += [f"  {label}" for label in labels] or ["  no labels"]
        return "\n".join(lines)

    out.result(
        {
            "repository": path.name,
            "target": target,
            "summary": summary,
            "labels": [label.to_json() for label in labels],
            "commits": [c.to_json() for c in commits] if args.list else None,
        },
        text=text,
    )
    if args.list and not out.machine:
        for c in commits:
            mark = "!" if c.breaking else " "
            print(f"  {(c.sha or '')[:7]} {c.form:<12} {(c.type or '-'):<9}{mark} {c.subject[:70]}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "commits",
        help="a cloned repository's commit messages read as records: types, scopes, labels",
    )
    p.add_argument(
        "path", nargs="?", default=".", help="the repository (default: the current folder)"
    )
    p.add_argument("--max-commits", type=int, default=0, help="only the newest N (default: all)")
    p.add_argument("--list", action="store_true", help="also every commit with its form and type")
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_commits)
