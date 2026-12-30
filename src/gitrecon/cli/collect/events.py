"""``gitrecon events``: poll an Events API feed into the raw buffer."""

from __future__ import annotations

import argparse

from gitrecon.cli import shared
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_events(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.models import Event
    from gitrecon.sources.github.events import EventPoller, Feed

    buffer = RawBuffer(config.raw_dir)
    feed = Feed.parse(args.feed)
    poller = EventPoller(shared.client(config), feed, state_dir=config.state_dir)
    for batch in poller.listen(max_rounds=None if args.watch else 1):
        stored = buffer.append("events", batch, suffix=feed.name)
        if out.machine:
            out.stream((Event.from_api(record) for record in batch), text=str)
        out.note(f"{feed.name}: +{stored} events (next poll in {poller.state.poll_interval}s)")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("events", help="poll an Events API feed into the raw buffer")
    p.add_argument(
        "feed", nargs="?", default="public", help="public | user:X | org:X | repo:owner/name"
    )
    p.add_argument("-w", "--watch", action="store_true", help="keep listening")
    add_output_flags(p)  # --json: JSON Lines, one event per line, as they arrive
    p.set_defaults(func=cmd_events)
