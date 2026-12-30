"""``gitrecon status``: what is in the data folder."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_status(args: argparse.Namespace, config: Config, out: Output) -> int:
    buffer = RawBuffer(config.raw_dir)
    sources = []
    for source in buffer.sources():
        files = buffer.files(source)
        sources.append(
            {"source": source, "files": len(files), "bytes": sum(f.stat().st_size for f in files)}
        )
    data = {
        "data_dir": str(config.data_dir.resolve()),
        "datasets_dir": str(config.datasets_dir.resolve()),
        "token": bool(config.github_token),
        "owner_tokens": sorted(config.owner_tokens),  # whose, never the tokens
        "sources": sources,
    }

    def text() -> str:
        lines = [
            f"data dir: {data['data_dir']}",
            f"token:    {'set' if data['token'] else 'not set (60 req/h)'}",
        ]
        if data["owner_tokens"]:
            lines.append(f"tokens of owners: {', '.join(data['owner_tokens'])}")
        lines += [
            f"  {s['source']:<10} {s['files']:>5} files {s['bytes'] / 2**20:>10.1f} MiB"
            for s in sources
        ]
        return "\n".join(lines)

    out.result(data, text=text)
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("status", help="show raw buffer contents")
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_status)
