"""The import graph as a Mermaid diagram."""

from __future__ import annotations

import posixpath
import re
from collections import Counter
from typing import Any

from gitrecon.code.captor.imports.graph import folder_edges


def imports_mermaid(
    graph: dict[str, Any], level: str = "folder", depth: int = 3, max_nodes: int = 80
) -> str:
    """Mermaid flowchart: folders with weighted arrows, or files grouped by folder."""
    ident = lambda name: "n_" + re.sub(r"[^0-9A-Za-z]", "_", name)  # noqa: E731
    lines = ["flowchart LR"]
    if level == "folder":
        edges = folder_edges(graph, depth)
        for name in sorted({n for pair in edges for n in pair}):
            lines.append(f'  {ident(name)}["{name}"]')
        for (source, target), count in sorted(edges.items(), key=lambda kv: (-kv[1], kv[0])):
            arrow = "==>" if count >= 5 else "-->"
            lines.append(f'  {ident(source)} {arrow}|"{count}"| {ident(target)}')
        return "\n".join(lines) + "\n"
    degree: Counter[str] = Counter()
    for source, target in graph["edges"]:
        degree[source] += 1
        degree[target] += 1
    keep = {name for name, _ in sorted(degree.items(), key=lambda kv: (-kv[1], kv[0]))[:max_nodes]}
    in_cycle = {name for group in graph["cycles"] for name in group}
    for folder in sorted({posixpath.dirname(f) or "." for f in keep}):
        lines.append(f'  subgraph {ident("dir/" + folder)}["{folder}"]')
        for file in sorted(f for f in keep if (posixpath.dirname(f) or ".") == folder):
            lines.append(
                f'    {ident(file)}["{posixpath.basename(file)}"]'
                + (":::cycle" if file in in_cycle else "")
            )
        lines.append("  end")
    for source, target in graph["edges"]:
        if source in keep and target in keep:
            lines.append(f"  {ident(source)} --> {ident(target)}")
    if len(degree) > len(keep):
        lines.append(f"  %% {len(degree) - len(keep)} more files not drawn (max_nodes={max_nodes})")
    lines.append("  classDef cycle fill:#fee2e2,stroke:#dc2626,color:#7f1d1d")
    return "\n".join(lines) + "\n"
