"""``gitrecon gitgraph``: the git history as a diagram."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_gitgraph(args: argparse.Namespace, config: Config, out: Output) -> int:
    from collections import Counter
    from pathlib import Path

    from gitrecon.mapping.history import gitgraph

    path = Path(args.path).expanduser().resolve()
    commits = gitgraph.read_history(path, args.max_commits or None)
    lanes = gitgraph.assign_lanes(commits, gitgraph.branch_tips(path))
    diagram = gitgraph.git_graph(path, max_commits=args.max_commits or None, labels=args.labels)
    per_lane = Counter(c.lane for c in commits)

    def summary() -> str:
        merges = sum(len(c.parents) > 1 for c in commits)
        lines = [f"{path.name}: {len(commits)} commits, {merges} merges, {len(lanes)} lanes", ""]
        lines += [f"  {per_lane[lane]:>5}  {lane}" for lane in lanes]
        tagged = [f"{t} ({c.short})" for c in commits for t in c.tags]
        if tagged:
            lines += ["", "tags: " + ", ".join(tagged[-12:])]
        return "\n".join(lines)

    if args.save:
        folder = config.data_dir / "gitgraphs"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{path.name}.md"
        target.write_text(
            f"# Git graph of {path.name}\n\n```mermaid\n{diagram}```\n", encoding="utf-8"
        )
        out.note(f"saved {target}")
    data = {
        "repository": str(path),
        "lanes": {lane: per_lane[lane] for lane in lanes},
        "commits": [
            {
                "sha": c.sha,
                "parents": c.parents,
                "lane": c.lane,
                "time": c.time,
                "author": c.author,
                "subject": c.subject,
                "tags": c.tags,
            }
            for c in commits
        ],
    }
    out.result(data, text=summary if args.format == "summary" else diagram.rstrip("\n"))
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "gitgraph", help="a cloned repository's history across all branches, as a Mermaid gitGraph"
    )
    p.add_argument(
        "path", nargs="?", default=".", help="the repository (default: the current folder)"
    )
    p.add_argument(
        "--format",
        choices=["summary", "mermaid"],
        default="summary",
        help="summary of lanes (default) or the Mermaid script",
    )
    p.add_argument(
        "--max-commits", type=int, default=150, help="draw the newest N commits (0: all)"
    )
    p.add_argument("--labels", action="store_true", help="show commit subjects next to the commits")
    p.add_argument(
        "--save", action="store_true", help="write the diagram to data/gitgraphs/<repository>.md"
    )
    add_output_flags(p, urls=False)  # --json: commits with their lanes
    p.set_defaults(func=cmd_gitgraph)
