"""The status board of the menu."""

from __future__ import annotations

import os
import shutil
from collections import Counter

from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from gitrecon.config import Config, env_files


def status_board(config: Config) -> Group:
    """Setup, raw buffer, link catalog and map dataset, as panels."""
    from gitrecon.storage import RawBuffer

    def mark(ok: bool) -> str:
        return "[ok]✓[/ok]" if ok else "[fail]✗[/fail]"

    setup = Table.grid(padding=(0, 2))
    setup.add_row("data", str(config.data_dir))
    setup.add_row("map copy", str(config.datasets_dir / "imperialmap"))
    setup.add_row("GitHub token", mark(bool(config.github_token)))
    setup.add_row("HF token", mark(bool(os.environ.get("HF_TOKEN"))))
    setup.add_row("env files", ", ".join(str(p) for p in env_files() if p.is_file()) or "-")
    tools = {name: shutil.which(name) for name in ("task", "docker", "gh", "uv", "ollama")}
    setup.add_row("tools", "  ".join(f"{mark(bool(path))} {name}" for name, path in tools.items()))

    buffer = RawBuffer(config.raw_dir)
    raw = Table("source", "files", "MiB", "latest", box=None, header_style="section")
    for source in buffer.sources():
        files = buffer.files(source)
        size = sum(f.stat().st_size for f in files) / 2**20
        raw.add_row(
            source, str(len(files)), f"{size:,.1f}", files[-1].parent.name if files else "-"
        )

    parts = [
        Panel(setup, title="[section]setup[/section]", border_style="grey37"),
        Panel(
            raw if buffer.sources() else Text("empty", style="muted"),
            title="[section]raw buffer[/section]",
            border_style="grey37",
        ),
    ]

    if config.links_catalog.exists():
        from gitrecon.sources.web.links import load_catalog

        kinds = Counter(link.kind for link in load_catalog(config.links_catalog))
        parts.append(
            Panel(
                Text(", ".join(f"{k} {n}" for k, n in kinds.most_common())),
                title="[section]link catalog[/section]",
                border_style="grey37",
            )
        )

    local_map = config.datasets_dir / "imperialmap"
    if local_map.is_dir():
        areas = Table("area", "files", box=None, header_style="section")
        for area in sorted(
            p for p in local_map.iterdir() if p.is_dir() and not p.name.startswith(".")
        ):
            areas.add_row(area.name, str(sum(1 for f in area.rglob("*") if f.is_file())))
        parts.append(Panel(areas, title="[section]map dataset[/section]", border_style="grey37"))
    return Group(*parts)
