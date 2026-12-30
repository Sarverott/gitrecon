"""The ties of an owner's repositories as a Mermaid diagram."""

from __future__ import annotations

import re
from typing import Any

from gitrecon.code.store import REMOTE
from gitrecon.code.ties.relations.owner import SUBMODULE


def relations_mermaid(relations: dict[str, Any], show_untied: bool = False) -> str:
    """Mermaid flowchart: thick arrows for submodules, dashed for dependencies."""
    ident = lambda name: "r_" + re.sub(r"[^0-9A-Za-z]", "_", name)  # noqa: E731
    shown = {name for edge in relations["edges"] for name in (edge["from"], edge["to"])}
    shown |= {module["from"] for module in relations["outside_submodules"]}
    if show_untied:
        shown |= set(relations["untied"])
    lines = ["flowchart LR"]
    lines += [f'  {ident(name)}["{name}"]' for name in sorted(shown)]
    for edge in relations["edges"]:
        label = edge["detail"].replace('"', "'")
        arrow = "==>" if edge["kind"] == SUBMODULE else "-.->"
        lines.append(
            f'  {ident(edge["from"])} {arrow}|"{edge["kind"]}: {label}"| {ident(edge["to"])}'
        )
    for index, module in enumerate(relations["outside_submodules"]):
        match = REMOTE.match(module["url"])
        name = (f"{match['owner']}/{match['name']}" if match else module["url"]).replace('"', "'")
        lines.append(f'  out_{index}("{name}"):::outside')
        lines.append(f'  {ident(module["from"])} ==>|"submodule: {module["path"]}"| out_{index}')
    lines.append(
        "  classDef outside fill:#f8fafc,stroke:#64748b,stroke-dasharray:4 3,color:#0f172a"
    )
    return "\n".join(lines) + "\n"
