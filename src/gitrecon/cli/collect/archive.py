"""``gitrecon archive``: hours of GH Archive into the raw buffer."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_archive(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.github import gharchive

    buffer = RawBuffer(config.raw_dir)
    start = gharchive.parse_hour(args.start)
    end = gharchive.parse_hour(args.end) if args.end else start
    hours = []
    for hour in gharchive.hour_range(start, end):
        path = gharchive.download_hour(hour, buffer.partition("gharchive", hour), config)
        hours.append(
            {
                "hour": hour.isoformat(),
                "source": f"{config.gharchive_url}/{gharchive.archive_name(hour)}",
                "path": str(path),
                "bytes": path.stat().st_size,
            }
        )
        if not out.machine:
            print(f"{hour:%Y-%m-%d %H}:00 -> {path} ({path.stat().st_size / 2**20:.1f} MiB)")
    if out.machine:
        out.listing(hours, text=str, data=lambda h: h, url=lambda h: h["source"])
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("archive", help="download GH Archive hours into the raw buffer")
    p.add_argument("start", help="YYYY-MM-DD-H (UTC)")
    p.add_argument("end", nargs="?", help="YYYY-MM-DD-H, inclusive")
    add_output_flags(p)  # --urls: the archive files' source addresses
    p.set_defaults(func=cmd_archive)
