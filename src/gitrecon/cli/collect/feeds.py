"""``gitrecon feeds``: read RSS and Atom feeds."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_feeds(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.web.feeds import FeedReader, feed_key
    from gitrecon.sources.web.links import load_catalog

    urls = list(args.url)
    if not urls:
        if not config.links_catalog.exists():
            out.note(
                f"no feed urls given and no catalog at {config.links_catalog} (run: gitrecon links --save)"
            )
            return 2
        urls = [link.url for link in load_catalog(config.links_catalog) if link.kind == "feed"]
    reader = FeedReader(state_file=config.state_dir / "feeds.json")
    buffer = RawBuffer(config.raw_dir)
    feeds, items = [], []
    for url, result in reader.poll_many(urls).items():
        if isinstance(result, Exception):
            feeds.append({"url": url, "new": 0, "error": str(result)})
            out.note(f"ERROR   {url}: {result}")
            continue
        if args.save and result:
            buffer.append("feeds", (item.to_record() for item in result), suffix=feed_key(url))
        feeds.append({"url": url, "new": len(result), "error": None})
        items += result
        if not out.machine:
            print(f"+{len(result):<5} {url}")
            if args.verbose_items:
                for item in result:
                    when = item.published or item.updated
                    print(
                        f"        {when:%Y-%m-%d} {item.title[:100]}"
                        if when
                        else f"        {item.title[:100]}"
                    )
    out.result(
        {"feeds": feeds, "items": [item.to_json() for item in items]},
        text=f"-- {len(items)} new items from {len(urls)} feeds",
        urls=(item.link for item in items if item.link),
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("feeds", help="read RSS/Atom feeds (default: feeds in the link catalog)")
    p.add_argument("url", nargs="*")
    p.add_argument("--save", action="store_true", help="store new items in the raw buffer")
    p.add_argument("--items", dest="verbose_items", action="store_true", help="list new items")
    add_output_flags(p)  # --json: {"feeds": [...], "items": [...]}; --urls: item links
    p.set_defaults(func=cmd_feeds, rest="url")
