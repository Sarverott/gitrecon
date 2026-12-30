"""``gitrecon imports``: which file uses which."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_imports(args: argparse.Namespace, config: Config, out: Output) -> int:
    from pathlib import Path

    from gitrecon.code.captor.imports import folder_edges, import_graph, imports_mermaid

    graph = import_graph(Path(args.path).expanduser())
    mermaid = imports_mermaid(graph, level=args.level, depth=args.depth, max_nodes=args.max_nodes)

    def summary() -> str:
        lines = [
            f"{graph['name']}: {len(graph['files'])} files read "
            f"({', '.join(f'{n} {name}' for name, n in graph['languages'].items()) or 'none'}), "
            f"{len(graph['edges'])} imports between them",
            "  most used:",
        ]
        lines += [
            f"    {m['used_by']:>4}  {m['file']}" for m in graph["most_used"][: args.limit]
        ] or ["    -"]
        lines.append("  uses most:")
        lines += [f"    {m['uses']:>4}  {m['file']}" for m in graph["uses_most"][: args.limit]] or [
            "    -"
        ]
        between = sorted(folder_edges(graph, args.depth).items(), key=lambda kv: (-kv[1], kv[0]))
        if between:
            lines.append(f"  between folders ({args.depth} levels deep):")
            lines += [
                f"    {n:>4}  {source} -> {target}" for (source, target), n in between[: args.limit]
            ]
        lines.append(f"  cycles: {len(graph['cycles'])}")
        lines += [
            f"    {' <-> '.join(group[:6])}{' ...' if len(group) > 6 else ''}"
            for group in graph["cycles"][:5]
        ]
        lines.append(f"  unconnected files: {len(graph['unconnected'])}")
        outside = list(graph["external"].items())[: args.limit]
        lines.append("  external: " + (", ".join(f"{name} ({n})" for name, n in outside) or "-"))
        return "\n".join(lines)

    out.result(
        graph | {"mermaid": mermaid},
        text=mermaid.rstrip("\n") if args.format == "mermaid" else summary,
    )
    if args.save:
        folder = config.data_dir / "imports"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{graph['name']}-{args.level}.md"
        target.write_text(
            f"# Imports inside {graph['name']} ({args.level} level)\n\n```mermaid\n{mermaid}```\n",
            encoding="utf-8",
        )
        out.note(f"saved {target}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "imports", help="which file uses which inside a cloned repository (CaptorLex step 2)"
    )
    p.add_argument(
        "path", nargs="?", default=".", help="the repository (default: the current folder)"
    )
    p.add_argument("--format", choices=["summary", "mermaid"], default="summary")
    p.add_argument(
        "--level",
        choices=["folder", "file"],
        default="folder",
        help="mermaid: folders (default) or files",
    )
    p.add_argument(
        "--depth", type=int, default=3, help="folder level: how many path parts make a folder"
    )
    p.add_argument(
        "--max-nodes", type=int, default=80, help="file level: draw the N most connected files"
    )
    p.add_argument("--limit", type=int, default=8, help="summary: rows per list")
    p.add_argument(
        "--save",
        action="store_true",
        help="write the diagram to data/imports/<repository>-<level>.md",
    )
    add_output_flags(p, urls=False)  # --json: files, edges, most_used, cycles, external, mermaid
    p.set_defaults(func=cmd_imports)
